"""Explorer agent — builds a structured map of the target repo via MCP tools."""

import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.orchestrator.prompts.explorer import EXPLORER_SYSTEM_PROMPT, EXPLORER_USER_PROMPT

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", "venv", ".venv",
    ".next", "out", "build", "dist", ".ruff_cache", "env",
    "site-packages", ".gitignore",
}

SKIP_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
    ".woff", ".woff2", ".ttf", ".eot",
    ".pyc", ".pyo", ".pyd",
    ".lock", ".sum",
    ".DS_Store",
}

SECONDARY_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "poetry.lock", "uv.lock", "Cargo.lock", "composer.lock",
}


def _is_relevant(entry: str, is_dir: bool) -> bool:
    if is_dir:
        return entry not in SKIP_DIRS and not entry.startswith(".")
    return (
        not entry.startswith(".")
        and not any(entry.endswith(ext) for ext in SKIP_EXTENSIONS)
        and entry not in SECONDARY_FILES
    )


async def _call_tool(session: ClientSession, tool_name: str, arguments: dict) -> str:
    result = await session.call_tool(tool_name, arguments)
    if result.isError:
        return f"Error: {result.content[0].text if result.content else 'unknown'}"
    return result.content[0].text if result.content else ""


async def _explore_tree(session: ClientSession, path: str, depth: int = 0) -> dict:
    if depth > 4:
        return {"type": "max_depth"}

    raw = await _call_tool(session, "list_dir", {"path": path})
    if raw.startswith("Error:"):
        return {"type": "error", "message": raw}

    if raw == "(empty directory)":
        return {"type": "dir", "path": path, "entries": []}

    entries = []
    for line in raw.strip().split("\n"):
        if not line.strip():
            continue
        is_dir = line.endswith("/")
        name = line.rstrip("/")
        if not _is_relevant(name, is_dir):
            continue

        full_path = os.path.join(path, name)
        if is_dir:
            child = await _explore_tree(session, full_path, depth + 1)
            entry = {"name": name, "type": "dir", "path": full_path}
            entry.update(child)
            entries.append(entry)
        else:
            entries.append({"name": name, "type": "file", "path": full_path})

    return {"type": "dir", "path": path, "entries": entries}


async def _read_key_files(session: ClientSession, tree: dict) -> dict[str, str]:
    key_files = {}
    candidates = []

    def collect_files(node: dict):
        if node.get("type") == "dir":
            if "entries" in node:
                for entry in node["entries"]:
                    collect_files(entry)
        elif node.get("type") == "file":
            candidates.append(node["path"])

    collect_files(tree)

    priority_order = [
        "README.md", "README", "readme.md",
        "package.json", "pyproject.toml",
        "setup.py", "setup.cfg",
        "Cargo.toml", "go.mod",
        "index.js", "index.ts", "main.py", "app.py",
        "next.config.js", "next.config.ts",
        "tsconfig.json",
        "docker-compose.yml", "Dockerfile",
        ".env.example",
    ]

    ordered = []
    for pattern in priority_order:
        matches = [c for c in candidates if c.endswith("/" + pattern)]
        ordered.extend(matches)
    remaining = [c for c in candidates if c not in ordered]
    ordered.extend(remaining)
    ordered = ordered[:30]

    for filepath in ordered:
        content = await _call_tool(session, "read_file", {"path": filepath})
        if not content.startswith("Error:"):
            key_files[filepath] = content

    return key_files


