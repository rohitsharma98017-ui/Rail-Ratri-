"""Time and duration utility functions for RailRoute.

Timestamps in Indian Railways can span multiple days (e.g. Day 1, Day 2, Day 3, Day 4).
We represent time internally as integer minutes from the reference epoch (Day 1, 00:00:00).
1 day = 1440 minutes.
"""

from __future__ import annotations

import datetime
import re

TIME_RE = re.compile(r"^([0-1]?[0-9]|2[0-3]):([0-5][0-9])(:([0-5][0-9]))?$")


def parse_time_to_minutes(time_str: str | None) -> int | None:
    """Parse 'HH:MM:SS' or 'HH:MM' into minutes from 00:00.

    Returns None if time_str is None or 'None' or empty.
    """
    if not time_str or time_str == "None":
        return None
    match = TIME_RE.match(time_str.strip())
    if not match:
        return None
    hours = int(match.group(1))
    minutes = int(match.group(2))
    return hours * 60 + minutes


def to_abs_minutes(time_str: str | None, day: int | None = 1) -> int | None:
    """Convert time string and 1-based day offset to continuous absolute minutes.

    Day 1, 00:00 -> 0
    Day 1, 15:30 -> 930
    Day 2, 06:15 -> 1440 + 375 = 1815
    """
    mins = parse_time_to_minutes(time_str)
    if mins is None:
        return None
    day_val = day if day is not None and day >= 1 else 1
    return (day_val - 1) * 1440 + mins


def minutes_to_time_str(total_minutes: int) -> str:
    """Convert total absolute minutes into 'HH:MM' string (within 24-hour cycle)."""
    normalized = total_minutes % 1440
    hours = normalized // 60
    minutes = normalized % 60
    return f"{hours:02d}:{minutes:02d}"


def minutes_to_day_offset(total_minutes: int) -> int:
    """Calculate 1-based day offset from total minutes."""
    return (total_minutes // 1440) + 1


def format_duration(duration_minutes: int) -> str:
    """Format duration in minutes to human-readable string (e.g., '14h 25m' or '1d 4h 10m')."""
    if duration_minutes < 0:
        return "0m"
    days = duration_minutes // 1440
    remaining = duration_minutes % 1440
    hours = remaining // 60
    mins = remaining % 60

    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0 or days > 0:
        parts.append(f"{hours}h")
    parts.append(f"{mins}m")
    return " ".join(parts)


def calculate_datetime_from_query(
    query_date: datetime.date,
    query_time_mins: int,
    abs_mins: int,
) -> datetime.datetime:
    """Calculate the estimated datetime of a stop given the query start date and time."""
    journey_delta_mins = abs_mins - query_time_mins
    base_dt = datetime.datetime.combine(query_date, datetime.time(0, 0)) + datetime.timedelta(
        minutes=abs_mins
    )
    return base_dt
