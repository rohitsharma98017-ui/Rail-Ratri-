#!/usr/bin/env python3
"""
scripts/audit_data.py

Performs a comprehensive, programmatic data quality audit on the raw
Indian Railways dataset (stations.json, trains.json, schedules.json).

Usage:
    python scripts/audit_data.py [--data-dir PATH] [--output JSON_PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

TIME_REGEX = re.compile(r"^([0-1][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$")


def audit_stations(stations_data: dict[str, Any]) -> dict[str, Any]:
    features = stations_data.get("features", [])
    total_records = len(features)

    code_counts: Counter[str] = Counter()
    missing_codes: list[dict[str, Any]] = []
    missing_names: list[dict[str, Any]] = []
    missing_coords: list[dict[str, Any]] = []
    invalid_coords: list[dict[str, Any]] = []
    code_to_features: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)

    # India bounding box roughly: lat 6.0 to 38.0, lon 68.0 to 98.0
    for idx, feat in enumerate(features):
        props = feat.get("properties") or {}
        code = props.get("code")
        name = props.get("name")
        geom = feat.get("geometry")

        if not code or str(code).strip() == "" or str(code).strip() == "None":
            missing_codes.append({"index": idx, "properties": props})
        else:
            clean_code = str(code).strip()
            code_counts[clean_code] += 1
            code_to_features[clean_code].append(props)

        if not name or str(name).strip() == "" or str(name).strip() == "None":
            missing_names.append({"index": idx, "code": code, "properties": props})

        coords = geom.get("coordinates") if geom else None
        if not coords or not isinstance(coords, (list, tuple)) or len(coords) < 2:
            missing_coords.append({"index": idx, "code": code, "name": name, "geometry": geom})
        else:
            lon, lat = coords[0], coords[1]
            if lon is None or lat is None or not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
                invalid_coords.append({"index": idx, "code": code, "name": name, "coords": coords, "reason": "Non-numeric coordinate"})
            elif lon == 0.0 and lat == 0.0:
                invalid_coords.append({"index": idx, "code": code, "name": name, "coords": coords, "reason": "Zero coordinates (0, 0)"})
            elif not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
                invalid_coords.append({"index": idx, "code": code, "name": name, "coords": coords, "reason": "Out of globe bounds"})
            elif not (65.0 <= lon <= 100.0 and 5.0 <= lat <= 40.0):
                invalid_coords.append({"index": idx, "code": code, "name": name, "coords": coords, "reason": "Outside Indian geographic bounding box"})

    duplicate_codes = {k: v for k, v in code_counts.items() if v > 1}

    return {
        "total_records": total_records,
        "unique_codes": len(code_counts),
        "duplicate_code_count": len(duplicate_codes),
        "duplicate_total_excess_records": sum(v - 1 for v in duplicate_codes.values()),
        "duplicate_code_examples": [
            {"code": k, "count": v, "records": code_to_features[k]}
            for k, v in list(duplicate_codes.items())[:10]
        ],
        "missing_codes_count": len(missing_codes),
        "missing_codes_examples": missing_codes[:5],
        "missing_names_count": len(missing_names),
        "missing_names_examples": missing_names[:5],
        "missing_coords_count": len(missing_coords),
        "missing_coords_examples": missing_coords[:5],
        "invalid_coords_count": len(invalid_coords),
        "invalid_coords_examples": invalid_coords[:10],
        "all_station_codes": set(code_counts.keys()),
    }


def audit_trains(trains_data: dict[str, Any]) -> dict[str, Any]:
    features = trains_data.get("features", [])
    total_records = len(features)

    number_counts: Counter[str] = Counter()
    missing_numbers: list[dict[str, Any]] = []
    missing_names: list[dict[str, Any]] = []
    missing_from_code: list[dict[str, Any]] = []
    missing_to_code: list[dict[str, Any]] = []
    number_to_props: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    classes_counts: Counter[str] = Counter()
    type_counts: Counter[str] = Counter()
    zone_counts: Counter[str] = Counter()

    for idx, feat in enumerate(features):
        props = feat.get("properties") or {}
        num = props.get("number")
        name = props.get("name")
        from_code = props.get("from_station_code")
        to_code = props.get("to_station_code")
        ttype = props.get("type")
        zone = props.get("zone")

        if ttype:
            type_counts[str(ttype)] += 1
        if zone:
            zone_counts[str(zone)] += 1

        if not num or str(num).strip() == "" or str(num).strip() == "None":
            missing_numbers.append({"index": idx, "properties": props})
        else:
            clean_num = str(num).strip()
            number_counts[clean_num] += 1
            number_to_props[clean_num].append(props)

        if not name or str(name).strip() == "" or str(name).strip() == "None":
            missing_names.append({"index": idx, "number": num, "properties": props})

        if not from_code or str(from_code).strip() == "" or str(from_code).strip() == "None":
            missing_from_code.append({"index": idx, "number": num, "properties": props})

        if not to_code or str(to_code).strip() == "" or str(to_code).strip() == "None":
            missing_to_code.append({"index": idx, "number": num, "properties": props})

    duplicate_numbers = {k: v for k, v in number_counts.items() if v > 1}

    return {
        "total_records": total_records,
        "unique_numbers": len(number_counts),
        "duplicate_number_count": len(duplicate_numbers),
        "duplicate_total_excess_records": sum(v - 1 for v in duplicate_numbers.values()),
        "duplicate_number_examples": [
            {"number": k, "count": v, "records": number_to_props[k]}
            for k, v in list(duplicate_numbers.items())[:10]
        ],
        "missing_numbers_count": len(missing_numbers),
        "missing_numbers_examples": missing_numbers[:5],
        "missing_names_count": len(missing_names),
        "missing_names_examples": missing_names[:5],
        "missing_from_code_count": len(missing_from_code),
        "missing_to_code_count": len(missing_to_code),
        "train_types_breakdown": dict(type_counts.most_common(15)),
        "train_zones_breakdown": dict(zone_counts.most_common(15)),
        "all_train_numbers": set(number_counts.keys()),
    }


def audit_schedules(
    schedules_data: list[dict[str, Any]],
    station_codes: set[str],
    train_numbers: set[str],
) -> dict[str, Any]:
    total_entries = len(schedules_data)

    arrival_none_count = 0
    departure_none_count = 0
    both_none_count = 0
    arrival_missing_or_null = 0
    departure_missing_or_null = 0

    invalid_arrival_format: list[dict[str, Any]] = []
    invalid_departure_format: list[dict[str, Any]] = []

    day_distribution: Counter[int | str] = Counter()
    unusual_day_offsets: list[dict[str, Any]] = []

    train_schedule_counts: Counter[str] = Counter()
    station_reference_counts: Counter[str] = Counter()

    unknown_stations_in_schedules: set[str] = set()
    unknown_station_examples: list[dict[str, Any]] = []

    # Detect duplicate schedule entries: (train_number, station_code, day, arrival, departure)
    seen_stop_keys: set[tuple[str, str, Any, str, str]] = set()
    duplicate_stop_entries: list[dict[str, Any]] = []

    # Group schedules by train to analyze multi-day, overnight, stops per train
    train_to_stops: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)

    # Check running-day information
    keys_observed: set[str] = set()

    for idx, entry in enumerate(schedules_data):
        keys_observed.update(entry.keys())
        train_num = str(entry.get("train_number") or "").strip()
        station_code = str(entry.get("station_code") or "").strip()
        arrival = entry.get("arrival")
        departure = entry.get("departure")
        day = entry.get("day")

        train_schedule_counts[train_num] += 1
        station_reference_counts[station_code] += 1

        if station_code and station_code not in station_codes:
            if station_code not in unknown_stations_in_schedules:
                unknown_stations_in_schedules.add(station_code)
                if len(unknown_station_examples) < 15:
                    unknown_station_examples.append(entry)

        # Arrival analysis
        arr_str = str(arrival).strip() if arrival is not None else None
        if arrival is None or arr_str == "":
            arrival_missing_or_null += 1
        elif arr_str == "None":
            arrival_none_count += 1
        elif not TIME_REGEX.match(arr_str):
            if len(invalid_arrival_format) < 10:
                invalid_arrival_format.append({"index": idx, "entry": entry})

        # Departure analysis
        dep_str = str(departure).strip() if departure is not None else None
        if departure is None or dep_str == "":
            departure_missing_or_null += 1
        elif dep_str == "None":
            departure_none_count += 1
        elif not TIME_REGEX.match(dep_str):
            if len(invalid_departure_format) < 10:
                invalid_departure_format.append({"index": idx, "entry": entry})

        if arr_str == "None" and dep_str == "None":
            both_none_count += 1

        # Day analysis
        if isinstance(day, int):
            day_distribution[day] += 1
            if day < 1 or day > 10:
                if len(unusual_day_offsets) < 10:
                    unusual_day_offsets.append(entry)
        else:
            day_distribution[str(day)] += 1
            if len(unusual_day_offsets) < 10:
                unusual_day_offsets.append(entry)

        # Duplicate detection
        stop_key = (train_num, station_code, day, str(arrival), str(departure))
        if stop_key in seen_stop_keys:
            if len(duplicate_stop_entries) < 10:
                duplicate_stop_entries.append(entry)
        else:
            seen_stop_keys.add(stop_key)

        train_to_stops[train_num].append(entry)

    # Multi-day and overnight analysis per train
    multi_day_trains = 0
    max_days_seen = 1
    trains_with_max_day: dict[str, int] = {}
    overnight_schedule_stops = 0  # departure < arrival on the same day OR day changes
    overnight_examples: list[dict[str, Any]] = []

    for tnum, stops in train_to_stops.items():
        days_for_train = [s.get("day") for s in stops if isinstance(s.get("day"), int)]
        max_d = max(days_for_train) if days_for_train else 1
        if max_d > max_days_seen:
            max_days_seen = max_d
        if max_d > 1:
            multi_day_trains += 1
            trains_with_max_day[tnum] = max_d

        # Check stops where arrival and departure are on same day and dep < arr (midnight rollover within station)
        for s in stops:
            arr = s.get("arrival")
            dep = s.get("departure")
            if (
                arr
                and dep
                and str(arr) != "None"
                and str(dep) != "None"
                and TIME_REGEX.match(str(arr))
                and TIME_REGEX.match(str(dep))
            ):
                if str(dep) < str(arr):
                    overnight_schedule_stops += 1
                    if len(overnight_examples) < 10:
                        overnight_examples.append(s)

    # Running-day fields check
    running_day_fields = [
        k
        for k in keys_observed
        if any(
            sub in k.lower()
            for sub in ["day", "mon", "tue", "wed", "thu", "fri", "sat", "sun", "run"]
        )
    ]

    # Cross-reference: trains in schedules vs trains.json
    schedules_train_numbers = set(train_schedule_counts.keys())
    trains_in_json_without_schedules = train_numbers - schedules_train_numbers
    trains_in_schedules_without_json = schedules_train_numbers - train_numbers

    return {
        "total_entries": total_entries,
        "keys_in_schedule_records": sorted(list(keys_observed)),
        "running_day_keys_found": running_day_fields,
        "running_day_data_present": False,  # Only 'day' (offset day of journey) exists, no day-of-week operating schedule
        "arrival_string_none_count": arrival_none_count,
        "departure_string_none_count": departure_none_count,
        "both_string_none_count": both_none_count,
        "arrival_missing_or_null_count": arrival_missing_or_null,
        "departure_missing_or_null_count": departure_missing_or_null,
        "invalid_arrival_format_count": len(invalid_arrival_format),
        "invalid_arrival_format_examples": invalid_arrival_format,
        "invalid_departure_format_count": len(invalid_departure_format),
        "invalid_departure_format_examples": invalid_departure_format,
        "day_distribution": dict(sorted(day_distribution.items(), key=lambda x: str(x[0]))),
        "unusual_day_offsets_count": len(unusual_day_offsets),
        "unusual_day_offsets_examples": unusual_day_offsets,
        "multi_day_trains_count": multi_day_trains,
        "max_day_offset_seen": max_days_seen,
        "trains_with_highest_days": [
            {"train_number": t, "max_day": d}
            for t, d in sorted(trains_with_max_day.items(), key=lambda x: x[1], reverse=True)[:10]
        ],
        "overnight_stops_with_dep_before_arr": overnight_schedule_stops,
        "overnight_stop_examples": overnight_examples,
        "duplicate_schedule_entries_count": len(duplicate_stop_entries),
        "duplicate_schedule_examples": duplicate_stop_entries,
        "unique_trains_in_schedules": len(schedules_train_numbers),
        "trains_in_trains_json_without_schedules_count": len(trains_in_json_without_schedules),
        "trains_in_trains_json_without_schedules_sample": list(trains_in_json_without_schedules)[:10],
        "trains_in_schedules_without_trains_json_count": len(trains_in_schedules_without_json),
        "trains_in_schedules_without_trains_json_sample": list(trains_in_schedules_without_json)[:10],
        "unique_stations_in_schedules": len(station_reference_counts),
        "stations_in_schedules_missing_from_stations_json_count": len(unknown_stations_in_schedules),
        "stations_in_schedules_missing_from_stations_json_sample": list(unknown_stations_in_schedules)[:20],
        "stations_in_schedules_missing_from_stations_json_examples": unknown_station_examples[:5],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Indian Railways dataset.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data",
        help="Directory containing dataset files.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "docs" / "audit_results.json",
        help="Path to save full audit findings as JSON.",
    )
    args = parser.parse_args()

    data_dir: Path = args.data_dir
    stations_path = data_dir / "stations.json"
    trains_path = data_dir / "trains.json"
    schedules_path = data_dir / "schedules.json"

    for p in [stations_path, trains_path, schedules_path]:
        if not p.is_file():
            print(f"Error: {p} not found. Please run scripts/download_data.py first.", file=sys.stderr)
            return 1

    print("Loading stations.json...")
    with open(stations_path, "r", encoding="utf-8") as f:
        stations_data = json.load(f)

    print("Loading trains.json...")
    with open(trains_path, "r", encoding="utf-8") as f:
        trains_data = json.load(f)

    print("Loading schedules.json (this may take a few seconds)...")
    with open(schedules_path, "r", encoding="utf-8") as f:
        schedules_data = json.load(f)

    print("Auditing stations...")
    station_results = audit_stations(stations_data)
    station_codes = station_results.pop("all_station_codes")

    print("Auditing trains...")
    train_results = audit_trains(trains_data)
    train_numbers = train_results.pop("all_train_numbers")

    print("Auditing schedules and cross-references...")
    schedule_results = audit_schedules(schedules_data, station_codes, train_numbers)

    full_report = {
        "stations": station_results,
        "trains": train_results,
        "schedules": schedule_results,
    }

    # Ensure output dir exists
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(full_report, f, indent=2)

    print("\n" + "=" * 70)
    print("AUDIT SUMMARY REPORT")
    print("=" * 70)
    print("\n--- STATIONS ---")
    print(f"Total station records:        {station_results['total_records']:,}")
    print(f"Unique station codes:         {station_results['unique_codes']:,}")
    print(f"Duplicate station codes:      {station_results['duplicate_code_count']:,} (Excess records: {station_results['duplicate_total_excess_records']:,})")
    print(f"Missing names:                {station_results['missing_names_count']:,}")
    print(f"Missing coordinates:          {station_results['missing_coords_count']:,}")
    print(f"Invalid / out-of-box coords:  {station_results['invalid_coords_count']:,}")

    print("\n--- TRAINS ---")
    print(f"Total train records:          {train_results['total_records']:,}")
    print(f"Unique train numbers:         {train_results['unique_numbers']:,}")
    print(f"Duplicate train numbers:      {train_results['duplicate_number_count']:,} (Excess records: {train_results['duplicate_total_excess_records']:,})")
    print(f"Missing names:                {train_results['missing_names_count']:,}")

    print("\n--- SCHEDULES ---")
    print(f"Total schedule entries:       {schedule_results['total_entries']:,}")
    print(f"Arrival 'None' strings:       {schedule_results['arrival_string_none_count']:,} (Origin stops)")
    print(f"Departure 'None' strings:     {schedule_results['departure_string_none_count']:,} (Terminus stops)")
    print(f"Both 'None' strings:          {schedule_results['both_string_none_count']:,}")
    print(f"Invalid arrival formats:      {schedule_results['invalid_arrival_format_count']:,}")
    print(f"Invalid departure formats:    {schedule_results['invalid_departure_format_count']:,}")
    print(f"Day distribution:             {schedule_results['day_distribution']}")
    print(f"Unusual day offsets:          {schedule_results['unusual_day_offsets_count']:,}")
    print(f"Multi-day trains:             {schedule_results['multi_day_trains_count']:,} (Max day offset: {schedule_results['max_day_offset_seen']})")
    print(f"Overnight stops (dep < arr):  {schedule_results['overnight_stops_with_dep_before_arr']:,}")
    print(f"Duplicate schedule entries:   {schedule_results['duplicate_schedule_entries_count']:,}")
    print(f"Running-day info present:     {schedule_results['running_day_data_present']} (Keys: {schedule_results['running_day_keys_found']})")

    print("\n--- CROSS-REFERENCES ---")
    print(f"Unique trains in schedules:   {schedule_results['unique_trains_in_schedules']:,}")
    print(f"Trains in trains.json without schedules:  {schedule_results['trains_in_trains_json_without_schedules_count']:,}")
    print(f"Trains in schedules without trains.json:  {schedule_results['trains_in_schedules_without_trains_json_count']:,}")
    print(f"Unique stations in schedules: {schedule_results['unique_stations_in_schedules']:,}")
    print(f"Stations in schedules NOT in stations.json: {schedule_results['stations_in_schedules_missing_from_stations_json_count']:,}")

    print("\nFull audit details saved to:", args.output.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
