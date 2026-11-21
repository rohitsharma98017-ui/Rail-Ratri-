"""FastAPI API routes for RailRoute with Fares, Availability, Sorting & Filtering."""

from __future__ import annotations

import datetime
from fastapi import APIRouter, HTTPException, Query
from backend.app.config import settings
from backend.app.core.time_utils import parse_time_to_minutes
from backend.app.core.timetable import timetable_store
from backend.app.models.itinerary import HealthResponse, RouteResponse
from backend.app.models.station import StationSearchResult
from backend.app.routing.dijkstra import DijkstraRouter
from backend.app.routing.raptor import RaptorRouter

router = APIRouter(prefix="/api")


@router.get("/stations", response_model=list[StationSearchResult])
def search_stations(
    q: str = Query(default="", description="Search query: station name, code, or abbreviation"),
    limit: int = Query(default=15, ge=1, le=50),
) -> list[StationSearchResult]:
    """Search for railway stations by code, full name, or partial name."""
    return timetable_store.search_stations(q, limit=limit)


@router.get("/route", response_model=RouteResponse)
def get_route(
    from_station: str = Query(..., description="Origin station code (e.g. 'NDLS', 'DNR')"),
    to_station: str = Query(..., description="Destination station code (e.g. 'MFP', 'BZA')"),
    date: str | None = Query(default=None, description="Journey date YYYY-MM-DD"),
    time: str = Query(default="00:00", description="Earliest departure time HH:MM"),
    travel_class: str = Query(default="ALL", description="Travel class (ALL, 1A, 2A, 3A, 3E, SL, CC, 2S)"),
    quota: str = Query(default="GN", description="Quota (GN, Tatkal, Ladies, Senior Citizen)"),
    adults: int = Query(default=1, ge=1, le=6, description="Adult passengers count"),
    children: int = Query(default=0, ge=0, le=4, description="Child passengers count (5-11 yrs)"),
    min_transfer: int = Query(default=15, ge=5, le=120, description="Minimum transfer buffer minutes"),
    max_transfers: int = Query(default=2, ge=0, le=4, description="Maximum allowed transfers (0 = direct only)"),
    sort_by: str = Query(default="departure", pattern="^(departure|arrival|duration|fare|transfers|distance)$"),
    dep_window: str = Query(default="all", pattern="^(all|early_morning|morning|afternoon|evening|night)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    algorithm: str = Query(default="raptor", pattern="^(raptor|dijkstra)$", description="Routing algorithm"),
) -> RouteResponse:
    """Find direct and connecting journey itineraries between two stations with authentic fare calculation."""
    from_code = from_station.strip().upper()
    to_code = to_station.strip().upper()

    st_from = timetable_store.get_station(from_code)
    st_to = timetable_store.get_station(to_code)

    if not st_from:
        raise HTTPException(
            status_code=404,
            detail=f"Origin station code '{from_code}' not found in railway stations database.",
        )
    if not st_to:
        raise HTTPException(
            status_code=404,
            detail=f"Destination station code '{to_code}' not found in railway stations database.",
        )
    if from_code == to_code:
        raise HTTPException(
            status_code=400,
            detail="Origin and destination stations cannot be the same.",
        )

    # Validate date
    if date:
        try:
            q_date = datetime.date.fromisoformat(date)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid date format '{date}'. Expected YYYY-MM-DD.",
            )
    else:
        q_date = datetime.date.today()

    # Validate time
    t_mins = parse_time_to_minutes(time)
    if t_mins is None:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid time format '{time}'. Expected HH:MM.",
        )

    # Search itineraries
    r_router = RaptorRouter(timetable_store)
    itineraries = r_router.search(
        origin=from_code,
        destination=to_code,
        query_date=q_date,
        query_time_mins=t_mins,
        min_transfer_buffer=min_transfer,
        max_transfers=max_transfers,
        travel_class=travel_class,
        quota=quota,
        adults=adults,
        children=children,
    )

    # Collect all available classes across results
    all_classes_set = set()
    for it in itineraries:
        all_classes_set.update(it.available_classes)
    sorted_all_classes = sorted(list(all_classes_set))

    # Apply Departure Window Filter if selected
    if dep_window != "all":
        def match_window(dep_time: str) -> bool:
            h = int(dep_time.split(":")[0])
            if dep_window == "early_morning":
                return 0 <= h < 6
            elif dep_window == "morning":
                return 6 <= h < 12
            elif dep_window == "afternoon":
                return 12 <= h < 18
            elif dep_window in ("evening", "night"):
                return 18 <= h <= 23
            return True

        itineraries = [it for it in itineraries if match_window(it.departure_time)]

    # Sorting
    if sort_by == "departure":
        itineraries.sort(key=lambda x: (0 if x.is_direct else 1, x.departure_date, x.departure_time))
    elif sort_by == "arrival":
        itineraries.sort(key=lambda x: (0 if x.is_direct else 1, x.arrival_date, x.arrival_time))
    elif sort_by == "duration":
        itineraries.sort(key=lambda x: x.total_duration_minutes)
    elif sort_by == "fare":
        itineraries.sort(key=lambda x: x.primary_fare if x.primary_fare > 0 else float("inf"))
    elif sort_by == "transfers":
        itineraries.sort(key=lambda x: (x.transfers_count, x.total_duration_minutes))
    elif sort_by == "distance":
        itineraries.sort(key=lambda x: x.total_distance_km or float("inf"))

    total_found = len(itineraries)
    direct_count = sum(1 for it in itineraries if it.is_direct)
    connecting_count = total_found - direct_count

    # Pagination
    total_pages = max(1, (total_found + page_size - 1) // page_size)
    start_idx = (page - 1) * page_size
    paged_itineraries = itineraries[start_idx : start_idx + page_size]

    diag = None
    if total_found == 0:
        outbound_from = len(timetable_store.station_to_train_stops.get(from_code, []))
        inbound_to = len(timetable_store.station_to_train_stops.get(to_code, []))
        if outbound_from == 0:
            diag = f"Station {st_from.name} ({from_code}) has no scheduled train departures in this dataset snapshot."
        elif inbound_to == 0:
            diag = f"Station {st_to.name} ({to_code}) has no scheduled train arrivals in this dataset snapshot."
        else:
            diag = (
                f"No valid itinerary found connecting {st_from.name} ({from_code}) and {st_to.name} ({to_code}) "
                f"within {max_transfers} transfer(s) and a minimum transfer buffer of {min_transfer} minutes."
            )

    return RouteResponse(
        from_station_code=from_code,
        from_station_name=st_from.name,
        to_station_code=to_code,
        to_station_name=st_to.name,
        requested_date=q_date.strftime("%Y-%m-%d"),
        requested_time=time,
        requested_class=travel_class,
        requested_quota=quota,
        adults_count=adults,
        children_count=children,
        algorithm_used=algorithm.upper(),
        total_itineraries_found=total_found,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        itineraries=paged_itineraries,
        direct_itineraries_count=direct_count,
        connecting_itineraries_count=connecting_count,
        all_classes_available=sorted_all_classes,
        diagnostics=diag,
    )


@router.get("/trains/{number}", response_model=dict)
def get_train_details(number: str) -> dict:
    """Get metadata and complete scheduled stop sequence for a train."""
    num_clean = number.strip()
    train = timetable_store.get_train(num_clean)
    if not train:
        raise HTTPException(status_code=404, detail=f"Train number '{number}' not found.")

    stops = timetable_store.get_schedule(num_clean) or []
    return {
        "train": train.model_dump(),
        "total_stops": len(stops),
        "stops": [s.model_dump() for s in stops],
    }


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Service health check and dataset inventory summary."""
    multi_day = 0
    for stops in timetable_store.schedules.values():
        days = [s.day for s in stops]
        if days and max(days) > 1:
            multi_day += 1

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        stations_count=len(timetable_store.stations),
        trains_count=len(timetable_store.trains),
        schedules_count=sum(len(stops) for stops in timetable_store.schedules.values()),
        multi_day_trains_count=multi_day,
        snapshot_date="2016-08-08",
        daily_running_assumption=True,
        has_live_fare_api=settings.has_live_api,
    )
