"""Pydantic models for Railway Stations."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Station(BaseModel):
    """Represents an Indian Railways railway station."""

    code: str = Field(..., description="Unique station alphanumeric code (e.g., 'BZA', 'DNR')")
    name: str = Field(..., description="Station official name")
    state: str | None = Field(default=None, description="State in India")
    zone: str | None = Field(default=None, description="Railway Zone (e.g., 'SCR', 'ECR')")
    address: str | None = Field(default=None, description="Locality or address")
    latitude: float | None = Field(default=None, description="WGS84 Latitude")
    longitude: float | None = Field(default=None, description="WGS84 Longitude")

    model_config = {"frozen": True}


class StationSearchResult(BaseModel):
    """Model returned by station autocomplete endpoint."""

    code: str
    name: str
    state: str | None = None
    zone: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    label: str = Field(..., description="Display label, e.g. 'DANAPUR (DNR)'")
