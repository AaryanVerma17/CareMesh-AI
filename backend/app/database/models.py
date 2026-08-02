"""
CareMesh AI - ORM models.

Tables:
  patients        - demo patient records + baseline vitals summary
  sensor_readings - raw/simulated sensor samples
  events          - structured agent/system events (the event log)
  alerts          - escalation-worthy alerts derived from events
  agent_events    - per-agent status + output snapshots
  baseline_data   - rolling statistical baseline per patient/metric
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, default="Demo Patient")
    age: Mapped[int] = mapped_column(Integer, default=72)
    condition_notes: Mapped[str] = mapped_column(Text, default="Prototype demo profile.")
    monitoring_status: Mapped[str] = mapped_column(String, default="SAFE")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)

    baselines: Mapped[list[BaselineData]] = relationship(back_populates="patient")


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String, ForeignKey("patients.id"))
    sensor: Mapped[str] = mapped_column(String)  # e.g. MAX30102, MPU6050, MLX90614
    metric: Mapped[str] = mapped_column(String)  # heart_rate, spo2, temperature, motion
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String, default="")
    quality: Mapped[str] = mapped_column(String, default="OK")  # OK | DEGRADED | FAILED
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class Event(Base):
    __tablename__ = "events"

    event_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String, ForeignKey("patients.id"))
    source: Mapped[str] = mapped_column(String)  # e.g. vision_agent, risk_agent
    event_type: Mapped[str] = mapped_column(String)  # e.g. possible_fall, sos_pressed
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    severity: Mapped[str] = mapped_column(String, default="LOW")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String, ForeignKey("patients.id"))
    event_id: Mapped[str] = mapped_column(String, ForeignKey("events.event_id"), nullable=True)
    severity: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    message: Mapped[str] = mapped_column(Text)
    evidence: Mapped[list] = mapped_column(JSON, default=list)
    acknowledged: Mapped[bool] = mapped_column(Integer, default=0)
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class AgentEvent(Base):
    __tablename__ = "agent_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    agent_name: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="ACTIVE")  # ACTIVE|PROCESSING|DEGRADED|OFFLINE
    summary: Mapped[str] = mapped_column(Text, default="")
    output: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class BaselineData(Base):
    __tablename__ = "baseline_data"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String, ForeignKey("patients.id"))
    metric: Mapped[str] = mapped_column(String)  # heart_rate, spo2, temperature
    mean: Mapped[float] = mapped_column(Float)
    std_dev: Mapped[float] = mapped_column(Float)
    min_normal: Mapped[float] = mapped_column(Float)
    max_normal: Mapped[float] = mapped_column(Float)
    sample_count: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)

    patient: Mapped[Patient] = relationship(back_populates="baselines")
