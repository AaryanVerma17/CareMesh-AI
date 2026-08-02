"""
CareMesh AI - Background simulation loop.

When SIMULATION_MODE is enabled (default), this periodically generates
realistic-looking vitals/motion data around the patient's baseline so the
dashboard has continuous live data even without physical hardware or a
triggered scenario. Explicit scenario triggers (POST /api/simulation/*)
temporarily override this idle behaviour.
"""
from __future__ import annotations

import asyncio
import logging
import random

from app.agents.orchestrator import orchestrator
from app.config import get_settings
from app.schemas.events import VitalsReading

logger = logging.getLogger("caremesh.simulator")


class Simulator:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._task: asyncio.Task | None = None
        self._running = False

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._running = True
            self._task = asyncio.create_task(self._loop())
            logger.info("Simulation loop started (tick=%.1fs)", self.settings.SIMULATION_TICK_SECONDS)

    def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()

    async def _loop(self) -> None:
        while self._running:
            try:
                await self._tick()
            except Exception:
                logger.exception("Simulation tick failed")
            await asyncio.sleep(self.settings.SIMULATION_TICK_SECONDS)

    async def _tick(self) -> None:
        baseline = orchestrator.baseline_engine.get_or_create("demo-patient")
        hr_mean = baseline.metrics["heart_rate"]["mean"]
        spo2_mean = baseline.metrics["spo2"]["mean"]
        temp_mean = baseline.metrics["temperature"]["mean"]

        reading = VitalsReading(
            heart_rate=round(random.gauss(hr_mean, 2.5), 1),
            spo2=round(min(100, max(90, random.gauss(spo2_mean, 0.6))), 1),
            temperature=round(random.gauss(temp_mean, 0.15), 2),
            motion_g=round(random.uniform(0.9, 1.1), 2),
            activity_level=random.choices(
                ["resting", "active", "inactive"], weights=[0.6, 0.3, 0.1]
            )[0],
        )
        await orchestrator.run_cycle(vitals=reading, event_label="ambient_monitoring")


simulator = Simulator()