async def _analyze_with_llm(llm_client: Any, tree: dict, key_files: dict) -> dict:
    import openai

    tree_summary = json.dumps(_simplify_tree(tree), indent=2)
    files_section = "\n\n".join(
        f"--- {path} ---\n{content[:2000]}"
        for path, content in key_files.items()
    )

    try:
        response = await llm_client.chat.completions.create(
            model=os.getenv("MODEL", "deepseek-v4"),
            messages=[
                {"role": "system", "content": EXPLORER_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"{EXPLORER_USER_PROMPT}\n\nRepository structure:\n{tree_summary}\n\nKey files:\n{files_section}",
                },
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        text = response.choices[0].message.content
        return json.loads(text)
    except Exception as e:
        return _build_fallback_output(tree, key_files, str(e))


def _simplify_tree(node: dict) -> dict:
    if node.get("type") == "max_depth":
        return {"...": "(max depth reached)"}
    if node.get("type") == "error":
        return {"error": node.get("message")}
    if node.get("type") != "dir":
        return {"type": "file", "path": node.get("path")}

    entries = {}
    for entry in node.get("entries", []):
        if entry["type"] == "dir":
            entries[entry["name"]] = _simplify_tree(entry)
        else:
            entries[entry["name"]] = None
    return entries


def _build_fallback_output(tree: dict, key_files: dict, error_hint: str = "") -> dict:
    modules = []
    entry_points = []
    tech_stack: dict[str, list[str]] = {"language": set(), "framework": set(), "database": set(), "testing": set()}
    all_files: list[dict] = []
    ENTRY_POINT_NAMES = {"main.py", "app.py", "index.js", "index.ts", "page.tsx", "layout.tsx"}

    def _detect_tech(filepath: str, content: str):
        if filepath.endswith("package.json"):
            try:
                data = json.loads(content)
                deps = {**(data.get("dependencies", {})), **(data.get("devDependencies", {}))}
                for pkg, _ in deps.items():
                    if "react" in pkg.lower():
                        tech_stack["framework"].add("React")
                    if "next" in pkg.lower():
                        tech_stack["framework"].add("Next.js")
                    if "vue" in pkg.lower():
                        tech_stack["framework"].add("Vue")
                    if "vitest" in pkg.lower() or "jest" in pkg.lower():
                        tech_stack["testing"].add(pkg.split("/")[-1])
                return
            except Exception:
                pass
        if filepath.endswith("pyproject.toml"):
            tech_stack["language"].add("Python")
        if filepath.endswith("tsconfig.json"):
            tech_stack["language"].add("TypeScript")
        if "requirements.txt" in filepath:
            tech_stack["language"].add("Python")
        if "go.mod" in filepath:
            tech_stack["language"].add("Go")

    for path, content in key_files.items():
        _detect_tech(path, content)

    def walk(node: dict, parent_path: str = ""):
        if node.get("type") != "dir":
            return
        entries = node.get("entries", [])
        subdirs = [e for e in entries if e["type"] == "dir"]
        files = [e for e in entries if e["type"] == "file"]
        rel_path = node.get("path", "")

        for f in files:
            all_files.append(f)
            if f["name"].lower() in ENTRY_POINT_NAMES:
                entry_points.append(f["path"])

        if files or subdirs:
            module_files = [f["name"] for f in files if not f["name"].endswith((".pdf", ".png", ".jpg", ".ico"))]
            if module_files:
                purpose = ""
                for f in files:
                    if "readme" in f["name"].lower() and f["path"] in key_files:
                        purpose = key_files[f["path"]].strip()[:200]
                modules.append({
                    "path": rel_path,
                    "purpose": purpose,
                    "key_files": module_files[:10],
                    "depends_on": [],
                })

        for sub in subdirs:
            walk(sub)

    walk(tree)
    modules.sort(key=lambda m: m["path"])

    file_paths = {f["path"] for f in all_files}
    if not entry_points:
        if any("main.py" in p for p in file_paths):
            entry_points.append("main.py (inferred)")
        elif any("app.py" in p for p in file_paths):
            entry_points.append("app.py (inferred)")
        elif any(p.endswith("page.tsx") for p in file_paths):
            entry_points = [p for p in file_paths if p.endswith("page.tsx")]

    tech_stack = {k: list(v) for k, v in tech_stack.items()}
    patterns = [f"LLM analysis unavailable: {error_hint}"] if error_hint else []
    return {
        "modules": modules,
        "entry_points": entry_points,
        "tech_stack": tech_stack,
        "notable_patterns": patterns,
    }


async def explore(
    repo_path: str,
    llm_client=None,
) -> dict[str, Any]:
    abs_path = str(Path(repo_path).resolve())
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server.tools"],
        env={
            **os.environ,
            "REPO_ROOT_WHITELIST": abs_path,
            "PYTHONPATH": backend_dir,
        },
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tree = await _explore_tree(session, abs_path)
            key_files = await _read_key_files(session, tree)

            if llm_client:
                return await _analyze_with_llm(llm_client, tree, key_files)

            return _build_fallback_output(tree, key_files)
