"""RAPTOR (Round-Based Public Transit Routing) Engine.

Optimized multi-modal and transit connection algorithm that computes
Pareto-optimal journeys (earliest arrival and fewest transfers).
"""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.core.time_utils import (
    calculate_datetime_from_query,
    format_duration,
    minutes_to_time_str,
)
from backend.app.core.timetable import TimetableStore
from backend.app.models.itinerary import IntermediateStop, Itinerary, Leg, TransferInfo
from backend.app.routing.pareto import deduplicate_itineraries, filter_pareto_itineraries


class RaptorRouter:
    """Implements round-based routing on railway timetables."""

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
        max_transfer_wait: int = 720,  # 12 hours max wait at a transfer station
    ) -> list[Itinerary]:
        """Search for Pareto-optimal routes from origin to destination."""
        origin = origin.strip().upper()
        destination = destination.strip().upper()

        if origin not in self.store.stations or destination not in self.store.stations:
            return []

        if origin == destination:
            return []

        # Number of rounds = max_transfers + 1 (e.g. 0 transfers = round 1, 1 transfer = round 2, 2 transfers = round 3)
        max_rounds = max_transfers + 1

        # tau[k][station] -> earliest arrival time in continuous absolute minutes from journey start
        tau: list[dict[str, int]] = [{} for _ in range(max_rounds + 1)]
        tau[0][origin] = query_time_mins

        # parent[k][station] -> (prev_station, train_number, board_idx, alight_idx, dep_mins, arr_mins)
        parent: list[dict[str, tuple[str, str, int, int, int, int]]] = [
            {} for _ in range(max_rounds + 1)
        ]

        marked_stations: set[str] = {origin}
        found_itineraries: list[Itinerary] = []

        for k in range(1, max_rounds + 1):
            # Copy forward arrival times from previous round
            for st, arr in tau[k - 1].items():
                tau[k][st] = arr

            # Find all trains serving marked stations
            candidate_trains: dict[str, int] = {}  # tnum -> earliest marked stop index
            for st in marked_stations:
                for tnum, idx in self.store.station_to_train_stops.get(st, []):
                    if tnum not in candidate_trains or idx < candidate_trains[tnum]:
                        candidate_trains[tnum] = idx

            marked_stations = set()

            for tnum, first_marked_idx in candidate_trains.items():
                stops = self.store.schedules.get(tnum)
                if not stops:
                    continue

                # We scan downstream stops along this train
                current_board_idx: int | None = None
                current_board_dep: int | None = None

                for idx in range(first_marked_idx, len(stops)):
                    stop = stops[idx]
                    st_code = stop.station_code

                    # Can we alight here from a previous boarding along this train?
                    if current_board_idx is not None and current_board_dep is not None:
                        # Elapsed time from board station departure to this stop arrival
                        delta = stop.arrival_mins - stops[current_board_idx].departure_mins
                        alight_arr = current_board_dep + delta

                        best_known = tau[k].get(st_code, float("inf"))
                        if alight_arr < best_known:
                            tau[k][st_code] = alight_arr
                            parent[k][st_code] = (
                                stops[current_board_idx].station_code,
                                tnum,
                                current_board_idx,
                                idx,
                                current_board_dep,
                                alight_arr,
                            )
                            marked_stations.add(st_code)

                    # Can we board (or re-board) this train at station st_code?
                    prev_arr = tau[k - 1].get(st_code)
                    if prev_arr is not None:
                        # Earliest departure calculation
                        stop_dep_time = stop.departure_mins
                        ready_time = prev_arr
                        if k > 1:
                            # Must wait at least min_transfer_buffer
                            ready_time += min_transfer_buffer

                        # Wait for the next daily occurrence of this train
                        wait = (stop_dep_time - ready_time) % 1440
                        candidate_dep = ready_time + wait
                        transfer_wait = candidate_dep - prev_arr

                        # Validate transfer constraints
                        valid_board = True
                        if k > 1 and transfer_wait > max_transfer_wait:
                            valid_board = False

                        if valid_board:
                            if current_board_dep is None:
                                current_board_idx = idx
                                current_board_dep = candidate_dep
                            else:
                                # Compare with existing boarding: if boarding here yields earlier arrival
                                if candidate_dep < current_board_dep + (stop.departure_mins - stops[current_board_idx].departure_mins):
                                    current_board_idx = idx
                                    current_board_dep = candidate_dep

            # If destination was reached in round k, reconstruct itinerary
            if destination in tau[k]:
                itin = self._reconstruct_itinerary(
                    origin,
                    destination,
                    k,
                    parent,
                    query_date,
                    query_time_mins,
                )
                if itin:
                    found_itineraries.append(itin)

        deduped = deduplicate_itineraries(found_itineraries)
        pareto = filter_pareto_itineraries(deduped)
        return pareto if pareto else deduped

    def _reconstruct_itinerary(
        self,
        origin: str,
        destination: str,
        round_k: int,
        parent: list[dict[str, tuple[str, str, int, int, int, int]]],
        query_date: datetime.date,
        query_time_mins: int,
    ) -> Itinerary | None:
        """Trace back parent pointers to construct an Itinerary with Legs and Transfers."""
        legs: list[Leg] = []
        transfers: list[TransferInfo] = []

        curr_st = destination
        curr_k = round_k

        while curr_k > 0:
            if curr_st not in parent[curr_k]:
                return None
            prev_st, tnum, board_idx, alight_idx, dep_mins, arr_mins = parent[curr_k][curr_st]

            train = self.store.trains.get(tnum)
            train_name = train.name if train else f"Train {tnum}"
            stops = self.store.schedules.get(tnum, [])

            board_stop = stops[board_idx] if board_idx < len(stops) else None
            alight_stop = stops[alight_idx] if alight_idx < len(stops) else None

            from_name = board_stop.station_name if board_stop else prev_st
            to_name = alight_stop.station_name if alight_stop else curr_st

            # Intermediate stops along this leg
            intermediate: list[IntermediateStop] = []
            for m_idx in range(board_idx + 1, alight_idx):
                m_stop = stops[m_idx]
                intermediate.append(
                    IntermediateStop(
                        station_code=m_stop.station_code,
                        station_name=m_stop.station_name,
                        arrival_time=m_stop.arrival_time,
                        departure_time=m_stop.departure_time,
                        day=m_stop.day,
                    )
                )

            dep_dt = calculate_datetime_from_query(query_date, query_time_mins, dep_mins)
            arr_dt = calculate_datetime_from_query(query_date, query_time_mins, arr_mins)

            leg_duration = arr_mins - dep_mins

            leg = Leg(
                train_number=tnum,
                train_name=train_name,
                from_station_code=prev_st,
                from_station_name=from_name,
                to_station_code=curr_st,
                to_station_name=to_name,
                departure_time=dep_dt.strftime("%H:%M"),
                departure_date=dep_dt.strftime("%Y-%m-%d"),
                departure_day_offset=(dep_mins // 1440) + 1,
                arrival_time=arr_dt.strftime("%H:%M"),
                arrival_date=arr_dt.strftime("%Y-%m-%d"),
                arrival_day_offset=(arr_mins // 1440) + 1,
                duration_minutes=leg_duration,
                duration_formatted=format_duration(leg_duration),
                intermediate_stops_count=len(intermediate),
                intermediate_stops=intermediate,
            )
            legs.append(leg)

            curr_st = prev_st
            curr_k -= 1

        legs.reverse()

        # Build transfer waiting info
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

        first_leg = legs[0]
        last_leg = legs[-1]

        start_dt = datetime.datetime.strptime(
            f"{first_leg.departure_date} {first_leg.departure_time}", "%Y-%m-%d %H:%M"
        )
        end_dt = datetime.datetime.strptime(
            f"{last_leg.arrival_date} {last_leg.arrival_time}", "%Y-%m-%d %H:%M"
        )
        total_duration = int((end_dt - start_dt).total_seconds() // 60)

        num_transfers = len(legs) - 1
        itin_id = f"{first_leg.train_number}_{num_transfers}tx_{first_leg.departure_time.replace(':', '')}"

        return Itinerary(
            id=itin_id,
            from_station_code=origin,
            from_station_name=first_leg.from_station_name,
            to_station_code=destination,
            to_station_name=last_leg.to_station_name,
            departure_time=first_leg.departure_time,
            departure_date=first_leg.departure_date,
            arrival_time=last_leg.arrival_time,
            arrival_date=last_leg.arrival_date,
            total_duration_minutes=total_duration,
            total_duration_formatted=format_duration(total_duration),
            transfers_count=num_transfers,
            is_direct=(num_transfers == 0),
            legs=legs,
            transfers=transfers,
        )
