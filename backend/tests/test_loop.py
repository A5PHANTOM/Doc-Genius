import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.orchestrator.loop import run_pipeline, run_review_loop


class FakeRun:
    id = 1
    repo_path = "/tmp"
    status = "running"
    max_rounds = 3
    output_format = "single_readme"
    final_docs = "# Draft"
    transcript = [
        {"agent": "explorer", "output": {"modules": [], "entry_points": [], "tech_stack": {}, "notable_patterns": []}}
    ]


class FakeResult:
    def scalar_one_or_none(self):
        return FakeRun()


class FakeAsyncSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        pass

    async def execute(self, stmt):
        return FakeResult()

    async def commit(self):
        pass


@pytest.mark.asyncio
async def test_pipeline_generates_variants(monkeypatch):
    async def mock_broadcast(run_id, event):
        pass
    monkeypatch.setattr("app.orchestrator.loop.manager.broadcast", mock_broadcast)

    async def mock_explore(path):
        return {"modules": [{"path": "/tmp", "purpose": "", "key_files": ["test.txt"], "depends_on": []}], "entry_points": [], "tech_stack": {}, "notable_patterns": []}

    async def mock_generate_variants(data, output_format="single_readme"):
        return ["# Variant 1", "# Variant 2", "# Variant 3"]

    async def mock_update(run_id, **kwargs):
        pass

    monkeypatch.setattr("app.orchestrator.loop.explore", mock_explore)
    monkeypatch.setattr("app.orchestrator.loop.generate_variants", mock_generate_variants)
    monkeypatch.setattr("app.orchestrator.loop._update_run", mock_update)

    result = await run_pipeline(run_id=1, repo_path="/tmp", max_rounds=3)
    assert result["needs_selection"] is True
    assert result["variant_count"] == 3


@pytest.mark.asyncio
async def test_pipeline_handles_explorer_error(monkeypatch):
    async def mock_broadcast(run_id, event):
        pass
    monkeypatch.setattr("app.orchestrator.loop.manager.broadcast", mock_broadcast)

    async def mock_explore(path):
        raise ValueError("explorer failed")

    async def mock_update(run_id, **kwargs):
        pass

    monkeypatch.setattr("app.orchestrator.loop.explore", mock_explore)
    monkeypatch.setattr("app.orchestrator.loop._update_run", mock_update)

    result = await run_pipeline(run_id=1, repo_path="/tmp", max_rounds=3)
    assert "error" in result


@pytest.mark.asyncio
async def test_review_loop_approves(monkeypatch):
    async def mock_broadcast(run_id, event):
        pass
    monkeypatch.setattr("app.orchestrator.loop.manager.broadcast", mock_broadcast)

    async def mock_review(draft, explorer, repo, round_num=1):
        return {"verdict": "APPROVE", "round": round_num, "issues": []}

    async def mock_update(run_id, **kwargs):
        pass

    monkeypatch.setattr("app.orchestrator.loop.review", mock_review)
    monkeypatch.setattr("app.orchestrator.loop._update_run", mock_update)
    monkeypatch.setattr("app.orchestrator.loop.async_session", lambda: FakeAsyncSession())

    result = await run_review_loop(run_id=1, repo_path="/tmp", max_rounds=3)
    assert result["approved"] is True
    assert result["rounds_taken"] == 1


@pytest.mark.asyncio
async def test_review_loop_revise_then_approve(monkeypatch):
    async def mock_broadcast(run_id, event):
        pass
    monkeypatch.setattr("app.orchestrator.loop.manager.broadcast", mock_broadcast)

    call_count = 0

    async def mock_review(draft, explorer, repo, round_num=1):
        nonlocal call_count
        call_count += 1
        if call_count < 2:
            return {"verdict": "REVISE", "round": round_num, "issues": [{"section": "test", "problem": "missing detail", "severity": "major"}]}
        return {"verdict": "APPROVE", "round": round_num, "issues": []}

    async def mock_write(data, output_format="single_readme"):
        return "# Revised Draft"

    async def mock_update(run_id, **kwargs):
        pass

    monkeypatch.setattr("app.orchestrator.loop.review", mock_review)
    monkeypatch.setattr("app.orchestrator.loop.write", mock_write)
    monkeypatch.setattr("app.orchestrator.loop._update_run", mock_update)
    monkeypatch.setattr("app.orchestrator.loop.async_session", lambda: FakeAsyncSession())

    result = await run_review_loop(run_id=1, repo_path="/tmp", max_rounds=3)
    assert result["approved"] is True
    assert result["rounds_taken"] == 2


@pytest.mark.asyncio
async def test_review_loop_all_revise_hits_cap(monkeypatch):
    async def mock_broadcast(run_id, event):
        pass
    monkeypatch.setattr("app.orchestrator.loop.manager.broadcast", mock_broadcast)

    async def mock_review(draft, explorer, repo, round_num=1):
        return {"verdict": "REVISE", "round": round_num, "issues": [{"section": "test", "problem": "issue", "severity": "major"}]}

    async def mock_write(data, output_format="single_readme"):
        return "# Draft"

    async def mock_update(run_id, **kwargs):
        pass

    monkeypatch.setattr("app.orchestrator.loop.review", mock_review)
    monkeypatch.setattr("app.orchestrator.loop.write", mock_write)
    monkeypatch.setattr("app.orchestrator.loop._update_run", mock_update)
    monkeypatch.setattr("app.orchestrator.loop.async_session", lambda: FakeAsyncSession())

    result = await run_review_loop(run_id=1, repo_path="/tmp", max_rounds=3)
    assert result.get("approved") is not True
    assert result.get("needs_human_review") is True
    assert result["rounds_taken"] == 3
