"""
CareMesh AI - Risk Engine.

Pure, deterministic scoring function that turns MultimodalEvidence into a
0-100 risk score + severity band. Kept separate from RiskAgent so it can be
unit tested directly without agent/event-bus plumbing.

IMPORTANT: These are prototype safety heuristics, not clinically validated
scoring. Thresholds are configurable via app.config.Settings.
"""
from __future__ import annotations

from app.config import get_settings
from app.schemas.events import MultimodalEvidence, RiskAssessment, Severity

# Weights are intentionally simple/explainable for a hackathon MVP.
WEIGHTS = {
    "vision": 0.30,
    "motion": 0.15,
    "vitals": 0.25,
    "voice": 0.20,
    "baseline": 0.10,
}


def severity_for_score(score: int) -> Severity:
    settings = get_settings()
    if score <= settings.RISK_LOW_MAX:
        return Severity.LOW
    if score <= settings.RISK_MODERATE_MAX:
        return Severity.MODERATE
    if score <= settings.RISK_HIGH_MAX:
        return Severity.HIGH
    return Severity.CRITICAL


def recommended_action_for(severity: Severity) -> str:
    return {
        Severity.LOW: "Continue routine monitoring.",
        Severity.MODERATE: "Interact with patient via voice check-in.",
        Severity.HIGH: "Notify caregiver and prepare escalation.",
        Severity.CRITICAL: "Immediate caregiver escalation and protocol activation.",
    }[severity]


def compute_risk(
    evidence: MultimodalEvidence,
    event_label: str = "monitoring_update",
    no_patient_response: bool = False,
) -> RiskAssessment:
    weighted = (
        WEIGHTS["vision"] * evidence.vision_score
        + WEIGHTS["motion"] * evidence.motion_score
        + WEIGHTS["vitals"] * evidence.vitals_score
        + WEIGHTS["voice"] * evidence.voice_score
        + WEIGHTS["baseline"] * evidence.baseline_deviation_score
    )

    # Agreement across modalities amplifies confidence in the score rather
    # than being double counted into the score itself.
    agreement_bonus = {"LOW": 0.0, "MODERATE": 0.08, "HIGH": 0.18}[evidence.multimodal_agreement]
    weighted = min(1.0, weighted + agreement_bonus)

    evidence_list = list(evidence.contributing_factors)

    if no_patient_response:
        weighted = min(1.0, weighted + 0.15)
        evidence_list.append("No patient response to check-in prompt")

    risk_score = round(weighted * 100)
    risk_score = max(0, min(100, risk_score))
    severity = severity_for_score(risk_score)

    confidence = round(evidence.sensor_reliability * (60 + 40 * (1 if evidence.multimodal_agreement == "HIGH" else 0.5 if evidence.multimodal_agreement == "MODERATE" else 0.2)))
    confidence = max(0, min(100, int(confidence)))

    if not evidence_list:
        evidence_list = ["No significant deviations detected across monitored modalities."]

    return RiskAssessment(
        risk_score=risk_score,
        severity=severity,
        confidence=confidence,
        event=event_label,
        evidence=evidence_list,
        recommended_action=recommended_action_for(severity),
    )
