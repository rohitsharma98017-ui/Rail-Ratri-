"""Pydantic models for Train Stop Schedules."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TrainStop(BaseModel):
    """Represents an individual scheduled halt of a train at a station."""

    station_code: str = Field(..., description="Station code")
    station_name: str = Field(..., description="Station name")
    arrival_time: str = Field(..., description="Formatted arrival time HH:MM")
    departure_time: str = Field(..., description="Formatted departure time HH:MM")
    arrival_mins: int = Field(..., description="Absolute minutes from journey start")
    departure_mins: int = Field(..., description="Absolute minutes from journey start")
    day: int = Field(default=1, description="Day of journey (1-indexed)")
    stop_sequence: int = Field(default=0, description="0-indexed stop order along route")

    model_config = {"frozen": True}
