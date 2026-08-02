"""
CareMesh AI - Vitals Agent.

Responsibility: validate incoming heart rate / SpO2 / temperature / motion
readings, detect abnormal deviations against the patient's own baseline
(see app/vitals/baseline.py), flag sensor failures, and emit structured
vitals events.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.schemas.events import AgentStatus, Severity, StructuredEvent, VitalsReading
from app.vitals.baseline import BaselineEngine

# Generic fallback physiological bounds — used only when a patient has no
# baseline yet. The system prefers the patient's own baseline wherever
# possible (see app/vitals/baseline.py).
GENERIC_BOUNDS = {
    "heart_rate": (50, 110),
    "spo2": (92, 100),
    "temperature": (35.5, 38.0),
}


class VitalsAgent(BaseAgent):
    name = "vitals_agent"

    def __init__(self, baseline_engine: BaselineEngine) -> None:
        super().__init__()
        self.baseline_engine = baseline_engine

    def process_reading(self, patient_id: str, reading: VitalsReading) -> StructuredEvent:
        self.set_status(AgentStatus.PROCESSING, "Validating vitals reading...")

        if reading.quality.value == "FAILED":
            self.set_status(
                AgentStatus.DEGRADED,
                "Sensor unavailable. Continuing with reduced confidence.",
                output=reading.model_dump(),
            )
            return StructuredEvent(
                source=self.name,
                event_type="sensor_failure",
                confidence=1.0,
                severity=Severity.MODERATE,
                patient_id=patient_id,
                metadata={"reading": reading.model_dump()},
            )

        deviation = self.baseline_engine.deviation_score(patient_id, reading)
        event_type = "vitals_normal"
        severity = Severity.LOW

        if deviation["overall_deviation"] >= 0.75:
            event_type = "vitals_critical_deviation"
            severity = Severity.CRITICAL
        elif deviation["overall_deviation"] >= 0.45:
            event_type = "vitals_abnormal"
            severity = Severity.HIGH
        elif deviation["overall_deviation"] >= 0.25:
            event_type = "vitals_mild_deviation"
            severity = Severity.MODERATE

        self.set_status(
            AgentStatus.ACTIVE,
            summary=f"HR {reading.heart_rate}, SpO2 {reading.spo2}, Temp {reading.temperature}",
            output={"reading": reading.model_dump(), "deviation": deviation},
        )

        return StructuredEvent(
            source=self.name,
            event_type=event_type,
            confidence=min(1.0, 0.5 + deviation["overall_deviation"] / 2),
            severity=severity,
            patient_id=patient_id,
            metadata={"reading": reading.model_dump(), "deviation": deviation},
        )
