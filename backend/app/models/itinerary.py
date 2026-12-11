"""Pydantic models for Itineraries, Legs, Fares, Availability, and Route Search Responses."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class FareBreakup(BaseModel):
    """Itemized breakdown of passenger fare components."""

    base_fare: int
    reservation_charge: int
    superfast_surcharge: int
    tatkal_charge: int
    gst_amount: int


class ClassFareInfo(BaseModel):
    """Detailed fare information for a specific travel class."""

    travel_class: str = Field(..., description="Class code (e.g., '3A', 'SL', '2A')")
    class_name: str = Field(..., description="Full class title")
    distance_km: int
    adult_fare: int
    child_fare: int
    total_fare: int = Field(..., description="Total fare for all requested passengers")
    adults_count: int = 1
    children_count: int = 0
    breakup: FareBreakup
    fare_type: str = Field(..., description="'Official Fare' or 'Estimated Fare (Official IR Telescopic Distance Scale)'")
    is_verified: bool = False
    currency: str = "INR"


class AvailabilityInfo(BaseModel):
    """Seat availability status and official IRCTC booking link."""

    status: str = Field(default="Live Data Unavailable", description="Availability state")
    message: str = Field(
        default="Live seat availability is not available from the connected data source.",
        description="User disclosure statement",
    )
    booking_url: str = Field(
        default="https://www.irctc.co.in/nget/train-search",
        description="Official IRCTC booking portal",
    )
    last_updated: str | None = None


class IntermediateStop(BaseModel):
    """An intermediate halt along a single train leg."""

    station_code: str
    station_name: str
    arrival_time: str
    departure_time: str
    halt_duration_minutes: int = 0
    halt_duration_formatted: str = ""
    day: int


class Leg(BaseModel):
    """A single train segment in a journey."""

    train_number: str = Field(..., description="Train number")
    train_name: str = Field(..., description="Train name")
    train_type: str | None = "Exp"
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
    distance_km: int | None = None
    distance_formatted: str = "Distance unavailable"
    available_classes: list[str] = Field(default_factory=list)
    fares: list[ClassFareInfo] = Field(default_factory=list)
    availability: AvailabilityInfo = Field(default_factory=AvailabilityInfo)
    intermediate_stops_count: int = Field(default=0, description="Number of intermediate stops")
    intermediate_stops: list[IntermediateStop] = Field(default_factory=list)
    route_path: list[tuple[float, float]] = Field(
        default_factory=list,
        description="Ordered [lat, lon] track coordinates along scheduled stops for accurate map rendering",
    )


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
    total_distance_km: int | None = None
    total_distance_formatted: str = "Distance unavailable"
    transfers_count: int = Field(..., description="Number of transfers (0 = direct train)")
    is_direct: bool = Field(default=False)
    available_classes: list[str] = Field(default_factory=list)
    fares: list[ClassFareInfo] = Field(default_factory=list)
    primary_fare: int = 0
    availability: AvailabilityInfo = Field(default_factory=AvailabilityInfo)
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
    requested_class: str = "ALL"
    requested_quota: str = "GN"
    adults_count: int = 1
    children_count: int = 0
    algorithm_used: str
    total_itineraries_found: int
    page: int = 1
    page_size: int = 20
    total_pages: int = 1
    itineraries: list[Itinerary]
    direct_itineraries_count: int
    connecting_itineraries_count: int
    all_classes_available: list[str] = Field(default_factory=list)
    assumptions_and_notices: list[str] = Field(
        default_factory=lambda: [
            "Dataset snapshot date: August 8, 2016 (DataMeet Indian Railways dataset).",
            "Fares are calculated using the official Ministry of Railways telescopic passenger fare slabs and applicable surcharges.",
            "Operating calendar info is absent; daily operation is assumed for all trains.",
            "Live seat availability and booking are not supported by the offline dataset. Use official IRCTC for confirmed bookings.",
            "Transfers are restricted to the same station code with a minimum transfer buffer of 15 minutes."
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
    has_live_fare_api: bool = False
