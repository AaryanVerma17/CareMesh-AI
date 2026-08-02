"""Tests for app.agents.fusion_agent - deterministic multimodal fusion."""
from app.agents.fusion_agent import FusionAgent
from app.schemas.events import Severity, StructuredEvent


def _vision_event(event_type: str, confidence: float) -> StructuredEvent:
    return StructuredEvent(source="vision_agent", event_type=event_type, confidence=confidence, severity=Severity.LOW)


def _vitals_event(event_type: str, deviation: float, motion_penalty: float = 0.0) -> StructuredEvent:
    return StructuredEvent(
        source="vitals_agent",
        event_type=event_type,
        confidence=0.7,
        severity=Severity.LOW,
        metadata={"deviation": {"overall_deviation": deviation, "motion_penalty": motion_penalty}},
    )


def test_fusion_with_no_events_yields_low_agreement():
    agent = FusionAgent()
    evidence = agent.fuse(None, None, None, sensor_health={})
    assert evidence.multimodal_agreement == "LOW"
    assert evidence.vision_score == 0.0


def test_fusion_combines_fall_and_vitals_signals():
    agent = FusionAgent()
    vision = _vision_event("possible_fall", 0.92)
    vitals = _vitals_event("vitals_abnormal", 0.6, motion_penalty=0.5)
    evidence = agent.fuse(vision, vitals, None, sensor_health={})
    assert evidence.vision_score == 0.92
    assert evidence.motion_score == 0.5
    assert evidence.vitals_score == 0.6
    assert "Vision detected rapid posture change consistent with a fall" in evidence.contributing_factors
    assert evidence.multimodal_agreement in ("MODERATE", "HIGH")


def test_fusion_flags_degraded_sensors():
    agent = FusionAgent()
    evidence = agent.fuse(None, None, None, sensor_health={"MAX30102": "FAILED", "MPU6050": "ONLINE"})
    assert "MAX30102" in evidence.degraded_modalities
    assert evidence.sensor_reliability < 1.0


def test_fusion_voice_no_response_contributes():
    agent = FusionAgent()
    voice = StructuredEvent(source="voice_agent", event_type="voice_no_response", confidence=0.6, severity=Severity.MODERATE)
    evidence = agent.fuse(None, None, voice, sensor_health={})
    assert evidence.voice_score >= 0.6
    assert "Patient did not respond to check-in prompt" in evidence.contributing_factors
