import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.orchestrator.reviewer import review, _fallback_review


class TestReviewerFallback:
    SAMPLE_EXPLORER_OUTPUT = {
        "modules": [
            {"path": "/project/backend", "purpose": "REST API server", "key_files": ["main.py", "models.py"], "depends_on": []},
            {"path": "/project/frontend", "purpose": "React UI", "key_files": ["App.tsx", "index.ts"], "depends_on": ["/project/backend"]},
        ],
        "entry_points": ["/project/backend/main.py", "/project/frontend/src/index.ts"],
        "tech_stack": {"language": ["TypeScript", "Python"], "framework": ["FastAPI", "React"], "database": [], "testing": []},
        "notable_patterns": [],
    }

    @pytest.mark.asyncio
    async def test_accurate_draft_returns_approve(self):
        accurate_draft = """
# Project Documentation

## Overview
Full-stack project.

## Modules
### backend
REST API server.
**Files:** main.py, models.py

### frontend
React UI.
**Files:** App.tsx, index.ts

## Tech Stack
Python, TypeScript, FastAPI, React
"""
        result = await review(accurate_draft, self.SAMPLE_EXPLORER_OUTPUT, "/tmp")
        assert result["verdict"] == "APPROVE", f"Expected APPROVE, got {result['verdict']}"

    @pytest.mark.asyncio
    async def test_invented_file_returns_revise(self):
        bad_draft = """
# Project Documentation
## Modules
### backend
**Files:** main.py, nonexistent.py, models.py
"""
        result = await review(bad_draft, self.SAMPLE_EXPLORER_OUTPUT, "/tmp")
        assert result["verdict"] == "REVISE", f"Expected REVISE, got {result['verdict']}"

    @pytest.mark.asyncio
    async def test_revise_has_issues(self):
        bad_draft = """# Docs\n## Modules\n### backend\n**Files:** fake.py\n### extra\n**Files:** missing.py\n### frontend\n**Files:** ghost.ts"""
        result = await review(bad_draft, self.SAMPLE_EXPLORER_OUTPUT, "/tmp")
        assert result["verdict"] == "REVISE"
        assert len(result.get("issues", [])) > 0, "REVISE must include issues"

    @pytest.mark.asyncio
    async def test_revise_issues_have_required_keys(self):
        bad_draft = "# Docs\n`fake.py` and `ghost.ts`"
        result = await review(bad_draft, self.SAMPLE_EXPLORER_OUTPUT, "/tmp")
        for issue in result.get("issues", []):
            assert "section" in issue
            assert "problem" in issue
            assert "severity" in issue

    @pytest.mark.asyncio
    async def test_round_number_included(self):
        result = await review("# Docs", self.SAMPLE_EXPLORER_OUTPUT, "/tmp", round_num=3)
        assert result["round"] == 3

    @pytest.mark.asyncio
    async def test_fallback_review_empty_draft(self):
        result = await review("", self.SAMPLE_EXPLORER_OUTPUT, "/tmp")
        assert result["verdict"] in ("APPROVE", "REVISE")
        assert "round" in result

    @pytest.mark.asyncio
    async def test_fallback_review_consistent_format(self):
        result = await review("some text", self.SAMPLE_EXPLORER_OUTPUT, "/tmp")
        assert set(result.keys()) >= {"verdict", "round", "issues"}
        assert result["verdict"] in ("APPROVE", "REVISE")
        assert isinstance(result["issues"], list)
        assert isinstance(result["round"], int)


class TestReviewerWithMCP:
    """Integration tests that connect to MCP server and review a real repo."""

    @pytest.mark.asyncio
    async def test_review_generated_draft_against_site_repo(self):
        import asyncio
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).parent.parent))
        from app.orchestrator.explorer import explore as _explore

        repo = str(Path(__file__).parent.parent)
        explorer_output = await _explore(repo)
        accurate_draft = f"""# Documentation\n## Modules\n"""
        for mod in explorer_output.get("modules", []):
            short = mod["path"].split("/")[-1] or "root"
            accurate_draft += f"### {short}\n**Files:** {', '.join(mod['key_files'][:3])}\n"
        result = await review(accurate_draft, explorer_output, repo)
        assert "verdict" in result
