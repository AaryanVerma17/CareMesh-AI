"""Tests for app.risk.engine - the pure risk-scoring function."""
from app.risk.engine import compute_risk, severity_for_score
from app.schemas.events import MultimodalEvidence, Severity


def test_low_risk_when_no_evidence():
    evidence = MultimodalEvidence()
    assessment = compute_risk(evidence)
    assert assessment.severity == Severity.LOW
    assert assessment.risk_score <= 25


def test_risk_increases_with_fall_evidence():
    evidence = MultimodalEvidence(
        vision_score=0.9,
        motion_score=0.8,
        vitals_score=0.6,
        multimodal_agreement="HIGH",
        contributing_factors=["Vision detected rapid posture change"],
    )
    assessment = compute_risk(evidence, event_label="suspected_fall")
    assert assessment.risk_score > 50
    assert assessment.severity in (Severity.HIGH, Severity.CRITICAL)


def test_no_response_pushes_toward_critical():
    evidence = MultimodalEvidence(
        vision_score=0.9,
        motion_score=0.85,
        vitals_score=0.6,
        multimodal_agreement="HIGH",
    )
    with_response = compute_risk(evidence, no_patient_response=False)
    without_response = compute_risk(evidence, no_patient_response=True)
    assert without_response.risk_score >= with_response.risk_score
    assert "No patient response to check-in prompt" in without_response.evidence


def test_severity_bands_are_monotonic():
    assert severity_for_score(0) == Severity.LOW
    assert severity_for_score(25) == Severity.LOW
    assert severity_for_score(26) == Severity.MODERATE
    assert severity_for_score(50) == Severity.MODERATE
    assert severity_for_score(51) == Severity.HIGH
    assert severity_for_score(75) == Severity.HIGH
    assert severity_for_score(76) == Severity.CRITICAL
    assert severity_for_score(100) == Severity.CRITICAL


def test_risk_score_bounded_0_to_100():
    extreme = MultimodalEvidence(
        vision_score=1.0, motion_score=1.0, vitals_score=1.0, voice_score=1.0,
        baseline_deviation_score=1.0, multimodal_agreement="HIGH",
    )
    assessment = compute_risk(extreme, no_patient_response=True)
    assert 0 <= assessment.risk_score <= 100


def test_disclaimer_always_present():
    assessment = compute_risk(MultimodalEvidence())
    assert "not clinically validated" in assessment.disclaimer.lower()
