"""
CareMesh AI - REST API routes.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agents.orchestrator import orchestrator

router = APIRouter()


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "app": "CareMesh AI",
        "simulation_mode": orchestrator.settings.SIMULATION_MODE,
        "disclaimer": "Prototype safety monitoring system. Not a diagnostic device.",
    }


@router.get("/patient")
async def get_patient():
    snap = orchestrator.snapshot()
    return snap["patient"]


@router.get("/vitals")
async def get_vitals():
    return orchestrator.latest_vitals.model_dump()


@router.get("/risk")
async def get_risk():
    if orchestrator.latest_risk is None:
        raise HTTPException(status_code=404, detail="No risk assessment computed yet.")
    return orchestrator.latest_risk.model_dump()


@router.get("/events")
async def get_events(limit: int = 50):
    return [e.model_dump() for e in orchestrator.recent_events[-limit:]]


@router.get("/agents")
async def get_agents():
    return [a.snapshot().model_dump() for a in orchestrator.all_agents()]


@router.get("/sensors")
async def get_sensors():
    return orchestrator.sensor_health


@router.get("/alerts")
async def get_alerts():
    return orchestrator.active_alerts


@router.get("/history")
async def get_history():
    return orchestrator.history


@router.get("/snapshot")
async def get_snapshot():
    return orchestrator.snapshot()


# ----------------------------------------------------------------------
# Simulation control endpoints
# ----------------------------------------------------------------------

class VoicePayload(BaseModel):
    phrase: str = "I need help"


class SensorPayload(BaseModel):
    sensor: str = "MAX30102"


class EmergencyPayload(BaseModel):
    patient_responds: bool = False


@router.post("/simulation/normal")
async def sim_normal():
    result = await orchestrator.simulate_normal()
    return result.model_dump()


@router.post("/simulation/fall")
async def sim_fall():
    result = await orchestrator.run_cycle(forced_vision_event="possible_fall", event_label="suspected_fall")
    return result.model_dump()


@router.post("/simulation/emergency")
async def sim_emergency(payload: EmergencyPayload):
    return await orchestrator.simulate_fall_emergency(patient_responds=payload.patient_responds)


@router.post("/simulation/voice")
async def sim_voice(payload: VoicePayload):
    result = await orchestrator.simulate_voice_distress(phrase=payload.phrase)
    return result.model_dump()


@router.post("/simulation/sos")
async def sim_sos():
    result = await orchestrator.simulate_sos()
    return result.model_dump()


@router.post("/simulation/abnormal-vitals")
async def sim_abnormal_vitals():
    result = await orchestrator.simulate_abnormal_vitals()
    return result.model_dump()


@router.post("/simulation/sensor-failure")
async def sim_sensor_failure(payload: SensorPayload):
    await orchestrator.simulate_sensor_failure(sensor=payload.sensor)
    return {"sensor": payload.sensor, "status": "FAILED"}


@router.post("/simulation/recover")
async def sim_recover(payload: SensorPayload):
    await orchestrator.recover_sensor(sensor=payload.sensor)
    return {"sensor": payload.sensor, "status": "ONLINE"}
