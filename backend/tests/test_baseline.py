"""Tests for app.vitals.baseline - statistical baseline deviation scoring."""
from app.schemas.events import VitalsReading
from app.vitals.baseline import BaselineEngine


def test_reading_near_baseline_has_low_deviation():
    engine = BaselineEngine()
    reading = VitalsReading(heart_rate=72, spo2=98, temperature=36.8, activity_level="resting")
    result = engine.deviation_score("patient-a", reading)
    assert result["overall_deviation"] < 0.3


def test_reading_far_from_baseline_has_high_deviation():
    engine = BaselineEngine()
    reading = VitalsReading(heart_rate=140, spo2=88, temperature=39.5, activity_level="active")
    result = engine.deviation_score("patient-b", reading)
    assert result["overall_deviation"] > 0.5


def test_no_motion_triggers_motion_penalty():
    engine = BaselineEngine()
    reading = VitalsReading(heart_rate=72, spo2=98, temperature=36.8, activity_level="no_motion")
    result = engine.deviation_score("patient-c", reading)
    assert result["motion_penalty"] == 0.5
    assert result["overall_deviation"] >= 0.5


def test_baseline_adapts_over_time():
    engine = BaselineEngine()
    # Feed 15 consistent slightly-elevated readings; baseline should shift
    for _ in range(15):
        engine.observe("patient-d", VitalsReading(heart_rate=90, spo2=97, temperature=37.0))
    baseline = engine.get_or_create("patient-d")
    assert 80 < baseline.metrics["heart_rate"]["mean"] < 100


def test_baseline_is_per_patient_isolated():
    engine = BaselineEngine()
    for _ in range(15):
        engine.observe("patient-e", VitalsReading(heart_rate=110, spo2=97, temperature=37.0))
    patient_e_mean = engine.get_or_create("patient-e").metrics["heart_rate"]["mean"]
    patient_f_mean = engine.get_or_create("patient-f").metrics["heart_rate"]["mean"]
    assert patient_e_mean != patient_f_mean
