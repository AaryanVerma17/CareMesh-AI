"""
CareMesh AI - Structured event schemas.

Every event that moves between agents, into the database, or over the
WebSocket conforms to one of these Pydantic models. This keeps the pipeline
typed and self-documenting instead of passing around raw dicts.
"""
from __future__ import annotations

import datetime as dt
import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat() + "Z"


class Severity(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AgentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PROCESSING = "PROCESSING"
    DEGRADED = "DEGRADED"
    OFFLINE = "OFFLINE"


class SensorQuality(str, Enum):
    OK = "OK"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"


class StructuredEvent(BaseModel):
    """Canonical event object shared by all agents."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=_now_iso)
    source: str  # e.g. "vision_agent"
    event_type: str  # e.g. "possible_fall"
    confidence: float = 0.0  # 0.0 - 1.0
    severity: Severity = Severity.LOW
    patient_id: str = "demo-patient"
    metadata: dict[str, Any] = Field(default_factory=dict)


class VitalsReading(BaseModel):
    heart_rate: float | None = None
    spo2: float | None = None
    temperature: float | None = None
    motion_g: float | None = None  # acceleration magnitude in g
    activity_level: str | None = None  # resting|active|inactive|no_motion
    quality: SensorQuality = SensorQuality.OK


class VisionEvent(BaseModel):
    source: str = "vision_agent"
    event_type: str  # presence_detected | possible_fall | inactivity | no_person
    confidence: float
    timestamp: str = Field(default_factory=_now_iso)
    metadata: dict[str, Any] = Field(default_factory=dict)


class VoiceIntent(str, Enum):
    HELP_REQUEST = "help_request"
    CALL_CAREGIVER = "call_caregiver"
    CHECK_IN_RESPONSE_YES = "check_in_response_yes"
    CHECK_IN_RESPONSE_NO_RESPONSE = "no_response"
    DISTRESS = "distress"
    UNKNOWN = "unknown"


class VoiceEvent(BaseModel):
    source: str = "voice_agent"
    transcript: str
    intent: VoiceIntent
    confidence: float
    language: str = "en"
    timestamp: str = Field(default_factory=_now_iso)


class MultimodalEvidence(BaseModel):
    """Output of the Fusion Agent."""

    vision_score: float = 0.0
    motion_score: float = 0.0
    vitals_score: float = 0.0
    voice_score: float = 0.0
    baseline_deviation_score: float = 0.0
    sensor_reliability: float = 1.0  # 1.0 = fully reliable, lower = degraded
    multimodal_agreement: str = "LOW"  # LOW | MODERATE | HIGH
    contributing_factors: list[str] = Field(default_factory=list)
    degraded_modalities: list[str] = Field(default_factory=list)


class RiskAssessment(BaseModel):
    risk_score: int
    severity: Severity
    confidence: int
    event: str
    evidence: list[str]
    recommended_action: str
    disclaimer: str = (
        "Prototype safety score. Not clinically validated. "
        "This system does not diagnose disease and does not replace medical care."
    )
    timestamp: str = Field(default_factory=_now_iso)


class PatientInteractionState(BaseModel):
    status: str  # awaiting_prompt | prompted | awaiting_response | responded_ok | no_response
    prompt: str | None = None
    response: str | None = None
    timestamp: str = Field(default_factory=_now_iso)


class ProtocolResult(BaseModel):
    protocol_id: str
    title: str
    steps: list[str]
    source: str
    matched_query: str


class CaregiverEscalation(BaseModel):
    level: Severity
    action: str
    channel: str  # dashboard | simulated_sms | simulated_email | webhook
    message: str
    timestamp: str = Field(default_factory=_now_iso)


class AgentStatusSnapshot(BaseModel):
    agent_name: str
    status: AgentStatus
    summary: str = ""
    last_output: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=_now_iso)


class SystemSnapshot(BaseModel):
    """Full state pushed to newly-connected dashboard clients."""

    patient: dict[str, Any]
    vitals: VitalsReading
    risk: RiskAssessment | None = None
    agents: list[AgentStatusSnapshot]
    sensors: dict[str, str]
    recent_events: list[StructuredEvent]
    active_alerts: list[dict[str, Any]]
