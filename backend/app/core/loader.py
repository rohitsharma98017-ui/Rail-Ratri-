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
        # Pass 1: Filter out stops where both arrival and departure are None
        valid_raw_stops: list[dict[str, Any]] = []
        for s in stops:
            arr_str = str(s.get("arrival") or "").strip()
            dep_str = str(s.get("departure") or "").strip()
            if arr_str in ("", "None") and dep_str in ("", "None"):
                continue
            valid_raw_stops.append(dict(s))

        if len(valid_raw_stops) < 2:
            # Need at least origin and destination to form a route
            continue

        t_meta = trains.get(tnum)

        # Pass 2: Fix trains stored in reverse stop order (e.g., 55033, 55034)
        s0_arr = str(valid_raw_stops[0].get("arrival") or "").strip()
        s0_dep = str(valid_raw_stops[0].get("departure") or "").strip()
        s1_arr = str(valid_raw_stops[-1].get("arrival") or "").strip()
        s1_dep = str(valid_raw_stops[-1].get("departure") or "").strip()
        s0_code = str(valid_raw_stops[0].get("station_code") or "").strip().upper()
        s1_code = str(valid_raw_stops[-1].get("station_code") or "").strip().upper()

        is_reversed = (
            (s0_dep in ("", "None") and s0_arr not in ("", "None"))
            or (s1_arr in ("", "None") and s1_dep not in ("", "None"))
            or (
                t_meta is not None
                and t_meta.from_station_code != t_meta.to_station_code
                and s1_code == t_meta.from_station_code
                and s0_code == t_meta.to_station_code
            )
        )
        if is_reversed:
            valid_raw_stops.reverse()

        # Pass 3: Deduplicate consecutive identical stops BEFORE day progression
        deduped_raw: list[dict[str, Any]] = []
        for s in valid_raw_stops:
            st_code = str(s.get("station_code") or "").strip().upper()
            if not st_code:
                continue
            if deduped_raw and deduped_raw[-1]["_code"] == st_code:
                prev_raw = deduped_raw[-1]
                cur_dep = str(s.get("departure") or "").strip()
                if cur_dep not in ("", "None"):
                    prev_raw["departure"] = cur_dep
                cur_day = s.get("day")
                prev_day = prev_raw.get("day")
                if isinstance(cur_day, int) and isinstance(prev_day, int):
                    prev_raw["day"] = max(prev_day, cur_day)
            else:
                entry_copy = dict(s)
                entry_copy["_code"] = st_code
                deduped_raw.append(entry_copy)

        if len(deduped_raw) < 2:
            continue

        # Pass 4: Validate whether raw `day` metadata matches official train duration
        d0 = deduped_raw[0].get("day")
        d1 = deduped_raw[-1].get("day")
        t0 = parse_time_to_minutes(str(deduped_raw[0].get("departure") or "")) or parse_time_to_minutes(
            str(deduped_raw[0].get("arrival") or "")
        )
        t1 = parse_time_to_minutes(str(deduped_raw[-1].get("arrival") or "")) or parse_time_to_minutes(
            str(deduped_raw[-1].get("departure") or "")
        )
        meta_dur = ((t_meta.duration_h or 0) * 60 + (t_meta.duration_m or 0)) if t_meta else 0
        use_raw_day = False
        if isinstance(d0, int) and isinstance(d1, int) and d0 >= 1 and d1 >= d0 and t0 is not None and t1 is not None:
            raw_dur = ((d1 - 1) * 1440 + t1) - ((d0 - 1) * 1440 + t0)
            if raw_dur >= 0 and (meta_dur == 0 or abs(raw_dur - meta_dur) <= 240):
                use_raw_day = True

        # Pass 5: Build chronological TrainStop sequence without inflating minor raw glitches
        cleaned_stops: list[TrainStop] = []
        current_day = d0 if (use_raw_day and isinstance(d0, int)) else 1
        last_dep_tod_mins: int | None = None
        last_abs_dep_mins = 0

        for s in deduped_raw:
            st_code = s["_code"]
            station_obj = stations.get(st_code)
            st_name = station_obj.name if station_obj else str(s.get("station_name") or st_code)

            raw_arr = str(s.get("arrival") or "").strip()
            raw_dep = str(s.get("departure") or "").strip()
            raw_day = s.get("day")

            arr_tod = parse_time_to_minutes(raw_arr)
            dep_tod = parse_time_to_minutes(raw_dep)

            # Origin / Terminus None handling
            if arr_tod is None and dep_tod is not None:
                arr_tod = dep_tod
            if dep_tod is None and arr_tod is not None:
                dep_tod = arr_tod

            if arr_tod is None or dep_tod is None:
                continue

            if use_raw_day and isinstance(raw_day, int) and raw_day >= 1:
                arr_day = raw_day
                dep_day = raw_day
                # Within-station genuine midnight rollover (e.g. 23:55 -> 00:05)
                if dep_tod < arr_tod and (arr_tod - dep_tod) > 360:
                    dep_day = arr_day + 1
            else:
                # Track day transitions purely via genuine midnight crossings (> 6h wrap)
                if last_dep_tod_mins is not None and arr_tod < last_dep_tod_mins and (last_dep_tod_mins - arr_tod) > 360:
                    current_day += 1
                arr_day = current_day
                dep_day = current_day
                if dep_tod < arr_tod and (arr_tod - dep_tod) > 360:
                    dep_day = current_day + 1
                    current_day = dep_day

            abs_arr = (arr_day - 1) * 1440 + arr_tod
            abs_dep = (dep_day - 1) * 1440 + dep_tod

            # Clamp minor raw passing-time rollbacks (e.g. 19:34 -> 19:32 on same day)
            # without spuriously adding +1 day (+1440 mins)
            if abs_arr < last_abs_dep_mins:
                abs_arr = last_abs_dep_mins
            if abs_dep < abs_arr:
                abs_dep = abs_arr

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

        if len(cleaned_stops) >= 2:
            train_schedules[tnum] = cleaned_stops

    return train_schedules
