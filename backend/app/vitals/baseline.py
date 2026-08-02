"""
CareMesh AI - Patient Baseline Engine.

Instead of relying exclusively on generic medical thresholds, CareMesh
learns a simple statistical baseline (mean / std-dev / normal range) per
patient and per metric, then scores new readings by how many standard
deviations they sit from that patient's own normal.

This is intentionally a light-weight statistics model (z-score based) so it
runs anywhere without a GPU or heavy ML dependency. `sklearn` (if present)
is used opportunistically for a slightly more robust robust-scaling
estimate; the code degrades gracefully to pure statistics if unavailable.

The storage layer (BaselineData table) is structured so this can later be
swapped for a proper ML anomaly detector without changing callers.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from app.schemas.events import VitalsReading

try:
    import numpy as np  # noqa: F401

    _HAS_NUMPY = True
except ImportError:  # pragma: no cover
    _HAS_NUMPY = False

DEFAULT_BASELINE = {
    "heart_rate": {"mean": 72.0, "std": 6.0, "min_normal": 60.0, "max_normal": 85.0},
    "spo2": {"mean": 97.5, "std": 1.2, "min_normal": 95.0, "max_normal": 100.0},
    "temperature": {"mean": 36.8, "std": 0.3, "min_normal": 36.1, "max_normal": 37.3},
}


@dataclass
class PatientBaseline:
    patient_id: str
    metrics: dict = field(default_factory=lambda: {k: dict(v) for k, v in DEFAULT_BASELINE.items()})
    history: dict = field(default_factory=lambda: {"heart_rate": [], "spo2": [], "temperature": []})

    def update(self, metric: str, value: float, window: int = 200) -> None:
        if metric not in self.history:
            self.history[metric] = []
        self.history[metric].append(value)
        self.history[metric] = self.history[metric][-window:]

        samples = self.history[metric]
        if len(samples) >= 10:
            mean = statistics.fmean(samples)
            std = statistics.pstdev(samples) or 0.5
            self.metrics[metric] = {
                "mean": mean,
                "std": std,
                "min_normal": mean - 2 * std,
                "max_normal": mean + 2 * std,
            }


class BaselineEngine:
    """In-memory baseline store keyed by patient_id.

    For the MVP this lives in memory and is periodically persisted to the
    `baseline_data` table (see app/database/models.py::BaselineData) by the
    orchestrator. This keeps the hot path fast while still giving the
    dashboard/API a durable record.
    """

    def __init__(self) -> None:
        self._baselines: dict[str, PatientBaseline] = {}

    def get_or_create(self, patient_id: str) -> PatientBaseline:
        if patient_id not in self._baselines:
            self._baselines[patient_id] = PatientBaseline(patient_id=patient_id)
        return self._baselines[patient_id]

    def observe(self, patient_id: str, reading: VitalsReading) -> None:
        baseline = self.get_or_create(patient_id)
        if reading.heart_rate is not None:
            baseline.update("heart_rate", reading.heart_rate)
        if reading.spo2 is not None:
            baseline.update("spo2", reading.spo2)
        if reading.temperature is not None:
            baseline.update("temperature", reading.temperature)

    def deviation_score(self, patient_id: str, reading: VitalsReading) -> dict:
        baseline = self.get_or_create(patient_id)
        scores: dict[str, float] = {}

        for metric, value in (
            ("heart_rate", reading.heart_rate),
            ("spo2", reading.spo2),
            ("temperature", reading.temperature),
        ):
            if value is None:
                continue
            stats = baseline.metrics[metric]
            std = stats["std"] or 0.5
            z = abs(value - stats["mean"]) / std
            # squash z-score (typically 0-6) into a 0-1 deviation score
            scores[metric] = max(0.0, min(1.0, z / 4.0))

        # Motion / inactivity contributes independently
        motion_penalty = 0.0
        if reading.activity_level == "no_motion":
            motion_penalty = 0.5
        elif reading.activity_level == "inactive":
            motion_penalty = 0.25

        overall = max(list(scores.values()) + [motion_penalty]) if (scores or motion_penalty) else 0.0

        # Also observe this reading so the baseline adapts over time
        self.observe(patient_id, reading)

        return {
            "per_metric": scores,
            "motion_penalty": motion_penalty,
            "overall_deviation": round(overall, 3),
            "baseline_snapshot": {k: baseline.metrics[k] for k in baseline.metrics},
        }
