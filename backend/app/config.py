"""
CareMesh AI - Configuration

Central, environment-driven configuration. Nothing here is a secret;
actual secret values must come from environment variables / .env and are
never hard-coded.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # caremesh-ai/


def _get_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _get_float(name: str, default: float) -> float:
    val = os.getenv(name)
    try:
        return float(val) if val is not None else default
    except ValueError:
        return default


def _get_int(name: str, default: int) -> int:
    val = os.getenv(name)
    try:
        return int(val) if val is not None else default
    except ValueError:
        return default


class Settings:
    # --- General ---
    APP_NAME: str = "CareMesh AI"
    ENV: str = os.getenv("CAREMESH_ENV", "development")
    DEBUG: bool = _get_bool("CAREMESH_DEBUG", True)

    # --- Database ---
    # SQLite by default; DATABASE_URL can be overridden to point at
    # Postgres/Mongo-backed services later without changing app code.
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'caremesh.db'}"
    )

    # --- Simulation ---
    # CareMesh AI runs entirely on simulated sensors unless real hardware
    # adapters are explicitly enabled. This MUST default to True so the
    # prototype never silently pretends to be reading real patient data.
    SIMULATION_MODE: bool = _get_bool("SIMULATION_MODE", True)
    SIMULATION_TICK_SECONDS: float = _get_float("SIMULATION_TICK_SECONDS", 2.0)

    # --- Hardware transport (simulation | http | mqtt) ---
    HARDWARE_TRANSPORT: str = os.getenv("HARDWARE_TRANSPORT", "simulation")
    MQTT_BROKER_HOST: str = os.getenv("MQTT_BROKER_HOST", "localhost")
    MQTT_BROKER_PORT: int = _get_int("MQTT_BROKER_PORT", 1883)

    # --- Vision backend (simulation | opencv | mediapipe | yolo) ---
    VISION_BACKEND: str = os.getenv("VISION_BACKEND", "simulation")

    # --- Voice / LLM provider (none | mock | anthropic | openai) ---
    # The system MUST keep functioning with LLM_PROVIDER=none/mock.
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "mock")
    ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")

    # --- Risk thresholds (0-100), configurable per deployment ---
    # PROTOTYPE ONLY: not clinically validated.
    RISK_LOW_MAX: int = _get_int("RISK_LOW_MAX", 25)
    RISK_MODERATE_MAX: int = _get_int("RISK_MODERATE_MAX", 50)
    RISK_HIGH_MAX: int = _get_int("RISK_HIGH_MAX", 75)
    # anything above RISK_HIGH_MAX is CRITICAL

    # --- Patient response timeout window (seconds) used in emergency demo ---
    PATIENT_RESPONSE_TIMEOUT_SECONDS: float = _get_float(
        "PATIENT_RESPONSE_TIMEOUT_SECONDS", 8.0
    )

    # --- Notification adapters (simulation only for MVP) ---
    NOTIFY_WEBHOOK_URL: str | None = os.getenv("NOTIFY_WEBHOOK_URL")

    # --- CORS ---
    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")


@lru_cache
def get_settings() -> Settings:
    return Settings()
