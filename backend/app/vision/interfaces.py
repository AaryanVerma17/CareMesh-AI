"""
CareMesh AI - Vision backend abstraction.

Layer 1: SimulationVisionBackend  - deterministic, no dependencies, default.
Layer 2: OpenCVVisionBackend      - camera capture + motion heuristics.
Layer 3: MediaPipeVisionBackend   - pose landmarks for real fall detection.
Layer 4: YoloVisionBackend        - optional object/person detector.

All backends implement `analyze_frame(forced_event=None) -> dict` with the
same output contract, so VisionAgent never needs to know which backend is
active. Only SimulationVisionBackend is required for the hackathon demo;
the others degrade to "unavailable" if their dependency or camera isn't
present, rather than crashing the app.
"""
from __future__ import annotations

import random
import time
from abc import ABC, abstractmethod

from app.config import get_settings

settings = get_settings()

FALL_METADATA = {
    "posture_change": "rapid",
    "pose_confidence": 0.9,
}


class VisionBackend(ABC):
    name = "base"

    @abstractmethod
    def analyze_frame(self, forced_event: str | None = None) -> dict:
        ...


class SimulationVisionBackend(VisionBackend):
    """Deterministic, dependency-free vision simulator.

    Produces "presence_detected" most of the time, and can be forced into
    "possible_fall" / "inactivity" / "no_person" by the simulation engine
    for reproducible demo scenarios.
    """

    name = "simulation"

    def __init__(self) -> None:
        self._last_seen = time.time()

    def analyze_frame(self, forced_event: str | None = None) -> dict:
        if forced_event:
            confidence = {
                "possible_fall": round(random.uniform(0.85, 0.97), 2),
                "inactivity": round(random.uniform(0.6, 0.8), 2),
                "no_person": round(random.uniform(0.7, 0.9), 2),
                "presence_detected": round(random.uniform(0.9, 0.99), 2),
            }.get(forced_event, 0.7)
            metadata = FALL_METADATA if forced_event == "possible_fall" else {}
            return {"event_type": forced_event, "confidence": confidence, "metadata": metadata}

        # Default idle behaviour: patient is calmly present.
        return {
            "event_type": "presence_detected",
            "confidence": round(random.uniform(0.9, 0.99), 2),
            "metadata": {"simulated": True},
        }


class OpenCVVisionBackend(VisionBackend):
    """Real camera + simple motion-based heuristics.

    Falls back to unavailable if OpenCV or a camera device isn't present —
    the app must never crash because hardware is missing.
    """

    name = "opencv"

    def __init__(self) -> None:
        self._available = False
        try:
            import cv2

            self._cv2 = cv2
            self._capture = cv2.VideoCapture(0)
            self._available = self._capture is not None and self._capture.isOpened()
        except Exception:  # noqa: BLE001
            self._available = False

    def analyze_frame(self, forced_event: str | None = None) -> dict:
        if not self._available:
            return {"event_type": "no_person", "confidence": 0.0, "metadata": {"reason": "camera_unavailable"}}
        # A production implementation would run frame-diff / motion energy
        # here. For the MVP we report presence when the camera is available.
        return {"event_type": "presence_detected", "confidence": 0.6, "metadata": {"backend": "opencv"}}


class MediaPipeVisionBackend(VisionBackend):
    """Pose-landmark based fall heuristic (torso angle + vertical velocity).

    Structured as an interface only for the MVP; wiring in a live MediaPipe
    Pose graph is future work once a camera is available on target hardware.
    """

    name = "mediapipe"

    def analyze_frame(self, forced_event: str | None = None) -> dict:
        try:
            import mediapipe  # noqa: F401
        except Exception:  # noqa: BLE001
            return {"event_type": "no_person", "confidence": 0.0, "metadata": {"reason": "mediapipe_unavailable"}}
        return {"event_type": "presence_detected", "confidence": 0.5, "metadata": {"backend": "mediapipe"}}


class YoloVisionBackend(VisionBackend):
    """Optional YOLO-based person/fall detector. GPU not required to import,
    but real inference needs a model file the prototype does not ship."""

    name = "yolo"

    def analyze_frame(self, forced_event: str | None = None) -> dict:
        return {"event_type": "no_person", "confidence": 0.0, "metadata": {"reason": "yolo_model_not_configured"}}


_BACKENDS = {
    "simulation": SimulationVisionBackend,
    "opencv": OpenCVVisionBackend,
    "mediapipe": MediaPipeVisionBackend,
    "yolo": YoloVisionBackend,
}


def get_vision_backend() -> VisionBackend:
    backend_cls = _BACKENDS.get(settings.VISION_BACKEND, SimulationVisionBackend)
    return backend_cls()
