import os
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("docgenius-mcp")

REPO_ROOT = os.getenv("REPO_ROOT_WHITELIST", "")
MAX_FILE_SIZE = 50 * 1024


def _validate_path(path: str, repo_root: str | None = None) -> Path:
    root = Path(repo_root or REPO_ROOT).resolve()
    target = Path(path).resolve()
    if root not in target.parents and target != root:
        raise ValueError(f"Path {path} resolves outside allowed repo root")
    return target


@mcp.tool()
def list_dir(path: str) -> str:
    validated = _validate_path(path)
    if not validated.is_dir():
        return f"Error: {path} is not a directory"
    entries = []
    for entry in sorted(validated.iterdir()):
        suffix = "/" if entry.is_dir() else ""
        entries.append(f"{entry.name}{suffix}")
    return "\n".join(entries) if entries else "(empty directory)"


@mcp.tool()
def read_file(path: str) -> str:
    validated = _validate_path(path)
    if not validated.is_file():
        return f"Error: {path} is not a file"
    size = validated.stat().st_size
    if size > MAX_FILE_SIZE:
        return f"Error: file exceeds {MAX_FILE_SIZE // 1024}KB size limit ({size} bytes)"
    return validated.read_text(encoding="utf-8", errors="replace")


@mcp.tool()
def search_code(query: str, path: str = "") -> str:
    root = REPO_ROOT
    search_dir = _validate_path(path) if path else Path(root).resolve()
    if not search_dir.is_dir():
        search_dir = Path(root).resolve()
    try:
        result = subprocess.run(
            ["rg", "--line-number", "--heading", query, str(search_dir)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = result.stdout.strip()
        return output if output else "No matches found"
    except FileNotFoundError:
        return "Error: rg (ripgrep) not installed on the server"
    except subprocess.TimeoutExpired:
        return "Error: search timed out after 30s"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_log(path: str, limit: int = 10) -> str:
    validated = _validate_path(path)
    target = validated if validated.is_dir() else validated.parent
    try:
        result = subprocess.run(
            ["git", "log", f"--max-count={limit}", "--oneline", "--", str(validated)],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(target),
        )
        output = result.stdout.strip()
        return output if output else "No git history found for this path"
    except subprocess.TimeoutExpired:
        return "Error: git log timed out after 30s"
    except Exception as e:
        return f"Error: {e}"


if __name__ == "__main__":
    mcp.run()
