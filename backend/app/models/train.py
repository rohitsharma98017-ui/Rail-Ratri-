"""Pydantic models for Indian Railways Trains."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Train(BaseModel):
    """Represents a scheduled passenger train service."""

    number: str = Field(..., description="Train number formatted as string (preserves leading zero, e.g. '01101')")
    name: str = Field(..., description="Official train name")
    type: str | None = Field(default="Exp", description="Train category (Exp, SF, Pass, Raj, etc.)")
    zone: str | None = Field(default=None, description="Operating zone (CR, WR, SR, etc.)")
    from_station_code: str = Field(..., description="Origin terminus station code")
    from_station_name: str | None = None
    to_station_code: str = Field(..., description="Destination terminus station code")
    to_station_name: str | None = None
    departure: str | None = Field(default=None, description="Origin departure time HH:MM:SS")
    arrival: str | None = Field(default=None, description="Destination arrival time HH:MM:SS")
    duration_h: int | None = 0
    duration_m: int | None = 0
    distance: int | None = 0

    model_config = {"frozen": True}
