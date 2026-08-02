"""
CareMesh AI - WebSocket connection manager.

Tracks connected dashboard clients and broadcasts structured JSON messages
to all of them. Disconnected sockets are pruned automatically.
"""
from __future__ import annotations

import json
import logging

from fastapi import WebSocket

logger = logging.getLogger("caremesh.ws")


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("Dashboard client connected (%d active)", len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("Dashboard client disconnected (%d active)", len(self.active_connections))

    async def broadcast(self, message: dict) -> None:
        dead: list[WebSocket] = []
        payload = json.dumps(message, default=str)
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception:  # noqa: BLE001
                dead.append(connection)
        for d in dead:
            self.disconnect(d)


manager = ConnectionManager()
