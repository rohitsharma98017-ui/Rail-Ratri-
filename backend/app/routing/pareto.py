"""Pareto optimality filtering for multi-criteria journey itineraries."""

from __future__ import annotations

from backend.app.models.itinerary import Itinerary


def filter_pareto_itineraries(itineraries: list[Itinerary]) -> list[Itinerary]:
    """Filter a list of itineraries down to the non-dominated Pareto frontier.

    Criteria to minimize:
    1. total_duration_minutes (or arrival_time)
    2. transfers_count
    """
    if not itineraries:
        return []

    # Sort primarily by duration, secondarily by transfers
    sorted_itin = sorted(itineraries, key=lambda x: (x.total_duration_minutes, x.transfers_count))

    pareto: list[Itinerary] = []
    min_transfers_seen = float("inf")

    for item in sorted_itin:
        if item.transfers_count < min_transfers_seen:
            pareto.append(item)
            min_transfers_seen = item.transfers_count

    # Mark flags
    if pareto:
        fastest = min(pareto, key=lambda x: x.total_duration_minutes)
        fewest_transfers = min(pareto, key=lambda x: x.transfers_count)

        labeled_pareto: list[Itinerary] = []
        for item in pareto:
            is_fast = (item.id == fastest.id)
            is_fewest = (item.id == fewest_transfers.id)
            # Reconstruct with flags
            labeled_pareto.append(
                item.model_copy(
                    update={
                        "is_fastest": is_fast,
                        "is_fewest_transfers": is_fewest,
                    }
                )
            )
        return labeled_pareto

    return []


def deduplicate_itineraries(itineraries: list[Itinerary]) -> list[Itinerary]:
    """Deduplicate itineraries having identical train sequence, boarding, and alighting stops."""
    seen_signatures: set[tuple[tuple[str, str, str], ...]] = set()
    unique: list[Itinerary] = []

    for item in itineraries:
        sig = tuple(
            (leg.train_number, leg.from_station_code, leg.to_station_code)
            for leg in item.legs
        )
        if sig not in seen_signatures:
            seen_signatures.add(sig)
            unique.append(item)

    return unique
