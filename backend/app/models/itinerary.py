"""Pydantic models for Itineraries, Legs, and Route Search Responses."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class IntermediateStop(BaseModel):
    """An intermediate halt along a single train leg."""

    station_code: str
    station_name: str
    arrival_time: str
    departure_time: str
    day: int


class Leg(BaseModel):
    """A single train segment in a journey."""

    train_number: str = Field(..., description="Train number")
    train_name: str = Field(..., description="Train name")
    from_station_code: str = Field(..., description="Boarding station code")
    from_station_name: str = Field(..., description="Boarding station name")
    to_station_code: str = Field(..., description="Alighting station code")
    to_station_name: str = Field(..., description="Alighting station name")
    departure_time: str = Field(..., description="Departure time HH:MM")
    departure_date: str = Field(..., description="Departure date YYYY-MM-DD")
    departure_day_offset: int = Field(default=1, description="Day offset relative to journey start")
    arrival_time: str = Field(..., description="Arrival time HH:MM")
    arrival_date: str = Field(..., description="Arrival date YYYY-MM-DD")
    arrival_day_offset: int = Field(default=1, description="Day offset relative to journey start")
    duration_minutes: int = Field(..., description="Travel time for this leg in minutes")
    duration_formatted: str = Field(..., description="Formatted leg duration, e.g. '18h 35m'")
    intermediate_stops_count: int = Field(default=0, description="Number of intermediate stops")
    intermediate_stops: list[IntermediateStop] = Field(default_factory=list)


class TransferInfo(BaseModel):
    """Details about a transfer connection between two consecutive legs."""

    station_code: str
    station_name: str
    waiting_minutes: int
    waiting_formatted: str


class Itinerary(BaseModel):
    """A complete journey itinerary from origin to destination."""

    id: str = Field(..., description="Unique itinerary identifier")
    from_station_code: str
    from_station_name: str
    to_station_code: str
    to_station_name: str
    departure_time: str
    departure_date: str
    arrival_time: str
    arrival_date: str
    total_duration_minutes: int
    total_duration_formatted: str
    transfers_count: int = Field(..., description="Number of transfers (0 = direct train)")
    is_direct: bool = Field(default=False)
    legs: list[Leg] = Field(default_factory=list)
    transfers: list[TransferInfo] = Field(default_factory=list)
    is_fastest: bool = Field(default=False)
    is_fewest_transfers: bool = Field(default=False)


class RouteResponse(BaseModel):
    """Response returned by GET /api/route."""

    from_station_code: str
    from_station_name: str
    to_station_code: str
    to_station_name: str
    requested_date: str
    requested_time: str
    algorithm_used: str
    total_itineraries_found: int
    itineraries: list[Itinerary]
    direct_itineraries_count: int
    connecting_itineraries_count: int
    assumptions_and_notices: list[str] = Field(
        default_factory=lambda: [
            "Dataset snapshot date: August 8, 2016 (DataMeet Indian Railways dataset).",
            "Operating calendar info is absent; daily operation is assumed for all trains.",
            "Transfers are restricted to the same station code with a minimum transfer buffer of 15 minutes.",
            "This application uses offline schedule data and does NOT provide live tracking or seat availability."
        ]
    )
    diagnostics: str | None = None


class HealthResponse(BaseModel):
    """Response returned by GET /api/health."""

    status: str = "healthy"
    version: str = "1.0.0"
    stations_count: int
    trains_count: int
    schedules_count: int
    multi_day_trains_count: int
    snapshot_date: str = "2016-08-08"
    daily_running_assumption: bool = True
