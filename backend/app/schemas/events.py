from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4
from ipaddress import ip_address
from pydantic import BaseModel, Field, field_validator


class EventIn(BaseModel):
    source_ip: str = Field(default="192.0.2.10", description="Synthetic/documentation IP or authorized lab address")
    destination_ip: str = Field(default="198.51.100.20")
    destination_port: int = Field(default=443, ge=1, le=65535)
    connection_count: int = Field(default=1, ge=0, le=1000000)
    failed_connections: int = Field(default=0, ge=0, le=1000000)
    bytes_transferred: int = Field(default=1024, ge=0, le=1000000000000)
    duration_seconds: float = Field(default=0.0, ge=0, le=31536000)
    protocol: Literal["TCP", "UDP", "ICMP", "OTHER"] = "TCP"
    description: str = Field(default="User-submitted event", max_length=300)

    @field_validator("source_ip", "destination_ip")
    @classmethod
    def validate_ip_address(cls, value):
        try:
            return str(ip_address(value))
        except ValueError as exc:
            raise ValueError("Must be a valid IPv4 or IPv6 address") from exc


class AlertOut(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source_ip: str
    destination_ip: str
    destination_port: int
    protocol: str
    connection_count: int = 0
    failed_connections: int = 0
    bytes_transferred: int = 0
    duration_seconds: float = 0.0
    risk_score: int
    severity: Literal["low", "medium", "high", "critical"]
    verdict: Literal["normal", "suspicious"]
    reasons: list[str]
    detector: str = "demo-rules-v0"
    description: str
    status: Literal["new", "investigating", "resolved", "false_positive"] = "new"
