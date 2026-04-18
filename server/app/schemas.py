from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DeviceView(BaseModel):
    device_id: str
    name: str
    status: str
    firmware_version: str = ""
    ip_address: str = ""
    last_seen: str | None = None
    last_rssi: int | None = None


class LearnStartRequest(BaseModel):
    device_id: str
    timeout_ms: int = Field(default=12000, ge=1000, le=60000)


class LearnSessionView(BaseModel):
    session_id: str
    device_id: str
    status: str
    protocol: str = "raw"
    carrier_khz: int = 38
    nec_address: int | None = None
    nec_command: int | None = None
    sample_count: int = 0
    summary: str = ""
    failure_reason: str = ""
    pulses: list[int] | None = None
    created_at: str
    updated_at: str


class SaveCommandRequest(BaseModel):
    session_id: str
    device_type: Literal["tv", "clothes_rod"]
    name: str = Field(min_length=1, max_length=64)
    slot_key: str = Field(default="", max_length=64)
    repeat_count: int = Field(default=1, ge=1, le=10)


class CommandView(BaseModel):
    id: int
    device_type: str
    name: str
    slot_key: str = ""
    protocol: str = "raw"
    nec_address: int | None = None
    nec_command: int | None = None
    repeat_count: int
    capture_id: int
    sample_count: int
    summary: str
    created_at: str


class ExecuteCommandRequest(BaseModel):
    device_id: str
    source: str = Field(default="web", max_length=32)


class ExecutionLogView(BaseModel):
    id: int
    device_id: str
    command_id: int | None = None
    action: str
    status: str
    source: str
    details: str
    created_at: str


class EventEnvelope(BaseModel):
    event: Literal["learned", "send_done", "error", "heartbeat"]
    session_id: str | None = None
    command_id: int | None = None
    status: str | None = None
    reason: str | None = None
    protocol: str = "raw"
    carrier_khz: int = 38
    nec_address: int | None = None
    nec_command: int | None = None
    pulses: list[int] | None = None
    rssi: int | None = None
    firmware_version: str | None = None
    ip_address: str | None = None
    timestamp: datetime | None = None
