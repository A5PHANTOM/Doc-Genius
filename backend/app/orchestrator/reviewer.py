"""Reviewer agent — quality-checks the Writer's draft against actual code."""

import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.orchestrator.prompts.reviewer import REVIEWER_SYSTEM_PROMPT, REVIEWER_USER_PROMPT


async def _call_tool(session: ClientSession, tool_name: str, arguments: dict) -> str:
    result = await session.call_tool(tool_name, arguments)
    if result.isError:
        return f"Error: {result.content[0].text if result.content else 'unknown'}"
    return result.content[0].text if result.content else ""


async def _re_read_key_files(session: ClientSession, explorer_output: dict, repo_path: str) -> dict[str, str]:
    files_to_check = set()
    for mod in explorer_output.get("modules", []):
        for kf in mod.get("key_files", []):
            mod_path = mod.get("path", "")
            full = os.path.join(mod_path, kf) if mod_path else os.path.join(repo_path, kf)
            files_to_check.add(full)

    entry_points = explorer_output.get("entry_points", [])
    for ep in entry_points:
        files_to_check.add(ep)

    for fp in list(files_to_check)[:15]:
        content = await _call_tool(session, "read_file", {"path": fp})
        if not content.startswith("Error:"):
            files_to_check.discard(fp)
            files_to_check.add(fp)

    contents = {}
    for fp in list(files_to_check)[:15]:
        content = await _call_tool(session, "read_file", {"path": fp})
        if not content.startswith("Error:"):
            contents[fp] = content[:3000]
    return contents


def _fallback_review(draft: str, explorer_output: dict) -> dict:
    issues = []
    mentioned_files = set()

    for line in draft.split("\n"):
        if "`" in line:
            parts = line.split("`")
            for i, p in enumerate(parts):
                if i % 2 == 1 and ("." in p or "/" in p):
                    mentioned_files.add(p.strip())
        else:
            import re as _re
            for match in _re.finditer(r'(?<!\*)\b([\w-]+\.\w+)\b', line):
                fname = match.group(1)
                if not fname.startswith(("http", "#", "-")) and len(fname) < 60:
                    mentioned_files.add(fname)

    all_known = set()
    for mod in explorer_output.get("modules", []):
        for kf in mod.get("key_files", []):
            all_known.add(kf)
            all_known.add(kf.split("/")[-1])
    for ep in explorer_output.get("entry_points", []):
        all_known.add(ep.split("/")[-1])

    for mf in mentioned_files:
        base = mf.split("/")[-1]
        if base not in all_known and base not in {f.split("/")[-1] for f in mentioned_files if f != mf}:
            issues.append({
                "section": "File references",
                "problem": f"`{mf}` is mentioned but was not found in the repository exploration",
                "severity": "minor",
            })

    modules_in_draft = set()
    for mod in explorer_output.get("modules", []):
        short = mod["path"].split("/")[-1] if mod["path"] else "root"
        if short.lower() in draft.lower():
            modules_in_draft.add(short)

    all_modules = {m["path"].split("/")[-1] or "root" for m in explorer_output.get("modules", [])}
    missing = all_modules - modules_in_draft - {""}
    for m in sorted(missing):
        issues.append({
            "section": "Module coverage",
            "problem": f"Module `{m}` was explored but is not documented in the draft",
            "severity": "minor",
        })

    return {
        "verdict": "REVISE" if issues else "APPROVE",
        "round": 1,
        "issues": issues,
    }


async def review(
    draft: str,
    explorer_output: dict[str, Any],
    repo_path: str,
    llm_client=None,
    round_num: int = 1,
) -> dict[str, Any]:
    if llm_client:
        abs_path = str(Path(repo_path).resolve())
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server.tools"],
            env={**os.environ, "REPO_ROOT_WHITELIST": abs_path, "PYTHONPATH": backend_dir},
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                fresh_contents = await _re_read_key_files(session, explorer_output, abs_path)

                reread_summary = "\n\n".join(
                    f"--- {path} ---\n{content}" for path, content in fresh_contents.items()
                )

                try:
                    response = await llm_client.chat.completions.create(
                        model=os.getenv("MODEL", "deepseek-v4"),
                        messages=[
                            {"role": "system", "content": REVIEWER_SYSTEM_PROMPT},
                            {
                                "role": "user",
                                "content": REVIEWER_USER_PROMPT.format(
                                    repo_path=repo_path,
                                    analysis_json=json.dumps(explorer_output, indent=2),
                                    documentation_draft=draft,
                                )
                                + f"\n\nFresh file reads:\n{reread_summary}",
                            },
                        ],
                        response_format={"type": "json_object"},
                        temperature=0.1,
                    )
                    text = response.choices[0].message.content
                    result = json.loads(text)
                    result["round"] = round_num
                    return result
                except Exception as e:
                    return _fallback_review(draft, explorer_output) | {"llm_error": str(e), "round": round_num}

    return _fallback_review(draft, explorer_output) | {"round": round_num}
