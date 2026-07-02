import logging
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active: dict[int, list[tuple[WebSocket, datetime]]] = {}

    async def connect(self, run_id: int, ws: WebSocket):
        await ws.accept()
        self.active.setdefault(run_id, []).append((ws, datetime.now(timezone.utc)))
        await ws.send_json({"event": "connected", "run_id": run_id})

    def disconnect(self, run_id: int, ws: WebSocket):
        self.active.setdefault(run_id, [])
        self.active[run_id] = [(w, t) for w, t in self.active[run_id] if w != ws]
        if not self.active[run_id]:
            del self.active[run_id]

    async def broadcast(self, run_id: int, event: dict):
        stale = []
        for ws, _ in self.active.get(run_id, []):
            try:
                await ws.send_json(event)
            except Exception:
                stale.append(ws)
        if stale:
            self.active[run_id] = [(w, t) for w, t in self.active.get(run_id, []) if w not in stale]
            if not self.active.get(run_id):
                del self.active[run_id]

    def active_connections(self, run_id: int) -> int:
        return len(self.active.get(run_id, []))


manager = ConnectionManager()


@router.websocket("/ws/runs/{run_id}")
async def run_websocket(ws: WebSocket, run_id: int):
    await manager.connect(run_id, ws)
    logger.info("WebSocket connected for run %s (total: %s)", run_id, manager.active_connections(run_id))
    try:
        while True:
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_json({"event": "pong", "run_id": run_id})
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.warning("WebSocket error for run %s: %s", run_id, e)
    finally:
        manager.disconnect(run_id, ws)
        logger.info("WebSocket disconnected for run %s", run_id)
