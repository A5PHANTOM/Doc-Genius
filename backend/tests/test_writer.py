import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.orchestrator.writer import write, _template_standard, _template_per_module, generate_variants


class TestWriterOutput:
    SAMPLE_EXPLORER_OUTPUT = {
        "modules": [
            {
                "path": "/project/backend",
                "purpose": "REST API server",
                "key_files": ["main.py", "models.py"],
                "depends_on": [],
            },
            {
                "path": "/project/frontend",
                "purpose": "React UI",
                "key_files": ["App.tsx", "index.ts"],
                "depends_on": ["/project/backend"],
            },
        ],
        "entry_points": ["/project/backend/main.py", "/project/frontend/src/index.ts"],
        "tech_stack": {
            "language": ["TypeScript", "Python"],
            "framework": ["FastAPI", "React"],
            "database": ["PostgreSQL"],
            "testing": [],
        },
        "notable_patterns": ["Repository pattern for DB access"],
    }

    @pytest.mark.asyncio
    async def test_writer_produces_string(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert isinstance(result, str), "Writer output must be a string"

    @pytest.mark.asyncio
    async def test_writer_output_non_empty(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert len(result.strip()) > 0, "Writer output should not be empty"

    @pytest.mark.asyncio
    async def test_writer_contains_expected_sections(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert "# Project Documentation" in result
        assert "## Tech Stack" in result
        assert "## Entry Points" in result
        assert "## Modules" in result

    @pytest.mark.asyncio
    async def test_writer_includes_tech_stack_data(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert "TypeScript" in result
        assert "Python" in result
        assert "FastAPI" in result
        assert "React" in result

    @pytest.mark.asyncio
    async def test_writer_includes_entry_points(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert "main.py" in result
        assert "index.ts" in result

    @pytest.mark.asyncio
    async def test_writer_includes_modules(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert "backend" in result
        assert "frontend" in result

    @pytest.mark.asyncio
    async def test_writer_includes_module_files(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT)
        assert "main.py" in result
        assert "App.tsx" in result

    @pytest.mark.asyncio
    async def test_writer_per_module_format(self):
        result = await write(self.SAMPLE_EXPLORER_OUTPUT, output_format="per_module")
        assert isinstance(result, str)
        assert len(result.strip()) > 0
        assert "Module:" in result
        assert "**Path:**" in result

    @pytest.mark.asyncio
    async def test_template_readme_is_markdown(self):
        result = _template_standard(self.SAMPLE_EXPLORER_OUTPUT)
        assert result.startswith("#"), "Should start with Markdown heading"
        assert "backend" in result
        assert "frontend" in result

    @pytest.mark.asyncio
    async def test_generate_variants_returns_three(self):
        variants = await generate_variants(self.SAMPLE_EXPLORER_OUTPUT)
        assert isinstance(variants, list)
        assert len(variants) == 3
        for v in variants:
            assert isinstance(v, str)
            assert len(v.strip()) > 0

    @pytest.mark.asyncio
    async def test_template_per_module_has_separators(self):
        result = _template_per_module(self.SAMPLE_EXPLORER_OUTPUT)
        assert "---" in result, "Should have section separators"

    @pytest.mark.asyncio
    async def test_writer_empty_input(self):
        result = await write({"modules": [], "entry_points": [], "tech_stack": {}, "notable_patterns": []})
        assert isinstance(result, str)
        assert len(result.strip()) > 0
