import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app
from app.api.ws import manager


@pytest.fixture
def client():
    return TestClient(app)


class TestWebSocketConnection:
    def test_websocket_connects_and_receives_connected_event(self, client):
        with client.websocket_connect("/ws/runs/1") as ws:
            data = ws.receive_json()
            assert data["event"] == "connected"
            assert data["run_id"] == 1

    def test_websocket_receives_broadcast(self, client):
        with client.websocket_connect("/ws/runs/2") as ws:
            ws.receive_json()

            import anyio
            anyio.run(manager.broadcast, 2, {"event": "test", "data": "hello"})

            data = ws.receive_json()
            assert data["event"] == "test"
            assert data["data"] == "hello"

    def test_websocket_handles_ping_pong(self, client):
        with client.websocket_connect("/ws/runs/3") as ws:
            ws.receive_json()

            ws.send_text("ping")
            data = ws.receive_json()
            assert data["event"] == "pong"

    def test_multiple_clients_same_run(self, client):
        with (
            client.websocket_connect("/ws/runs/4") as ws1,
            client.websocket_connect("/ws/runs/4") as ws2,
        ):
            ws1.receive_json()
            ws2.receive_json()

            import anyio
            anyio.run(manager.broadcast, 4, {"event": "multi_test"})

            data1 = ws1.receive_json()
            data2 = ws2.receive_json()
            assert data1["event"] == "multi_test"
            assert data2["event"] == "multi_test"

    def test_websocket_streams_agent_status_events(self, client):
        with client.websocket_connect("/ws/runs/5") as ws:
            ws.receive_json()

            import anyio
            anyio.run(manager.broadcast, 5, {
                "event": "agent_status",
                "agent": "explorer",
                "status": "working",
                "detail": "Mapping...",
            })

            data = ws.receive_json()
            assert data["event"] == "agent_status"
            assert data["agent"] == "explorer"
            assert data["status"] == "working"

    def test_websocket_streams_review_round_events(self, client):
        with client.websocket_connect("/ws/runs/6") as ws:
            ws.receive_json()

            import anyio
            anyio.run(manager.broadcast, 6, {
                "event": "review_round",
                "round": 1,
                "verdict": "REVISE",
                "issues": 2,
            })

            data = ws.receive_json()
            assert data["event"] == "review_round"
            assert data["round"] == 1
            assert data["verdict"] == "REVISE"
            assert data["issues"] == 2

    def test_websocket_streams_run_complete_event(self, client):
        with client.websocket_connect("/ws/runs/7") as ws:
            ws.receive_json()

            import anyio
            anyio.run(manager.broadcast, 7, {
                "event": "run_complete",
                "run_id": 7,
            })

            data = ws.receive_json()
            assert data["event"] == "run_complete"
            assert data["run_id"] == 7

    def test_disconnect_cleans_up(self, client):
        with client.websocket_connect("/ws/runs/8") as ws:
            ws.receive_json()
            assert manager.active_connections(8) == 1

        assert manager.active_connections(8) == 0
