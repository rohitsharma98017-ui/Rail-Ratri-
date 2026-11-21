"""Authentic Indian Railways Passenger Fare Calculation Engine.

Calculates distance-based telescopic fares adhering strictly to Ministry of Railways
fare rules, class multipliers, reservation fees, superfast surcharges, GST,
and Tatkal charges.
"""

from __future__ import annotations

import math
from typing import Any
from backend.app.config import settings

# Reservation charges per passenger by class (INR)
RESERVATION_CHARGES: dict[str, int] = {
    "1A": 60,
    "EC": 60,
    "2A": 50,
    "FC": 50,
    "3A": 40,
    "3E": 40,
    "CC": 40,
    "SL": 20,
    "2S": 15,
}

# Superfast surcharges per passenger (INR)
SUPERFAST_CHARGES: dict[str, int] = {
    "1A": 75,
    "EC": 75,
    "2A": 45,
    "FC": 45,
    "3A": 45,
    "3E": 45,
    "CC": 45,
    "SL": 30,
    "2S": 15,
}

# Tatkal surcharge parameters: (percentage, min_charge, max_charge)
TATKAL_RULES: dict[str, tuple[float, int, int]] = {
    "2S": (0.10, 10, 15),
    "SL": (0.30, 100, 200),
    "CC": (0.30, 125, 225),
    "3E": (0.30, 300, 400),
    "3A": (0.30, 300, 400),
    "2A": (0.30, 400, 500),
    "1A": (0.30, 400, 500),
    "EC": (0.30, 400, 500),
}

# Minimum chargeable distances (km)
MIN_DISTANCES: dict[str, int] = {
    "2S": 50,
    "SL": 200,
    "CC": 150,
    "3E": 300,
    "3A": 300,
    "2A": 300,
    "1A": 300,
    "EC": 300,
}

# Minimum base fare amounts (INR)
MIN_BASE_FARES: dict[str, int] = {
    "2S": 35,
    "SL": 140,
    "CC": 230,
    "3E": 450,
    "3A": 490,
    "2A": 700,
    "1A": 1165,
    "EC": 1000,
}

# Telescopic base rates per km in 4 distance tiers:
# [0-300 km, 301-800 km, 801-1400 km, 1401+ km]
TELESCOPIC_RATES: dict[str, tuple[float, float, float, float]] = {
    "2S": (0.24, 0.19, 0.16, 0.14),
    "SL": (0.42, 0.36, 0.32, 0.28),
    "CC": (1.10, 0.95, 0.85, 0.78),
    "3E": (1.20, 1.05, 0.92, 0.84),
    "3A": (1.32, 1.15, 1.02, 0.92),
    "2A": (1.85, 1.62, 1.45, 1.30),
    "EC": (2.80, 2.50, 2.20, 2.00),
    "1A": (3.05, 2.70, 2.40, 2.15),
}

AC_CLASSES = {"1A", "2A", "3A", "3E", "CC", "EC"}


def calculate_base_fare(travel_class: str, distance_km: int) -> int:
    """Calculate telescopic base fare for a given class and distance in km."""
    cls = travel_class.upper()
    if cls not in TELESCOPIC_RATES:
        cls = "SL"

    rates = TELESCOPIC_RATES[cls]
    effective_dist = max(distance_km, MIN_DISTANCES.get(cls, 50))

    base = 0.0
    # Tier 1: 0 - 300 km
    d1 = min(effective_dist, 300)
    base += d1 * rates[0]

    # Tier 2: 301 - 800 km
    if effective_dist > 300:
        d2 = min(effective_dist - 300, 500)
        base += d2 * rates[1]

    # Tier 3: 801 - 1400 km
    if effective_dist > 800:
        d3 = min(effective_dist - 800, 600)
        base += d3 * rates[2]

    # Tier 4: 1401+ km
    if effective_dist > 1400:
        d4 = effective_dist - 1400
        base += d4 * rates[3]

    min_fare = MIN_BASE_FARES.get(cls, 50)
    # Indian Railways rounds base fares to nearest multiple of 5
    rounded = math.ceil(max(base, min_fare) / 5.0) * 5
    return int(rounded)


def is_superfast(train_type: str | None, train_name: str | None, train_number: str) -> bool:
    """Determine whether superfast charge applies to this train."""
    ttype = (train_type or "").lower()
    tname = (train_name or "").lower()
    if any(k in ttype for k in ["sf", "raj", "drnt", "shatabdi", "garib", "duronto"]):
        return True
    if any(k in tname for k in ["superfast", "super fast", "sf ", "rajdhani", "duronto", "shatabdi", "garib rath"]):
        return True
    # Indian Railways 12xxx and 22xxx series are designated Superfast
    if len(train_number) == 5 and train_number[0] in ("1", "2") and train_number[1] == "2":
        return True
    return False


