"""Orchestration loop — drives Explorer → Writer → Reviewer pipeline."""

import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws import manager
from app.db import async_session
from app.models.run import Run
from app.orchestrator.explorer import explore
from app.orchestrator.reviewer import review
from app.orchestrator.writer import generate_variants, write

logger = logging.getLogger(__name__)


async def _send(run_id: int, event: dict):
    await manager.broadcast(run_id, event)


async def _update_run(run_id: int, **kwargs):
    async with async_session() as db:
        result = await db.execute(select(Run).where(Run.id == run_id))
        run = result.scalar_one_or_none()
        if run:
            for key, value in kwargs.items():
                setattr(run, key, value)
            run.updated_at = datetime.now(timezone.utc)
            await db.commit()


async def run_pipeline(
    run_id: int,
    repo_path: str,
    max_rounds: int = 3,
    output_format: str = "single_readme",
) -> dict:
    try:
        await _update_run(run_id, status="running")

        await _send(run_id, {"event": "agent_status", "agent": "explorer", "status": "working", "detail": "Mapping repository structure..."})
        explorer_output = await explore(repo_path)
        await _send(run_id, {"event": "agent_status", "agent": "explorer", "status": "done", "detail": "Repository mapped"})

        transcript = [{"agent": "explorer", "output": explorer_output}]

        await _send(run_id, {"event": "agent_status", "agent": "writer", "status": "working", "detail": "Generating documentation variants..."})
        variants = await generate_variants(explorer_output, output_format=output_format)
        await _send(run_id, {"event": "agent_status", "agent": "writer", "status": "done", "detail": f"{len(variants)} variants generated"})
        transcript.append({"agent": "writer", "round": 0, "output": variants})

        await _update_run(
            run_id,
            status="needs_selection",
            doc_variants=variants,
            transcript=transcript,
        )
        await _send(run_id, {"event": "run_complete", "run_id": run_id, "needs_selection": True})
        return {"run_id": run_id, "needs_selection": True, "variant_count": len(variants)}

    except Exception as e:
        logger.exception("Pipeline failed for run %s", run_id)
        await _update_run(run_id, status="failed")
        await _send(run_id, {"event": "run_complete", "run_id": run_id, "error": str(e)})
        return {"run_id": run_id, "error": str(e)}


async def run_review_loop(
    run_id: int,
    repo_path: str,
    max_rounds: int = 3,
    output_format: str = "single_readme",
) -> dict:
    try:
        async with async_session() as db:
            result = await db.execute(select(Run).where(Run.id == run_id))
            run = result.scalar_one_or_none()
            if not run:
                return {"error": "Run not found"}

            explorer_output = None
            for entry in run.transcript:
                if entry.get("agent") == "explorer":
                    explorer_output = entry.get("output")
                    break

            if not explorer_output:
                logger.error("No explorer output found for run %s", run_id)
                await _update_run(run_id, status="failed")
                return {"error": "No explorer output"}

            draft = run.final_docs

            for round_num in range(1, max_rounds + 1):
                await _send(run_id, {"event": "agent_status", "agent": "reviewer", "status": "working", "detail": f"Round {round_num}: reviewing..."})
                verdict = await review(draft, explorer_output, repo_path, round_num=round_num)
                await _send(run_id, {"event": "agent_status", "agent": "reviewer", "status": "done", "detail": f"Round {round_num}: {verdict['verdict']}"})
                run.transcript.append({"agent": "reviewer", "round": round_num, "output": verdict})

                await _send(run_id, {
                    "event": "review_round",
                    "round": round_num,
                    "verdict": verdict["verdict"],
                    "issues": len(verdict.get("issues", [])),
                })

                if verdict["verdict"] == "APPROVE":
                    await _update_run(
                        run_id,
                        status="needs_review",
                        rounds_taken=round_num,
                        final_docs=draft,
                        transcript=run.transcript,
                    )
                    await _send(run_id, {"event": "run_complete", "run_id": run_id})
                    return {"run_id": run_id, "final_docs": draft, "rounds_taken": round_num, "approved": True}

                explorer_output["review_feedback"] = verdict.get("issues", [])
                draft = await write(explorer_output, output_format=output_format)
                run.transcript.append({"agent": "writer", "round": round_num, "output": draft})

            await _update_run(
                run_id,
                status="needs_review",
                rounds_taken=max_rounds,
                final_docs=draft,
                transcript=run.transcript,
            )
            await _send(run_id, {"event": "run_complete", "run_id": run_id})
            return {"run_id": run_id, "final_docs": draft, "rounds_taken": max_rounds, "needs_human_review": True}

    except Exception as e:
        logger.exception("Review loop failed for run %s", run_id)
        await _update_run(run_id, status="failed")
        await _send(run_id, {"event": "run_complete", "run_id": run_id, "error": str(e)})
        return {"run_id": run_id, "error": str(e)}
