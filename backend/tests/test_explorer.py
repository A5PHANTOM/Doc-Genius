import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.orchestrator.explorer import explore


class TestExplorerOutputSchema:
    OUTPUT_SCHEMA = {
        "modules": list,
        "entry_points": list,
        "tech_stack": dict,
        "notable_patterns": list,
    }

    MODULE_SCHEMA = {
        "path": str,
        "purpose": str,
        "key_files": list,
        "depends_on": list,
    }

    @pytest.mark.asyncio
    async def test_output_is_valid_json(self):
        result = await explore(str(Path(__file__).parent.parent))
        assert isinstance(result, dict), "Output must be a dict"

    @pytest.mark.asyncio
    async def test_output_has_required_top_level_keys(self):
        result = await explore(str(Path(__file__).parent.parent))
        for key, expected_type in self.OUTPUT_SCHEMA.items():
            assert key in result, f"Missing key: {key}"
            assert isinstance(result[key], expected_type), f"{key} should be {expected_type.__name__}, got {type(result[key]).__name__}"

    @pytest.mark.asyncio
    async def test_modules_have_required_keys(self):
        result = await explore(str(Path(__file__).parent.parent))
        for module in result["modules"]:
            for key, expected_type in self.MODULE_SCHEMA.items():
                assert key in module, f"Module missing key: {key}"
                assert isinstance(module[key], expected_type), f"Module.{key} should be {expected_type.__name__}"

    @pytest.mark.asyncio
    async def test_modules_have_unique_paths(self):
        result = await explore(str(Path(__file__).parent.parent))
        paths = [m["path"] for m in result["modules"]]
        assert len(paths) == len(set(paths)), "Module paths must be unique"

    @pytest.mark.asyncio
    async def test_entry_points_are_strings(self):
        result = await explore(str(Path(__file__).parent.parent))
        assert all(isinstance(ep, str) for ep in result["entry_points"]), "All entry_points must be strings"

    @pytest.mark.asyncio
    async def test_tech_stack_values_are_lists_of_strings(self):
        result = await explore(str(Path(__file__).parent.parent))
        for key, values in result["tech_stack"].items():
            assert isinstance(values, list), f"tech_stack.{key} must be a list"
            assert all(isinstance(v, str) for v in values), f"tech_stack.{key} values must be strings"

    @pytest.mark.asyncio
    async def test_explores_non_empty_repo(self):
        result = await explore(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        assert len(result["modules"]) > 0, "Should find at least one module in the backend dir"
