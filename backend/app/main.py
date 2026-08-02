"""
CareMesh AI - FastAPI application entrypoint.

Run with:
    uvicorn app.main:app --reload --port 8000
(from the backend/ directory, with the virtualenv active)
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.agents.orchestrator import orchestrator
from app.api.routes import router as api_router
from app.config import get_settings
from app.database.db import init_db
from app.realtime.connection_manager import manager
from app.simulation.simulator import simulator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("caremesh.main")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("CareMesh AI backend starting. simulation_mode=%s", settings.SIMULATION_MODE)
    if settings.SIMULATION_MODE:
        simulator.start()
    yield
    simulator.stop()
    logger.info("CareMesh AI backend shutting down.")


app = FastAPI(
    title="CareMesh AI",
    description=(
        "Agentic Multimodal Healthcare Safety & Remote Monitoring System (prototype). "
        "This system performs SAFETY MONITORING only. It does not diagnose disease, "
        "does not provide medical treatment advice, and does not replace professional "
        "medical care or emergency services."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "app": "CareMesh AI",
        "status": "running",
        "docs": "/docs",
        "websocket": "/ws",
        "disclaimer": "Prototype safety monitoring system. Not a diagnostic device.",
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send the full current state immediately so a newly-connected
        # dashboard doesn't have to wait for the next tick.
        await websocket.send_json({"type": "snapshot", "data": orchestrator.snapshot()})
        while True:
            # The dashboard is push-only from the server's perspective, but
            # we still read to detect disconnects and allow future
            # client -> server control messages (e.g. ack alert).
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
