"""
CareMesh AI - Orchestrator.

This is the conductor of the whole pipeline:

  Sensors -> Event ingestion -> Event bus -> Agents -> Fusion -> Risk engine
  -> Response engine (Patient/Protocol/Caregiver) -> WebSocket -> Dashboard

It owns one instance of each agent, persists structured events/alerts to
the database, and exposes high-level methods used by both the REST API
(POST /api/simulation/*) and the background simulation loop.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging

from app.agents.caregiver_agent import CaregiverAgent
from app.agents.fusion_agent import FusionAgent
from app.agents.patient_agent import PatientAgent
from app.agents.protocol_agent import ProtocolAgent
from app.agents.risk_agent import RiskAgent
from app.agents.vision_agent import VisionAgent
from app.agents.vitals_agent import VitalsAgent
from app.agents.voice_agent import VoiceAgent
from app.config import get_settings
from app.database.db import init_db, session_scope
from app.database.models import Alert, Event, Patient
from app.realtime.connection_manager import manager
from app.risk.engine import recommended_action_for
from app.schemas.events import RiskAssessment, Severity, StructuredEvent, VitalsReading
from app.vitals.baseline import BaselineEngine

logger = logging.getLogger("caremesh.orchestrator")

DEFAULT_PATIENT_ID = "demo-patient"
DEFAULT_PATIENT_NAME = "Demo Patient"

SENSOR_NAMES = ["MAX30102", "MPU6050", "MLX90614", "SOS_BUTTON", "CAMERA", "MICROPHONE", "NETWORK"]


class Orchestrator:
    def __init__(self) -> None:
        self.settings = get_settings()
        init_db()

        self.baseline_engine = BaselineEngine()
        self.vision_agent = VisionAgent()
        self.vitals_agent = VitalsAgent(self.baseline_engine)
        self.voice_agent = VoiceAgent()
        self.fusion_agent = FusionAgent()
        self.risk_agent = RiskAgent()
        self.protocol_agent = ProtocolAgent()
        self.patient_agent = PatientAgent(self.voice_agent)
        self.caregiver_agent = CaregiverAgent()

        self.sensor_health: dict[str, str] = {name: "ONLINE" for name in SENSOR_NAMES}
        self.latest_vitals = VitalsReading(
            heart_rate=72, spo2=98, temperature=36.8, motion_g=1.0, activity_level="resting"
        )
        self.latest_risk: RiskAssessment | None = None
        self.monitoring_status = "SAFE"
        self.recent_events: list[StructuredEvent] = []
        self.active_alerts: list[dict] = []
        self.history: dict[str, list[dict]] = {
            "heart_rate": [], "spo2": [], "temperature": [], "risk_score": [], "activity": []
        }

        self._ensure_patient()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _ensure_patient(self) -> None:
        with session_scope() as db:
            patient = db.get(Patient, DEFAULT_PATIENT_ID)
            if patient is None:
                patient = Patient(
                    id=DEFAULT_PATIENT_ID,
                    name=DEFAULT_PATIENT_NAME,
                    age=74,
                    condition_notes="Prototype demo profile. Not a real patient.",
                    monitoring_status="SAFE",
                )
                db.add(patient)

    # ------------------------------------------------------------------
    # Persistence + broadcast helpers
    # ------------------------------------------------------------------
    def _persist_event(self, event: StructuredEvent) -> None:
        with session_scope() as db:
            db.add(
                Event(
                    event_id=event.event_id,
                    patient_id=event.patient_id,
                    source=event.source,
                    event_type=event.event_type,
                    confidence=event.confidence,
                    severity=event.severity.value,
                    payload=event.metadata,
                    timestamp=dt.datetime.now(dt.timezone.utc),
                )
            )
        self.recent_events.append(event)
        self.recent_events = self.recent_events[-200:]

    def _persist_alert(self, assessment: RiskAssessment, event_id: str | None = None) -> dict:
        alert = {
            "id": event_id or assessment.timestamp,
            "patient_id": DEFAULT_PATIENT_ID,
            "severity": assessment.severity.value,
            "title": f"{assessment.severity.value} - {assessment.event.replace('_', ' ').title()}",
            "message": assessment.recommended_action,
            "evidence": assessment.evidence,
            "timestamp": assessment.timestamp,
        }
        with session_scope() as db:
            db.add(
                Alert(
                    patient_id=DEFAULT_PATIENT_ID,
                    severity=assessment.severity.value,
                    title=alert["title"],
                    message=alert["message"],
                    evidence=assessment.evidence,
                )
            )
        self.active_alerts.insert(0, alert)
        self.active_alerts = self.active_alerts[:50]
        return alert

    async def _broadcast(self, msg_type: str, data: dict) -> None:
        await manager.broadcast({"type": msg_type, "data": data, "timestamp": dt.datetime.now(dt.timezone.utc).isoformat() + "Z"})

    def _record_history(self, reading: VitalsReading, risk_score: int | None) -> None:
        ts = dt.datetime.now(dt.timezone.utc).isoformat() + "Z"
        if reading.heart_rate is not None:
            self.history["heart_rate"].append({"t": ts, "v": reading.heart_rate})
        if reading.spo2 is not None:
            self.history["spo2"].append({"t": ts, "v": reading.spo2})
        if reading.temperature is not None:
            self.history["temperature"].append({"t": ts, "v": reading.temperature})
        if risk_score is not None:
            self.history["risk_score"].append({"t": ts, "v": risk_score})
        self.history["activity"].append({"t": ts, "v": reading.activity_level or "unknown"})
        for key in self.history:
            self.history[key] = self.history[key][-120:]

    # ------------------------------------------------------------------
    # Core pipeline step
    # ------------------------------------------------------------------
    async def run_cycle(
        self,
        vitals: VitalsReading | None = None,
        forced_vision_event: str | None = None,
        voice_transcript: str | None = None,
        no_patient_response: bool = False,
        event_label: str = "monitoring_update",
    ) -> RiskAssessment:
        """Runs one full pass through the pipeline and broadcasts updates."""

        reading = vitals or self.latest_vitals
        self.latest_vitals = reading

        vision_event = self.vision_agent.process_frame(forced_event=forced_vision_event)
        self._persist_event(vision_event)

        vitals_event = self.vitals_agent.process_reading(DEFAULT_PATIENT_ID, reading)
        self._persist_event(vitals_event)

        voice_event = None
        if voice_transcript is not None:
            voice_event = self.voice_agent.process(DEFAULT_PATIENT_ID, transcript=voice_transcript)
            if voice_event:
                self._persist_event(voice_event)

        evidence = self.fusion_agent.fuse(vision_event, vitals_event, voice_event, self.sensor_health)
        assessment = self.risk_agent.assess(evidence, event_label=event_label, no_patient_response=no_patient_response)
        self.latest_risk = assessment

        self.monitoring_status = assessment.severity.value if assessment.severity != Severity.LOW else "SAFE"
        with session_scope() as db:
            patient = db.get(Patient, DEFAULT_PATIENT_ID)
            if patient:
                patient.monitoring_status = self.monitoring_status

        self._record_history(reading, assessment.risk_score)

        alert = None
        escalation = None
        if assessment.severity in (Severity.HIGH, Severity.CRITICAL):
            protocol = self.protocol_agent.lookup(event_label)
            escalation = self.caregiver_agent.evaluate(assessment)
            alert = self._persist_alert(assessment)
            await self._broadcast("alert", {**alert, "protocol": protocol.model_dump(), "escalation": escalation.model_dump() if escalation else None})
        elif assessment.severity == Severity.MODERATE:
            self.caregiver_agent.evaluate(assessment)

        await self._broadcast("risk_update", assessment.model_dump())
        await self._broadcast("vitals_update", reading.model_dump())
        await self._broadcast("agent_status", {"agents": [a.snapshot().model_dump() for a in self.all_agents()]})
        await self._broadcast("event", vision_event.model_dump())
        await self._broadcast("event", vitals_event.model_dump())
        if voice_event:
            await self._broadcast("event", voice_event.model_dump())

        return assessment

    def all_agents(self) -> list:
        return [
            self.vision_agent,
            self.vitals_agent,
            self.voice_agent,
            self.fusion_agent,
            self.risk_agent,
            self.protocol_agent,
            self.patient_agent,
            self.caregiver_agent,
        ]

    # ------------------------------------------------------------------
    # High-level emergency workflow (used by SIMULATE FALL EMERGENCY)
    # ------------------------------------------------------------------
    async def simulate_fall_emergency(self, patient_responds: bool = False) -> dict:
        """Runs the full, judge-friendly emergency demonstration sequence."""
        timeline: list[dict] = []

        def _log(step: str, detail: str) -> None:
            timeline.append({"step": step, "detail": detail, "timestamp": dt.datetime.now(dt.timezone.utc).isoformat() + "Z"})

        _log("baseline", "Patient monitoring nominal prior to event.")

        fall_vitals = VitalsReading(
            heart_rate=self.baseline_engine.get_or_create(DEFAULT_PATIENT_ID).metrics["heart_rate"]["mean"] + 22,
            spo2=95,
            temperature=36.9,
            motion_g=2.8,
            activity_level="no_motion",
        )

        _log("vision_agent", "Possible fall detected from camera feed.")
        _log("vitals_agent", "Sudden acceleration + motion loss detected.")

        assessment = await self.run_cycle(
            vitals=fall_vitals,
            forced_vision_event="possible_fall",
            event_label="suspected_fall",
        )
        _log("fusion_agent", "Multimodal agreement computed from vision+motion+vitals.")
        _log("risk_agent", f"Risk elevated to {assessment.risk_score} ({assessment.severity.value}).")

        prompt_state = self.patient_agent.prompt_check_in()
        _log("patient_agent", f'Prompted patient: "{prompt_state.prompt}"')
        await self._broadcast("patient_interaction", prompt_state.model_dump())

        await asyncio.sleep(0.3)  # brief pause so the dashboard shows the prompt stage distinctly

        if patient_responds:
            response_state = self.patient_agent.record_response("I'm okay")
            _log("patient_agent", "Patient responded: I'm okay.")
            await self._broadcast("patient_interaction", response_state.model_dump())

            final_assessment = await self.run_cycle(
                vitals=VitalsReading(**{**fall_vitals.model_dump(), "activity_level": "active"}),
                forced_vision_event="presence_detected",
                voice_transcript="I'm okay",
                event_label="suspected_fall_resolved",
            )
            _log("risk_agent", f"Risk decreased to {final_assessment.risk_score} after confirmed response.")
        else:
            response_state = self.patient_agent.record_response(None)
            _log("patient_agent", "No response received from patient within timeout window.")
            await self._broadcast("patient_interaction", response_state.model_dump())

            final_assessment = await self.run_cycle(
                vitals=fall_vitals,
                forced_vision_event="possible_fall",
                no_patient_response=True,
                event_label="suspected_fall",
            )
            _log("risk_agent", f"Risk escalated to {final_assessment.risk_score} ({final_assessment.severity.value}).")

            protocol = self.protocol_agent.lookup("no_response suspected_fall")
            _log("protocol_agent", f"Retrieved protocol: {protocol.title}")

            escalation = self.caregiver_agent.evaluate(final_assessment)
            if escalation:
                _log("caregiver_agent", f"Escalation dispatched via {escalation.channel}.")

        _log("system", "Continuous monitoring resumed after workflow completion.")

        await self._broadcast("emergency_timeline", {"timeline": timeline, "final_assessment": final_assessment.model_dump()})
        return {"timeline": timeline, "final_assessment": final_assessment.model_dump()}

    # ------------------------------------------------------------------
    # Sensor failure / recovery
    # ------------------------------------------------------------------
    async def simulate_sensor_failure(self, sensor: str = "MAX30102") -> None:
        self.sensor_health[sensor] = "FAILED"
        failed_reading = VitalsReading(
            heart_rate=None, spo2=None, temperature=self.latest_vitals.temperature, quality="FAILED"
        )
        await self.run_cycle(vitals=failed_reading, event_label="sensor_failure")
        await self._broadcast("sensor_health", self.sensor_health)

    async def recover_sensor(self, sensor: str = "MAX30102") -> None:
        self.sensor_health[sensor] = "ONLINE"
        baseline = self.baseline_engine.get_or_create(DEFAULT_PATIENT_ID)
        recovered_reading = VitalsReading(
            heart_rate=baseline.metrics["heart_rate"]["mean"],
            spo2=baseline.metrics["spo2"]["mean"],
            temperature=baseline.metrics["temperature"]["mean"],
            motion_g=1.0,
            activity_level="resting",
            quality="OK",
        )
        await self.run_cycle(vitals=recovered_reading, event_label="sensor_recovered")
        await self._broadcast("sensor_health", self.sensor_health)

    async def simulate_sos(self) -> RiskAssessment:
        assessment = await self.run_cycle(
            forced_vision_event="presence_detected",
            no_patient_response=False,
            event_label="sos_pressed",
        )
        # SOS is always CRITICAL regardless of computed score, per protocol.
        assessment.severity = Severity.CRITICAL
        assessment.risk_score = max(assessment.risk_score, 95)
        assessment.evidence.append("SOS button pressed by patient")
        assessment.recommended_action = recommended_action_for(Severity.CRITICAL)
        alert = self._persist_alert(assessment)
        protocol = self.protocol_agent.lookup("sos_pressed")
        escalation = self.caregiver_agent.evaluate(assessment)
        await self._broadcast("alert", {**alert, "protocol": protocol.model_dump(), "escalation": escalation.model_dump() if escalation else None})
        await self._broadcast("risk_update", assessment.model_dump())
        return assessment

    async def simulate_voice_distress(self, phrase: str = "I need help") -> RiskAssessment:
        return await self.run_cycle(voice_transcript=phrase, event_label="voice_distress")

    async def simulate_abnormal_vitals(self) -> RiskAssessment:
        baseline = self.baseline_engine.get_or_create(DEFAULT_PATIENT_ID)
        abnormal = VitalsReading(
            heart_rate=baseline.metrics["heart_rate"]["mean"] + 35,
            spo2=baseline.metrics["spo2"]["mean"] - 6,
            temperature=baseline.metrics["temperature"]["mean"] + 1.4,
            motion_g=1.0,
            activity_level="active",
        )
        return await self.run_cycle(vitals=abnormal, event_label="abnormal_vitals")

    async def simulate_normal(self) -> RiskAssessment:
        baseline = self.baseline_engine.get_or_create(DEFAULT_PATIENT_ID)
        normal = VitalsReading(
            heart_rate=baseline.metrics["heart_rate"]["mean"],
            spo2=baseline.metrics["spo2"]["mean"],
            temperature=baseline.metrics["temperature"]["mean"],
            motion_g=1.0,
            activity_level="resting",
        )
        self.patient_agent.reset()
        return await self.run_cycle(vitals=normal, forced_vision_event="presence_detected", event_label="normal_activity")

    def snapshot(self) -> dict:
        with session_scope() as db:
            patient = db.get(Patient, DEFAULT_PATIENT_ID)
            patient_data = {
                "id": patient.id if patient else DEFAULT_PATIENT_ID,
                "name": patient.name if patient else DEFAULT_PATIENT_NAME,
                "age": patient.age if patient else 74,
                "monitoring_status": patient.monitoring_status if patient else self.monitoring_status,
            }

        return {
            "patient": patient_data,
            "vitals": self.latest_vitals.model_dump(),
            "risk": self.latest_risk.model_dump() if self.latest_risk else None,
            "agents": [a.snapshot().model_dump() for a in self.all_agents()],
            "sensors": self.sensor_health,
            "recent_events": [e.model_dump() for e in self.recent_events[-30:]],
            "active_alerts": self.active_alerts[:20],
            "history": self.history,
        }


orchestrator = Orchestrator()
