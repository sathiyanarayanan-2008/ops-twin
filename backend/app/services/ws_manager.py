"""WebSocket connection manager for live project-scoped telemetry and event broadcasts."""

import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, project_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[project_id].add(websocket)

    def disconnect(self, project_id: int, websocket: WebSocket) -> None:
        self._connections[project_id].discard(websocket)

    async def broadcast(self, project_id: int, event_type: str, payload: dict[str, Any]) -> None:
        conns = list(self._connections.get(project_id, ()))
        if not conns:
            return
        message = {"event": event_type, "project_id": project_id, "data": payload}
        stale: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(project_id, ws)


ws_manager = WebSocketManager()
