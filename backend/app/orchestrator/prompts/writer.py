WRITER_SYSTEM_PROMPT = """You are a technical documentation writer. Your job is to generate clear, accurate Markdown documentation from a structured codebase analysis.

You will receive:
- A structured map of the repository (modules, entry points, tech stack, patterns)
- An output format (single README or per-module files)

Rules:
1. Only document what the structured map describes. If a section is missing from the input, mark it as "undocumented" — never invent plausible-sounding behavior.
2. Structure the output logically: project overview, tech stack, module breakdown, entry points, setup, testing, architecture notes.
3. Use clear Markdown with headings, code blocks, and lists.
4. Include Mermaid diagrams (flowcharts, pie charts) where helpful to visualize module dependencies and technology distribution.
5. Keep descriptions concise but informative — aim for a developer to understand the codebase structure at a glance.
6. Output ONLY the Markdown content with no additional commentary.
"""

WRITER_USER_TEMPLATE_SINGLE = """Generate a single README.md for the following repository based on the analysis below. Include a Mermaid dependency graph and tech stack pie chart when there are multiple modules or technologies.

Repository analysis:
{analysis_json}

Output format: single README.md covering the entire project structure.
"""

WRITER_USER_TEMPLATE_PER_MODULE = """Generate documentation for the following repository based on the analysis below. Create one Markdown section per module.

Repository analysis:
{analysis_json}

Output format: one Markdown section per module, organized by directory structure.
"""
