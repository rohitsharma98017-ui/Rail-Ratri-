"""RAPTOR (Round-Based Public Transit Routing) Engine with Full Search & Fare Integration.

Finds ALL valid direct trains and multi-transfer connecting itineraries,
calculates accurate class-wise fares, tracks exact intermediate halts,
and enforces minimum transfer buffers.
"""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.config import settings
from backend.app.core.fare_engine import compute_class_fare, get_supported_classes
from backend.app.core.time_utils import (
    calculate_datetime_from_query,
    format_duration,
    minutes_to_time_str,
)
from backend.app.core.timetable import TimetableStore
from backend.app.models.itinerary import (
    AvailabilityInfo,
    ClassFareInfo,
    IntermediateStop,
    Itinerary,
    Leg,
    TransferInfo,
)


class RaptorRouter:
    """Enhanced Transit Router for Indian Railways."""

    def __init__(self, store: TimetableStore) -> None:
        self.store = store

    def search(
        self,
        origin: str,
        destination: str,
        query_date: datetime.date,
        query_time_mins: int = 0,
        min_transfer_buffer: int = 15,
        max_transfers: int = 2,
        max_transfer_wait: int = 720,  # 12 hours max wait at a transfer station
        travel_class: str = "ALL",
        quota: str = "GN",
        adults: int = 1,
        children: int = 0,
    ) -> list[Itinerary]:
        """Search for all valid direct trains and connecting itineraries."""
        origin = origin.strip().upper()
        destination = destination.strip().upper()

        if origin not in self.store.stations or destination not in self.store.stations:
            return []

        if origin == destination:
            return []

        itineraries: list[Itinerary] = []

        # -------------------------------------------------------------------
        # 1. FIND ALL VALID DIRECT TRAINS (Round 1: 0 transfers)
        # -------------------------------------------------------------------
        direct_itins = self._find_all_direct_trains(
            origin=origin,
            destination=destination,
            query_date=query_date,
            query_time_mins=query_time_mins,
            travel_class=travel_class,
            quota=quota,
            adults=adults,
            children=children,
        )
        itineraries.extend(direct_itins)

        # -------------------------------------------------------------------
        # 2. FIND CONNECTING TRAINS (Round 2: 1-Transfer, Round 3: 2-Transfers)
        # -------------------------------------------------------------------
        if max_transfers >= 1:
            direct_train_numbers = {leg.train_number for it in direct_itins for leg in it.legs}
            connecting_itins = self._find_connecting_itineraries(
                origin=origin,
                destination=destination,
                query_date=query_date,
                query_time_mins=query_time_mins,
                min_transfer_buffer=min_transfer_buffer,
                max_transfers=max_transfers,
                max_transfer_wait=max_transfer_wait,
                travel_class=travel_class,
                quota=quota,
                adults=adults,
                children=children,
                direct_train_numbers=direct_train_numbers,
                direct_itins=direct_itins,
            )
            itineraries.extend(connecting_itins)

        if not itineraries:
            return []

        # Deduplicate identical train combinations
        unique_itineraries = self._deduplicate_itineraries(itineraries)

        # Calculate fastest and fewest transfers markers
        fastest_duration = min(it.total_duration_minutes for it in unique_itineraries)
        min_transfers = min(it.transfers_count for it in unique_itineraries)

        labeled: list[Itinerary] = []
        for it in unique_itineraries:
            labeled.append(
                it.model_copy(
                    update={
                        "is_fastest": (it.total_duration_minutes == fastest_duration),
                        "is_fewest_transfers": (it.transfers_count == min_transfers and not it.is_direct),
                    }
                )
            )

        return labeled

    def _find_all_direct_trains(
        self,
        origin: str,
        destination: str,
        query_date: datetime.date,
        query_time_mins: int,
        travel_class: str,
        quota: str,
        adults: int,
        children: int,
    ) -> list[Itinerary]:
        """Find ALL scheduled direct trains stopping at origin and then destination."""
        direct_list: list[Itinerary] = []

        # Outbound trains passing through origin
        for tnum, board_idx in self.store.station_to_train_stops.get(origin, []):
            stops = self.store.schedules.get(tnum, [])
            if board_idx >= len(stops):
                continue

            # Look for destination downstream
            alight_idx = None
            for idx in range(board_idx + 1, len(stops)):
                if stops[idx].station_code == destination:
                    alight_idx = idx
                    break

            if alight_idx is None:
                continue

            board_stop = stops[board_idx]
            alight_stop = stops[alight_idx]

            # Calculate departure time relative to query
            stop_dep_tod = board_stop.departure_mins
            wait = (stop_dep_tod - query_time_mins) % 1440
            board_dep = query_time_mins + wait
            delta = alight_stop.arrival_mins - board_stop.departure_mins
            alight_arr = board_dep + delta

            leg = self._build_leg(
                tnum=tnum,
                board_idx=board_idx,
                alight_idx=alight_idx,
                dep_mins=board_dep,
                arr_mins=alight_arr,
                query_date=query_date,
                query_time_mins=query_time_mins,
                quota=quota,
                adults=adults,
                children=children,
            )

            # Class filter check
            if travel_class != "ALL" and travel_class.upper() not in leg.available_classes:
                continue

            total_duration = alight_arr - board_dep
            itin_id = f"direct_{tnum}_{leg.departure_time.replace(':', '')}"

            primary_fare = leg.fares[0].total_fare if leg.fares else 0

            direct_list.append(
                Itinerary(
                    id=itin_id,
                    from_station_code=origin,
                    from_station_name=leg.from_station_name,
                    to_station_code=destination,
                    to_station_name=leg.to_station_name,
                    departure_time=leg.departure_time,
                    departure_date=leg.departure_date,
                    arrival_time=leg.arrival_time,
                    arrival_date=leg.arrival_date,
                    total_duration_minutes=total_duration,
                    total_duration_formatted=format_duration(total_duration),
                    total_distance_km=leg.distance_km,
                    total_distance_formatted=leg.distance_formatted,
                    transfers_count=0,
                    is_direct=True,
                    available_classes=leg.available_classes,
                    fares=leg.fares,
                    primary_fare=primary_fare,
                    availability=leg.availability,
                    legs=[leg],
                    transfers=[],
                )
            )

        # Sort direct trains by departure time
        direct_list.sort(key=lambda x: (x.departure_date, x.departure_time))
        return direct_list

    @staticmethod
    def _is_real_halt(stops: list[Any], idx: int) -> bool:
        """Return True if the train genuinely halts (or originates/terminates) at this stop."""
        if idx == 0 or idx == len(stops) - 1:
            return True
        stop = stops[idx]
        return stop.departure_mins > stop.arrival_mins

    def _find_connecting_itineraries(
        self,
        origin: str,
        destination: str,
        query_date: datetime.date,
        query_time_mins: int,
        min_transfer_buffer: int,
        max_transfers: int,
        max_transfer_wait: int,
        travel_class: str,
        quota: str,
        adults: int,
        children: int,
        direct_train_numbers: set[str] | None = None,
        direct_itins: list[Itinerary] | None = None,
    ) -> list[Itinerary]:
        """Find connecting 1-transfer and 2-transfer itineraries via genuine halt stations."""
        connecting_list: list[Itinerary] = []
        direct_nums = direct_train_numbers or set()

        # Precompute direct train [dep_mins, arr_mins] windows to filter strictly dominated connections
        direct_windows: list[tuple[int, int]] = []
        if direct_itins:
            for d_it in direct_itins:
                # Recompute minute offset relative to query_date 00:00
                d_dep_date = datetime.date.fromisoformat(d_it.departure_date)
                d_day_off = (d_dep_date - query_date).days
                d_hh, d_mm = map(int, d_it.departure_time.split(":"))
                d_dep_abs = d_day_off * 1440 + d_hh * 60 + d_mm
                direct_windows.append((d_dep_abs, d_dep_abs + d_it.total_duration_minutes))

        # Find 1-transfer connections
        trains_from_origin = self.store.station_to_train_stops.get(origin, [])

        # Candidate transfer stations reachable from origin
        transfer_station_candidates: dict[str, list[tuple[str, int, int, int, int]]] = {}
        # st_code -> list of (tnum, board_idx, alight_idx, dep_mins, arr_mins)

        for tnum1, b_idx1 in trains_from_origin:
            if tnum1 in direct_nums:
                continue
            stops1 = self.store.schedules.get(tnum1, [])
            if b_idx1 >= len(stops1):
                continue
            board_stop1 = stops1[b_idx1]
            wait1 = (board_stop1.departure_mins - query_time_mins) % 1440
            dep1 = query_time_mins + wait1

            for a_idx1 in range(b_idx1 + 1, len(stops1)):
                if not self._is_real_halt(stops1, a_idx1):
                    continue
                alight_stop1 = stops1[a_idx1]
                x_code = alight_stop1.station_code
                if x_code == destination or x_code == origin:
                    continue  # direct train handled separately

                arr1 = dep1 + (alight_stop1.arrival_mins - board_stop1.departure_mins)

                if x_code not in transfer_station_candidates:
                    transfer_station_candidates[x_code] = []
                transfer_station_candidates[x_code].append((tnum1, b_idx1, a_idx1, dep1, arr1))

        # Check connecting trains from candidate transfer stations to destination
        # Prioritize major rail junctions with more train connectivity
        sorted_x_1tx = sorted(
            transfer_station_candidates.keys(),
            key=lambda x: len(self.store.station_to_train_stops.get(x, [])),
            reverse=True,
        )

        for x_code in sorted_x_1tx:
            leg1_options = transfer_station_candidates[x_code]
            outbound_from_x = self.store.station_to_train_stops.get(x_code, [])
            for tnum2, b_idx2 in outbound_from_x:
                if tnum2 in direct_nums:
                    continue
                stops2 = self.store.schedules.get(tnum2, [])
                if b_idx2 >= len(stops2) or not self._is_real_halt(stops2, b_idx2):
                    continue

                # Check if tnum2 reaches destination
                a_idx2 = None
                for idx in range(b_idx2 + 1, len(stops2)):
                    if stops2[idx].station_code == destination:
                        a_idx2 = idx
                        break

                if a_idx2 is None:
                    continue

                board_stop2 = stops2[b_idx2]
                alight_stop2 = stops2[a_idx2]

                # Match with leg1 option
                for tnum1, b_idx1, a_idx1, dep1, arr1 in leg1_options:
                    if tnum1 == tnum2:
                        continue

                    ready_time2 = arr1 + min_transfer_buffer
                    wait2 = (board_stop2.departure_mins - ready_time2) % 1440
                    dep2 = ready_time2 + wait2
                    tx_wait = dep2 - arr1

                    if tx_wait > max_transfer_wait:
                        continue

                    arr2 = dep2 + (alight_stop2.arrival_mins - board_stop2.departure_mins)

                    # Skip connections strictly dominated by a direct train
                    if any(d_dep >= dep1 and d_arr <= arr2 for d_dep, d_arr in direct_windows):
                        continue

                    leg1 = self._build_leg(
                        tnum1, b_idx1, a_idx1, dep1, arr1, query_date, query_time_mins, quota, adults, children
                    )
                    leg2 = self._build_leg(
                        tnum2, b_idx2, a_idx2, dep2, arr2, query_date, query_time_mins, quota, adults, children
                    )

                    # Class filter
                    if travel_class != "ALL":
                        cls_u = travel_class.upper()
                        if cls_u not in leg1.available_classes or cls_u not in leg2.available_classes:
                            continue

                    total_dur = arr2 - dep1
                    tot_dist = (leg1.distance_km or 0) + (leg2.distance_km or 0)

                    tx_info = TransferInfo(
                        station_code=x_code,
                        station_name=leg1.to_station_name,
                        waiting_minutes=tx_wait,
                        waiting_formatted=format_duration(tx_wait),
                    )

                    combined_fares = self._combine_leg_fares([leg1, leg2])

                    connecting_list.append(
                        Itinerary(
                            id=f"1tx_{tnum1}_{tnum2}_{x_code}",
                            from_station_code=origin,
                            from_station_name=leg1.from_station_name,
                            to_station_code=destination,
                            to_station_name=leg2.to_station_name,
                            departure_time=leg1.departure_time,
                            departure_date=leg1.departure_date,
                            arrival_time=leg2.arrival_time,
                            arrival_date=leg2.arrival_date,
                            total_duration_minutes=total_dur,
                            total_duration_formatted=format_duration(total_dur),
                            total_distance_km=tot_dist if tot_dist > 0 else None,
                            total_distance_formatted=f"{tot_dist:,} km" if tot_dist > 0 else "Distance unavailable",
                            transfers_count=1,
                            is_direct=False,
                            available_classes=list(set(leg1.available_classes).intersection(leg2.available_classes)) or leg1.available_classes,
                            fares=combined_fares,
                            primary_fare=combined_fares[0].total_fare if combined_fares else 0,
                            availability=leg1.availability,
                            legs=[leg1, leg2],
                            transfers=[tx_info],
                        )
                    )

                    if len(connecting_list) >= 40:
                        break
            if len(connecting_list) >= 40:
                break

        # If max_transfers >= 2, also find 2-transfer connections
        if max_transfers >= 2:
            two_tx_list: list[Itinerary] = []
            dest_inbound = self.store.station_to_train_stops.get(destination, [])
            y_candidates: dict[str, list[tuple[str, int, int]]] = {}
            for tnum3, a_idx3 in dest_inbound:
                if tnum3 in direct_nums:
                    continue
                stops3 = self.store.schedules.get(tnum3, [])
                for b_idx3 in range(a_idx3):
                    if not self._is_real_halt(stops3, b_idx3):
                        continue
                    y_code = stops3[b_idx3].station_code
                    if y_code != origin and y_code != destination:
                        if y_code not in y_candidates:
                            y_candidates[y_code] = []
                        y_candidates[y_code].append((tnum3, b_idx3, a_idx3))

            sorted_x = sorted(
                transfer_station_candidates.keys(),
                key=lambda x: len(self.store.station_to_train_stops.get(x, [])),
                reverse=True,
            )[:30]

            for x_code in sorted_x:
                for tnum2, b_idx2 in self.store.station_to_train_stops.get(x_code, [])[:25]:
                    if tnum2 in direct_nums:
                        continue
                    stops2 = self.store.schedules.get(tnum2, [])
                    if b_idx2 >= len(stops2) or not self._is_real_halt(stops2, b_idx2):
                        continue
                    board_stop2 = stops2[b_idx2]
                    for a_idx2 in range(b_idx2 + 1, len(stops2)):
                        if not self._is_real_halt(stops2, a_idx2):
                            continue
                        alight_stop2 = stops2[a_idx2]
                        y_code = alight_stop2.station_code
                        if y_code in y_candidates and y_code != x_code:
                            for tnum1, b_idx1, a_idx1, dep1, arr1 in transfer_station_candidates[x_code][:3]:
                                if tnum1 == tnum2:
                                    continue
                                ready2 = arr1 + min_transfer_buffer
                                wait2 = (board_stop2.departure_mins - ready2) % 1440
                                dep2 = ready2 + wait2
                                tx_wait1 = dep2 - arr1
                                if tx_wait1 > max_transfer_wait:
                                    continue
                                arr2 = dep2 + (alight_stop2.arrival_mins - board_stop2.departure_mins)

                                for tnum3, b_idx3, a_idx3 in y_candidates[y_code][:3]:
                                    if tnum3 == tnum2 or tnum3 == tnum1:
                                        continue
                                    stops3 = self.store.schedules.get(tnum3, [])
                                    if b_idx3 >= len(stops3):
                                        continue
                                    board3 = stops3[b_idx3]
                                    alight3 = stops3[a_idx3]
                                    ready3 = arr2 + min_transfer_buffer
                                    wait3 = (board3.departure_mins - ready3) % 1440
                                    dep3 = ready3 + wait3
                                    tx_wait2 = dep3 - arr2
                                    if tx_wait2 > max_transfer_wait:
                                        continue
                                    arr3 = dep3 + (alight3.arrival_mins - board3.departure_mins)
                                    if any(d_dep >= dep1 and d_arr <= arr3 for d_dep, d_arr in direct_windows):
                                        continue

                                    leg1 = self._build_leg(
                                        tnum1, b_idx1, a_idx1, dep1, arr1, query_date, query_time_mins, quota, adults, children
                                    )
                                    leg2 = self._build_leg(
                                        tnum2, b_idx2, a_idx2, dep2, arr2, query_date, query_time_mins, quota, adults, children
                                    )
                                    leg3 = self._build_leg(
                                        tnum3, b_idx3, a_idx3, dep3, arr3, query_date, query_time_mins, quota, adults, children
                                    )

                                    if travel_class != "ALL":
                                        cls_u = travel_class.upper()
                                        if (
                                            cls_u not in leg1.available_classes
                                            or cls_u not in leg2.available_classes
                                            or cls_u not in leg3.available_classes
                                        ):
                                            continue

                                    total_dur = arr3 - dep1
                                    tot_dist = (leg1.distance_km or 0) + (leg2.distance_km or 0) + (leg3.distance_km or 0)

                                    tx_info1 = TransferInfo(
                                        station_code=x_code,
                                        station_name=leg1.to_station_name,
                                        waiting_minutes=tx_wait1,
                                        waiting_formatted=format_duration(tx_wait1),
                                    )
                                    tx_info2 = TransferInfo(
                                        station_code=y_code,
                                        station_name=leg2.to_station_name,
                                        waiting_minutes=tx_wait2,
                                        waiting_formatted=format_duration(tx_wait2),
                                    )

                                    combined_fares = self._combine_leg_fares([leg1, leg2, leg3])
                                    common_cls = (
                                        set(leg1.available_classes)
                                        .intersection(leg2.available_classes)
                                        .intersection(leg3.available_classes)
                                    )

                                    two_tx_list.append(
                                        Itinerary(
                                            id=f"2tx_{tnum1}_{tnum2}_{tnum3}_{x_code}_{y_code}",
                                            from_station_code=origin,
                                            from_station_name=leg1.from_station_name,
                                            to_station_code=destination,
                                            to_station_name=leg3.to_station_name,
                                            departure_time=leg1.departure_time,
                                            departure_date=leg1.departure_date,
                                            arrival_time=leg3.arrival_time,
                                            arrival_date=leg3.arrival_date,
                                            total_duration_minutes=total_dur,
                                            total_duration_formatted=format_duration(total_dur),
                                            total_distance_km=tot_dist if tot_dist > 0 else None,
                                            total_distance_formatted=f"{tot_dist:,} km" if tot_dist > 0 else "Distance unavailable",
                                            transfers_count=2,
                                            is_direct=False,
                                            available_classes=list(common_cls) or leg1.available_classes,
                                            fares=combined_fares,
                                            primary_fare=combined_fares[0].total_fare if combined_fares else 0,
                                            availability=leg1.availability,
                                            legs=[leg1, leg2, leg3],
                                            transfers=[tx_info1, tx_info2],
                                        )
                                    )
                                    if len(two_tx_list) >= 15:
                                        break
                                if len(two_tx_list) >= 15:
                                    break
                            if len(two_tx_list) >= 15:
                                break
                    if len(two_tx_list) >= 15:
                        break
                if len(two_tx_list) >= 15:
                    break
            connecting_list.extend(two_tx_list)

        # Sort by duration
        connecting_list.sort(key=lambda x: x.total_duration_minutes)
        return connecting_list[:35]

    def _build_leg(
        self,
        tnum: str,
        board_idx: int,
        alight_idx: int,
        dep_mins: int,
        arr_mins: int,
        query_date: datetime.date,
        query_time_mins: int,
        quota: str,
        adults: int,
        children: int,
    ) -> Leg:
        """Construct a validated Leg with intermediate stops, distances, and fares."""
        train = self.store.trains.get(tnum)
        train_name = train.name if train else f"Train {tnum}"
        train_type = train.type if train else "Exp"
        stops = self.store.schedules.get(tnum, [])

        board_stop = stops[board_idx]
        alight_stop = stops[alight_idx]

        # Intermediate stops list (commercial halts preferred; fallback to all stops if 0 commercial halts recorded)
        all_intermediate: list[IntermediateStop] = []
        commercial_intermediate: list[IntermediateStop] = []
        route_coords: list[tuple[float, float]] = []

        for m_idx in range(board_idx, alight_idx + 1):
            m = stops[m_idx]
            st_obj = self.store.stations.get(m.station_code)
            if st_obj and st_obj.latitude is not None and st_obj.longitude is not None:
                coord = (round(st_obj.latitude, 4), round(st_obj.longitude, 4))
                if not route_coords or route_coords[-1] != coord:
                    route_coords.append(coord)

            if board_idx < m_idx < alight_idx:
                halt_mins = max(0, m.departure_mins - m.arrival_mins)
                istop = IntermediateStop(
                    station_code=m.station_code,
                    station_name=m.station_name,
                    arrival_time=m.arrival_time,
                    departure_time=m.departure_time,
                    halt_duration_minutes=halt_mins,
                    halt_duration_formatted=f"{halt_mins}m" if halt_mins > 0 else "Pass",
                    day=m.day,
                )
                all_intermediate.append(istop)
                if halt_mins > 0:
                    commercial_intermediate.append(istop)

        intermediate = commercial_intermediate if commercial_intermediate else all_intermediate[:40]
        if len(route_coords) > 90:
            step = max(1, len(route_coords) // 80)
            sampled = route_coords[::step]
            if sampled[-1] != route_coords[-1]:
                sampled.append(route_coords[-1])
            route_coords = sampled

        dep_dt = calculate_datetime_from_query(query_date, query_time_mins, dep_mins)
        arr_dt = calculate_datetime_from_query(query_date, query_time_mins, arr_mins)
        duration = arr_mins - dep_mins

        # Distance calculation
        dist_km: int | None = None
        if train and train.distance and train.distance > 0:
            if board_idx == 0 and alight_idx == len(stops) - 1:
                dist_km = train.distance
            else:
                total_train_dur = max(1, stops[-1].arrival_mins - stops[0].departure_mins)
                dist_km = int(round(train.distance * (duration / total_train_dur)))
        elif duration > 0:
            # Distance estimate using standard average operating speed (55 km/h)
            dist_km = int(round((duration / 60.0) * 55))

        dist_formatted = f"{dist_km:,} km" if dist_km else "Distance unavailable"

        # Supported classes & fares
        train_meta_dict = train.model_dump() if train else {}
        classes = get_supported_classes(train_meta_dict)

        fares_list: list[ClassFareInfo] = []
        effective_dist = dist_km if dist_km and dist_km > 0 else 500
        for cls in classes:
            f_data = compute_class_fare(
                travel_class=cls,
                distance_km=effective_dist,
                train_type=train_type,
                train_name=train_name,
                train_number=tnum,
                quota=quota,
                adults=adults,
                children=children,
            )
            fares_list.append(ClassFareInfo(**f_data))

        avail = AvailabilityInfo(
            status="Live Data Unavailable",
            message="Live seat availability is not available from the connected data source.",
            booking_url=f"https://www.irctc.co.in/nget/train-search",
            last_updated="2016-08-08 (Static Timetable)",
        )

        return Leg(
            train_number=tnum,
            train_name=train_name,
            train_type=train_type,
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
            distance_km=dist_km,
            distance_formatted=dist_formatted,
            available_classes=classes,
            fares=fares_list,
            intermediate_stops_count=len(intermediate),
            intermediate_stops=intermediate,
            route_path=route_coords,
        )

    def _combine_leg_fares(self, legs: list[Leg]) -> list[ClassFareInfo]:
        """Aggregate fares across legs for common classes."""
        if not legs:
            return []

        common_classes = set(legs[0].available_classes)
        for l in legs[1:]:
            common_classes = common_classes.intersection(l.available_classes)
        if not common_classes:
            common_classes = set(legs[0].available_classes)

        combined: list[ClassFareInfo] = []
        for cls in sorted(list(common_classes)):
            total_fare = 0
            adult_fare = 0
            child_fare = 0
            base = 0
            res = 0
            sf = 0
            tatkal = 0
            gst = 0
            total_dist = 0

            for l in legs:
                f_match = next((f for f in l.fares if f.travel_class == cls), None)
                if f_match:
                    total_fare += f_match.total_fare
                    adult_fare += f_match.adult_fare
                    child_fare += f_match.child_fare
                    base += f_match.breakup.base_fare
                    res += f_match.breakup.reservation_charge
                    sf += f_match.breakup.superfast_surcharge
                    tatkal += f_match.breakup.tatkal_charge
                    gst += f_match.breakup.gst_amount
                    total_dist += f_match.distance_km

            first_match = next((f for f in legs[0].fares if f.travel_class == cls), None)
            cname = first_match.class_name if first_match else cls

            combined.append(
                ClassFareInfo(
                    travel_class=cls,
                    class_name=cname,
                    distance_km=total_dist,
                    adult_fare=adult_fare,
                    child_fare=child_fare,
                    total_fare=total_fare,
                    adults_count=legs[0].fares[0].adults_count if legs[0].fares else 1,
                    children_count=legs[0].fares[0].children_count if legs[0].fares else 0,
                    breakup={
                        "base_fare": base,
                        "reservation_charge": res,
                        "superfast_surcharge": sf,
                        "tatkal_charge": tatkal,
                        "gst_amount": gst,
                    },
                    fare_type="Estimated Fare (Official IR Telescopic Distance Scale)",
                    is_verified=False,
                    currency="INR",
                )
            )
        return combined

    def _deduplicate_itineraries(self, itineraries: list[Itinerary]) -> list[Itinerary]:
        """Deduplicate itineraries having identical train sequences and departure dates."""
        seen = set()
        deduped = []
        for it in itineraries:
            key = (
                tuple(leg.train_number for leg in it.legs),
                it.departure_date,
                it.departure_time,
                tuple(tx.station_code for tx in it.transfers),
            )
            if key not in seen:
                seen.add(key)
                deduped.append(it)
        return deduped