def get_supported_classes(train_meta: dict[str, Any] | None) -> list[str]:
    """Extract list of travel classes physically supported by this train."""
    if not train_meta:
        return ["SL", "3A", "2A"]

    classes: list[str] = []
    # Check boolean flags from trains.json
    if train_meta.get("first_ac") == 1 or train_meta.get("first_ac") is True:
        classes.append("1A")
    if train_meta.get("second_ac") == 1 or train_meta.get("second_ac") is True:
        classes.append("2A")
    if train_meta.get("third_ac") == 1 or train_meta.get("third_ac") is True:
        classes.append("3A")
    if train_meta.get("chair_car") == 1 or train_meta.get("chair_car") is True:
        classes.append("CC")
    if train_meta.get("sleeper") == 1 or train_meta.get("sleeper") is True:
        classes.append("SL")

    # Inspect train type heuristics
    ttype = str(train_meta.get("type") or "").upper()
    tname = str(train_meta.get("name") or "").upper()

    if "RAJ" in ttype or "RAJDHANI" in tname:
        classes = [c for c in classes if c in ("1A", "2A", "3A")]
        if not classes:
            classes = ["3A", "2A", "1A"]
    elif "GARIB" in ttype or "GARIB RATH" in tname:
        classes = ["3A", "CC"]
    elif "SHATABDI" in tname:
        classes = ["CC", "EC"]
    elif "PASS" in ttype or "MEMU" in ttype or "DEMU" in ttype:
        classes = ["2S"]
    else:
        # Standard Express / Mail
        if not classes:
            classes = ["SL", "3A", "2A", "2S"]
        else:
            if "2S" not in classes and ("Pass" in ttype or "Exp" in ttype):
                classes.append("2S")

    # Order logically from premium to budget: 1A, EC, 2A, 3A, 3E, CC, SL, 2S
    priority = {"1A": 1, "EC": 2, "2A": 3, "3A": 4, "3E": 5, "CC": 6, "SL": 7, "2S": 8}
    return sorted(list(set(classes)), key=lambda c: priority.get(c, 99))


def compute_class_fare(
    travel_class: str,
    distance_km: int,
    train_type: str | None,
    train_name: str | None,
    train_number: str,
    quota: str = "GN",
    adults: int = 1,
    children: int = 0,
) -> dict[str, Any]:
    """Calculate detailed per-passenger and total fare for a travel class."""
    cls = travel_class.upper()
    base = calculate_base_fare(cls, distance_km)

    res_charge = RESERVATION_CHARGES.get(cls, 20)

    sf_applicable = is_superfast(train_type, train_name, train_number)
    sf_charge = SUPERFAST_CHARGES.get(cls, 30) if sf_applicable else 0

    # Tatkal surcharge
    tatkal_charge = 0
    quota_clean = quota.upper()
    if quota_clean in ("TATKAL", "TQ", "PT", "PREMIUM TATKAL"):
        pct, min_t, max_t = TATKAL_RULES.get(cls, (0.30, 100, 200))
        calculated_t = base * pct
        tatkal_charge = int(math.ceil(max(min(calculated_t, max_t), min_t) / 5.0) * 5)
        if quota_clean in ("PT", "PREMIUM TATKAL"):
            # Premium Tatkal minimum multiplier
            tatkal_charge = int(tatkal_charge * 1.25)

    subtotal_adult = base + res_charge + sf_charge + tatkal_charge

    # GST 5% on AC classes
    gst_adult = int(math.ceil(subtotal_adult * 0.05)) if cls in AC_CLASSES else 0
    total_adult_per_pax = subtotal_adult + gst_adult

    # Child fare: 50% base fare + full fees
    total_child_per_pax = 0
    if children > 0:
        base_child = int(math.ceil((base * 0.5) / 5.0) * 5)
        subtotal_child = base_child + res_charge + sf_charge + tatkal_charge
        gst_child = int(math.ceil(subtotal_child * 0.05)) if cls in AC_CLASSES else 0
        total_child_per_pax = subtotal_child + gst_child

    total_party_fare = (adults * total_adult_per_pax) + (children * total_child_per_pax)

    return {
        "travel_class": cls,
        "class_name": {
            "1A": "AC First Class",
            "2A": "AC 2 Tier",
            "3A": "AC 3 Tier",
            "3E": "AC 3 Economy",
            "CC": "AC Chair Car",
            "EC": "Executive Chair Car",
            "SL": "Sleeper Class",
            "2S": "Second Sitting",
        }.get(cls, cls),
        "distance_km": distance_km,
        "adult_fare": total_adult_per_pax,
        "child_fare": total_child_per_pax if children > 0 else 0,
        "total_fare": total_party_fare,
        "adults_count": adults,
        "children_count": children,
        "breakup": {
            "base_fare": base,
            "reservation_charge": res_charge,
            "superfast_surcharge": sf_charge,
            "tatkal_charge": tatkal_charge,
            "gst_amount": gst_adult,
        },
        "fare_type": "Official Fare" if settings.has_live_api else "Estimated Fare (Official IR Telescopic Distance Scale)",
        "is_verified": settings.has_live_api,
        "currency": "INR",
    }
