"""Robust JSON data loader and normalizer for Indian Railways dataset.

Loads stations.json, trains.json, and schedules.json.
Performs data cleaning, midnight rollover fixes, day-offset sanity checks,
and builds normalized domain objects.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from backend.app.core.time_utils import (
    minutes_to_time_str,
    parse_time_to_minutes,
    to_abs_minutes,
)
from backend.app.models.schedule import TrainStop
from backend.app.models.station import Station
from backend.app.models.train import Train


def load_raw_dataset(data_dir: Path) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """Load the raw JSON files from data directory."""
    stations_path = data_dir / "stations.json"
    trains_path = data_dir / "trains.json"
    schedules_path = data_dir / "schedules.json"

    if not stations_path.is_file():
        raise FileNotFoundError(f"Missing {stations_path}. Please run scripts/download_data.py first.")
    if not trains_path.is_file():
        raise FileNotFoundError(f"Missing {trains_path}. Please run scripts/download_data.py first.")
    if not schedules_path.is_file():
        raise FileNotFoundError(f"Missing {schedules_path}. Please run scripts/download_data.py first.")

    with open(stations_path, "r", encoding="utf-8") as f:
        stations_data = json.load(f)

    with open(trains_path, "r", encoding="utf-8") as f:
        trains_data = json.load(f)

    with open(schedules_path, "r", encoding="utf-8") as f:
        schedules_data = json.load(f)

    return stations_data, trains_data, schedules_data


def clean_stations(stations_data: dict[str, Any]) -> dict[str, Station]:
    """Parse and clean station GeoJSON features into Station models."""
    stations: dict[str, Station] = {}
    features = stations_data.get("features", [])

    for feat in features:
        props = feat.get("properties") or {}
        raw_code = props.get("code")
        if not raw_code:
            continue
        code = str(raw_code).strip().upper()

        raw_name = props.get("name")
        name = str(raw_name).strip() if raw_name and str(raw_name).strip() else code

        state = props.get("state")
        if state and str(state).strip():
            state = str(state).strip()
        else:
            state = None

        zone = props.get("zone")
        if zone and str(zone).strip() and str(zone).strip() != "?":
            zone = str(zone).strip().upper()
        else:
            zone = None

        address = props.get("address")
        if address and str(address).strip():
            address = str(address).strip()
        else:
            address = None

        lat: float | None = None
        lon: float | None = None
        geom = feat.get("geometry")
        if geom and isinstance(geom, dict):
            coords = geom.get("coordinates")
            if coords and isinstance(coords, (list, tuple)) and len(coords) >= 2:
                try:
                    p_lon = float(coords[0])
                    p_lat = float(coords[1])
                    if -180.0 <= p_lon <= 180.0 and -90.0 <= p_lat <= 90.0 and (p_lon != 0.0 or p_lat != 0.0):
                        lon = p_lon
                        lat = p_lat
                except (ValueError, TypeError):
                    pass

        stations[code] = Station(
            code=code,
            name=name,
            state=state,
            zone=zone,
            address=address,
            latitude=lat,
            longitude=lon,
        )

    return stations


def clean_trains(trains_data: dict[str, Any]) -> dict[str, Train]:
    """Parse and clean train GeoJSON features into Train models."""
    trains: dict[str, Train] = {}
    features = trains_data.get("features", [])

    for feat in features:
        props = feat.get("properties") or {}
        raw_num = props.get("number")
        if not raw_num:
            continue
        number = str(raw_num).strip()

        raw_name = props.get("name")
        name = str(raw_name).strip() if raw_name and str(raw_name).strip() else f"Train {number}"

        from_code = str(props.get("from_station_code") or "").strip().upper()
        to_code = str(props.get("to_station_code") or "").strip().upper()

        trains[number] = Train(
            number=number,
            name=name,
            type=props.get("type") or "Exp",
            zone=props.get("zone"),
            from_station_code=from_code,
            from_station_name=props.get("from_station_name"),
            to_station_code=to_code,
            to_station_name=props.get("to_station_name"),
            departure=props.get("departure"),
            arrival=props.get("arrival"),
            duration_h=props.get("duration_h") or 0,
            duration_m=props.get("duration_m") or 0,
            distance=props.get("distance") or 0,
        )

    return trains


def clean_schedules(
    schedules_data: list[dict[str, Any]],
    stations: dict[str, Station],
    trains: dict[str, Train],
) -> dict[str, list[TrainStop]]:
    """Parse, clean, and chronologically validate schedule stop sequences for all trains.

    Handles:
    - Origin stops (arrival="None")
    - Terminus stops (departure="None")
    - Excluding non-timed waypoint stops
    - Midnight rollover at same station (departure < arrival)
    - Midnight rollover en-route (stop arrival < previous stop departure)
    - Detecting and fixing corrupted suburban day offsets
    """
    raw_by_train: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in schedules_data:
        tnum = str(entry.get("train_number") or "").strip()
        if tnum:
            raw_by_train[tnum].append(entry)

    train_schedules: dict[str, list[TrainStop]] = {}

    for tnum, stops in raw_by_train.items():
        # Preserve original sequence
        cleaned_stops: list[TrainStop] = []
        current_day = 1
        last_dep_tod_mins: int | None = None  # time of day minutes 0..1439
        last_abs_dep_mins = 0

        # Pass 1: Filter out stops where both arrival and departure are None
        valid_raw_stops = []
        for s in stops:
            arr_str = str(s.get("arrival") or "").strip()
            dep_str = str(s.get("departure") or "").strip()
            if arr_str == "None" and dep_str == "None":
                continue
            if not arr_str and not dep_str:
                continue
            valid_raw_stops.append(s)

        if len(valid_raw_stops) < 2:
            # Need at least origin and destination to form a route
            continue

        # Check if the train's day field is corrupted (like train 41112 where day jumps 1..12 in 40 minutes)
        # We test whether raw days are plausible by checking if day increments without midnight rollover
        raw_days = [s.get("day") for s in valid_raw_stops if isinstance(s.get("day"), int)]
        has_suspicious_days = False
        if raw_days and max(raw_days) > 4:
            # Check duration reported in trains.json
            t_meta = trains.get(tnum)
            if t_meta and (t_meta.duration_h or 0) < 24:
                # Train duration < 24 hours but day > 4: definitely corrupted day numbers
                has_suspicious_days = True

        for seq, s in enumerate(valid_raw_stops):
            st_code = str(s.get("station_code") or "").strip().upper()
            if not st_code:
                continue

            station_obj = stations.get(st_code)
            st_name = station_obj.name if station_obj else str(s.get("station_name") or st_code)

            raw_arr = str(s.get("arrival") or "").strip()
            raw_dep = str(s.get("departure") or "").strip()
            raw_day = s.get("day")

            arr_tod = parse_time_to_minutes(raw_arr)
            dep_tod = parse_time_to_minutes(raw_dep)

            # Handle origin stop
            if arr_tod is None and dep_tod is not None:
                arr_tod = dep_tod
                raw_arr = raw_dep

            # Handle terminus stop
            if dep_tod is None and arr_tod is not None:
                dep_tod = arr_tod
                raw_dep = raw_arr

            if arr_tod is None or dep_tod is None:
                continue

            # Day tracking:
            if has_suspicious_days:
                # Recalculate day strictly using midnight crossings
                if last_dep_tod_mins is not None and arr_tod < last_dep_tod_mins:
                    current_day += 1
            else:
                if isinstance(raw_day, int) and raw_day >= 1:
                    current_day = raw_day
                elif last_dep_tod_mins is not None and arr_tod < last_dep_tod_mins:
                    current_day += 1

            # Check within-station midnight rollover
            arr_day = current_day
            dep_day = current_day
            if dep_tod < arr_tod:
                dep_day = current_day + 1
                current_day = dep_day

            abs_arr = (arr_day - 1) * 1440 + arr_tod
            abs_dep = (dep_day - 1) * 1440 + dep_tod

            # Enforce non-decreasing progression along the route
            if abs_arr < last_abs_dep_mins:
                # Train crossed midnight en route
                diff_days = ((last_abs_dep_mins - abs_arr) // 1440) + 1
                arr_day += diff_days
                dep_day += diff_days
                current_day = dep_day
                abs_arr = (arr_day - 1) * 1440 + arr_tod
                abs_dep = (dep_day - 1) * 1440 + dep_tod

            last_dep_tod_mins = dep_tod
            last_abs_dep_mins = abs_dep

            cleaned_stops.append(
                TrainStop(
                    station_code=st_code,
                    station_name=st_name,
                    arrival_time=minutes_to_time_str(arr_tod),
                    departure_time=minutes_to_time_str(dep_tod),
                    arrival_mins=abs_arr,
                    departure_mins=abs_dep,
                    day=arr_day,
                    stop_sequence=len(cleaned_stops),
                )
            )

        # Deduplicate consecutive identical stops if any
        deduped_stops: list[TrainStop] = []
        for stop in cleaned_stops:
            if deduped_stops and deduped_stops[-1].station_code == stop.station_code:
                # Merge: keep arrival of first, departure of second
                prev = deduped_stops[-1]
                deduped_stops[-1] = TrainStop(
                    station_code=prev.station_code,
                    station_name=prev.station_name,
                    arrival_time=prev.arrival_time,
                    departure_time=stop.departure_time,
                    arrival_mins=prev.arrival_mins,
                    departure_mins=max(prev.departure_mins, stop.departure_mins),
                    day=prev.day,
                    stop_sequence=prev.stop_sequence,
                )
            else:
                deduped_stops.append(stop)

        if len(deduped_stops) >= 2:
            train_schedules[tnum] = deduped_stops

    return train_schedules
