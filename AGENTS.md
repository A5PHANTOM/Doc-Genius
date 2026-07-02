# AGENTS.md — DocGenius

DocGenius auto-generates code documentation via three specialized agents (Explorer → Writer ↔ Reviewer) in a capped review loop. Stack: React + Vite + Tailwind (frontend) + FastAPI async + SQLAlchemy/SQLite (backend) + OpenCode/DeepSeek V4 (agent runtime) + custom MCP server.

Full spec: `docs/DocGenius-Project-Document.md.pdf`

---

## Setup

```bash
# Backend
cd backend && python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev
```

Env (`backend/.env`): `OPENCODE_API_KEY=... | MODEL=deepseek-v4 | DB_URL=sqlite+aiosqlite:///./docgenius.db | REPO_ROOT_WHITELIST=/path/to/allowed/repos`

## Tests

```bash
cd backend && source venv/bin/activate && pytest tests/ -v
```

---

## Architecture rules (non-negotiable)

- **Explorer** reports only what MCP tools observed — no inferring. Unknown areas → `notable_patterns`.
- **Writer** documents only what Explorer reported. Missing sections → "undocumented", not invented.
- **Reviewer** re-checks against actual code via MCP tools, not just the Writer's draft.
- **Review loop hard-capped** at `max_rounds` (default 3). Unapproved by final round → `needs_human_review`. Never auto-approve or loop infinitely.
- **MCP tools are read-only.** All writes through `POST /api/runs/{id}/approve` only.
- Don't merge Writer+Reviewer, add auth/multi-user, or remove the round cap.

## Safety

- MCP paths validated against repo root — reject `../` or any path resolving outside.
- File reads size-capped (50KB default).
- `POST /api/runs/{id}/approve` is the only write-to-disk path. Default: write files only, git commit is opt-in.

## API endpoints

| Method | Path | Description |
|---|---|---|
| POST | /api/runs | Start run (body: repo_path, output_format, max_rounds) |
| GET | /api/runs | List past runs |
| GET | /api/runs/{id} | Run detail — transcript, rounds, final docs |
| POST | /api/runs/{id}/approve | Human approves → write + optional git commit |
| POST | /api/runs/{id}/reject | Discard output |
| WS | /ws/runs/{id} | Stream events |

WebSocket event types:
- `{"event":"agent_status","agent":"explorer|writer|reviewer","status":"idle|working|done","detail":"..."}`
- `{"event":"review_round","round":N,"verdict":"REVISE|APPROVE","issues":N}`
- `{"event":"run_complete","run_id":N}`

## Data model (Run)

Fields: `repo_path`, `status` (pending|running|needs_review|approved|rejected), `rounds_taken`, `final_docs` (markdown), `transcript` (JSON)

## File layout

```
backend/app/{main.py, api/{runs.py,ws.py}, orchestrator/{explorer.py,writer.py,reviewer.py,loop.py, prompts/*.py}, mcp_server/tools.py, models/run.py, db.py}
frontend/src/{pages/{NewRun,LiveRun,Result,History}.jsx, components/{AgentCard,ReviewStepper,LiveFeed}.jsx, hooks/useRunSocket.js, api/client.js}
backend/tests/{test_explorer.py,test_writer.py,test_reviewer.py,test_loop.py,test_websocket.py}
```

## Conventions

- FastAPI async endpoints for I/O. Pydantic models for all schemas. Type hints required.
- Prompt templates in `orchestrator/prompts/*.py` — not inlined in logic.
- SQLAlchemy models in `models/`, one file per table.
- React: functional components + hooks only. Tailwind. One file per component.
- WebSocket hook: `hooks/useRunSocket.js`. API calls: `api/client.js` (no raw fetch).
- No emojis. Colors: yellow-green (#BAFF39), dim grey (#6E6E6E), white (#FFFFFF). Glassmorphism.
- Commit messages: `feat:|fix:|docs:|refactor:` prefixes.
- `.env` gitignored, secrets never committed.
