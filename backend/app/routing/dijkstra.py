"""Baseline Time-Expanded Graph + Dijkstra Routing Engine.

Provides an independent, shortest-path graph search implementation
used as a correctness oracle to verify RAPTOR results.
"""

from __future__ import annotations

import datetime
import heapq
from typing import Any

from backend.app.core.time_utils import (
    calculate_datetime_from_query,
    format_duration,
)
from backend.app.core.timetable import TimetableStore
from backend.app.models.itinerary import IntermediateStop, Itinerary, Leg, TransferInfo
from backend.app.routing.pareto import deduplicate_itineraries, filter_pareto_itineraries


class DijkstraRouter:
    """Baseline time-expanded Dijkstra router."""

    def __init__(self, store: TimetableStore) -> None:
        self.store = store

    def search(
        self,
        origin: str,
        destination: str,
        query_date: datetime.date,
        query_time_mins: int,
        min_transfer_buffer: int = 15,
        max_transfers: int = 2,
        max_transfer_wait: int = 720,
    ) -> list[Itinerary]:
        origin = origin.strip().upper()
        destination = destination.strip().upper()

        if origin not in self.store.stations or destination not in self.store.stations:
            return []
        if origin == destination:
            return []

        # Priority queue item: (current_time_mins, current_station, transfers_count, history)
        # history is a list of tuples: (train_number, board_idx, alight_idx, dep_mins, arr_mins)
        pq: list[tuple[int, str, int, list[tuple[str, int, int, int, int]]]] = []
        heapq.heappush(pq, (query_time_mins, origin, 0, []))

        # Best arrival seen: (station, transfers_count) -> earliest_arrival_time
        best_arrival: dict[tuple[str, int], int] = {}
        best_arrival[(origin, 0)] = query_time_mins

        candidate_itineraries: list[Itinerary] = []

        while pq:
            curr_time, curr_st, num_transfers, history = heapq.heappop(pq)

            if curr_time > best_arrival.get((curr_st, num_transfers), float("inf")):
                continue

            if curr_st == destination:
                itin = self._build_itinerary(
                    origin, destination, history, query_date, query_time_mins
                )
                if itin:
                    candidate_itineraries.append(itin)
                # Keep exploring for other transfer combinations (e.g. fewer transfers)
                if len(candidate_itineraries) >= 10:
                    break
                continue

            if num_transfers > max_transfers:
                continue

            # Outbound trains from curr_st
            for tnum, board_idx in self.store.station_to_train_stops.get(curr_st, []):
                stops = self.store.schedules.get(tnum, [])
                if board_idx >= len(stops):
                    continue

                board_stop = stops[board_idx]
                stop_dep_tod = board_stop.departure_mins

                ready_time = curr_time
                is_transfer = len(history) > 0
                if is_transfer:
                    ready_time += min_transfer_buffer

                wait = (stop_dep_tod - ready_time) % 1440
                board_dep = ready_time + wait
                transfer_wait = board_dep - curr_time

                if is_transfer and transfer_wait > max_transfer_wait:
                    continue

                # Scan downstream stops
                for alight_idx in range(board_idx + 1, len(stops)):
                    alight_stop = stops[alight_idx]
                    next_st = alight_stop.station_code
                    delta = alight_stop.arrival_mins - board_stop.departure_mins
                    alight_arr = board_dep + delta

                    next_transfers = num_transfers + (1 if is_transfer else 0)
                    if next_transfers > max_transfers:
                        continue

                    # Pruning: if we already reached next_st with equal or fewer transfers at earlier/equal time
                    prev_best = best_arrival.get((next_st, next_transfers), float("inf"))
                    if alight_arr < prev_best:
                        best_arrival[(next_st, next_transfers)] = alight_arr
                        new_history = list(history)
                        new_history.append((tnum, board_idx, alight_idx, board_dep, alight_arr))
                        heapq.heappush(
                            pq,
                            (alight_arr, next_st, next_transfers, new_history),
                        )

        deduped = deduplicate_itineraries(candidate_itineraries)
        pareto = filter_pareto_itineraries(deduped)
        return pareto if pareto else deduped

    def _build_itinerary(
        self,
        origin: str,
        destination: str,
        history: list[tuple[str, int, int, int, int]],
        query_date: datetime.date,
        query_time_mins: int,
    ) -> Itinerary | None:
        legs: list[Leg] = []
        transfers: list[TransferInfo] = []

        for tnum, board_idx, alight_idx, dep_mins, arr_mins in history:
            train = self.store.trains.get(tnum)
            train_name = train.name if train else f"Train {tnum}"
            stops = self.store.schedules.get(tnum, [])

            board_stop = stops[board_idx]
            alight_stop = stops[alight_idx]

            intermediate: list[IntermediateStop] = []
            for m_idx in range(board_idx + 1, alight_idx):
                m = stops[m_idx]
                intermediate.append(
                    IntermediateStop(
                        station_code=m.station_code,
                        station_name=m.station_name,
                        arrival_time=m.arrival_time,
                        departure_time=m.departure_time,
                        day=m.day,
                    )
                )

            dep_dt = calculate_datetime_from_query(query_date, query_time_mins, dep_mins)
            arr_dt = calculate_datetime_from_query(query_date, query_time_mins, arr_mins)
            duration = arr_mins - dep_mins

            leg = Leg(
                train_number=tnum,
                train_name=train_name,
                from_station_code=board_stop.station_code,
                from_station_name=board_stop.station_name,
                to_station_code=alight_stop.station_code,
                to_station_name=alight_stop.station_name,
                departure_time=dep_dt.strftime("%H:%M"),
                departure_date=dep_dt.strftime("%Y-%m-%d"),
                departure_day_offset=(dep_mins // 1440) + 1,
                arrival_time=arr_dt.strftime("%H:%M"),
                arrival_date=arr_dt.strftime("%Y-%m-%d"),
                arrival_day_offset=(arr_mins // 1440) + 1,
                duration_minutes=duration,
                duration_formatted=format_duration(duration),
                intermediate_stops_count=len(intermediate),
                intermediate_stops=intermediate,
            )
            legs.append(leg)

        for i in range(len(legs) - 1):
            leg_prev = legs[i]
            leg_next = legs[i + 1]
            prev_arr_dt = datetime.datetime.strptime(
                f"{leg_prev.arrival_date} {leg_prev.arrival_time}", "%Y-%m-%d %H:%M"
            )
            next_dep_dt = datetime.datetime.strptime(
                f"{leg_next.departure_date} {leg_next.departure_time}", "%Y-%m-%d %H:%M"
            )
            wait_mins = int((next_dep_dt - prev_arr_dt).total_seconds() // 60)
            transfers.append(
                TransferInfo(
                    station_code=leg_prev.to_station_code,
                    station_name=leg_prev.to_station_name,
                    waiting_minutes=wait_mins,
                    waiting_formatted=format_duration(wait_mins),
                )
            )

        if not legs:
            return None

        first = legs[0]
        last = legs[-1]
        start_dt = datetime.datetime.strptime(
            f"{first.departure_date} {first.departure_time}", "%Y-%m-%d %H:%M"
        )
        end_dt = datetime.datetime.strptime(
            f"{last.arrival_date} {last.arrival_time}", "%Y-%m-%d %H:%M"
        )
        total_duration = int((end_dt - start_dt).total_seconds() // 60)
        num_transfers = len(legs) - 1

        return Itinerary(
            id=f"{first.train_number}_{num_transfers}tx_dijkstra",
            from_station_code=origin,
            from_station_name=first.from_station_name,
            to_station_code=destination,
            to_station_name=last.to_station_name,
            departure_time=first.departure_time,
            departure_date=first.departure_date,
            arrival_time=last.arrival_time,
            arrival_date=last.arrival_date,
            total_duration_minutes=total_duration,
            total_duration_formatted=format_duration(total_duration),
            transfers_count=num_transfers,
            is_direct=(num_transfers == 0),
            legs=legs,
            transfers=transfers,
        )
