"""In-memory Timetable Store and Search Indexes.

Provides:
- Station lookup by code
- Autocomplete search with ranking
- Train lookup by number
- Station-to-trains reverse index
- Fast trip stop lookups for RAPTOR and Dijkstra routing
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.core.loader import clean_schedules, clean_stations, clean_trains, load_raw_dataset
from backend.app.models.schedule import TrainStop
from backend.app.models.station import Station, StationSearchResult
from backend.app.models.train import Train


class TimetableStore:
    """Singleton-style in-memory container for the parsed railway timetable."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or (Path(__file__).resolve().parent.parent.parent.parent / "data")
        self.stations: dict[str, Station] = {}
        self.trains: dict[str, Train] = {}
        self.schedules: dict[str, list[TrainStop]] = {}

        # Reverse index: station_code -> list of (train_number, stop_index)
        self.station_to_train_stops: dict[str, list[tuple[str, int]]] = {}

        # Autocomplete search tokens
        self._search_index: list[tuple[str, str, str]] = []  # (code, name_lower, label)

        self._loaded = False

    def load(self) -> None:
        """Load and index the complete dataset."""
        if self._loaded:
            return

        stations_data, trains_data, schedules_data = load_raw_dataset(self.data_dir)
        self.stations = clean_stations(stations_data)
        self.trains = clean_trains(trains_data)
        self.schedules = clean_schedules(schedules_data, self.stations, self.trains)

        # Build reverse index for fast route scanning
        self.station_to_train_stops = {code: [] for code in self.stations}
        for tnum, stops in self.schedules.items():
            for idx, stop in enumerate(stops):
                st_code = stop.station_code
                if st_code not in self.station_to_train_stops:
                    self.station_to_train_stops[st_code] = []
                self.station_to_train_stops[st_code].append((tnum, idx))

        # Build search index for autocomplete
        self._search_index.clear()
        for code, st in self.stations.items():
            label = f"{st.name} ({code})"
            self._search_index.append((code, st.name.lower(), label))

        self._loaded = True

    def search_stations(self, query: str, limit: int = 15) -> list[StationSearchResult]:
        """Search stations by code, full name, or partial name with relevance ranking.

        Matches:
        - Exact code match (rank 1)
        - Code prefix (rank 2)
        - Name starts with (rank 3)
        - Name word starts with (rank 4)
        - Substring match (rank 5)
        """
        q = query.strip().lower()
        if not q:
            # Return prominent major junctions
            default_codes = ["NDLS", "HWH", "BZA", "MAS", "CSMT", "DNR", "PNBE", "SBC", "SPJ", "RNC"]
            results: list[StationSearchResult] = []
            for c in default_codes:
                if c in self.stations:
                    st = self.stations[c]
                    results.append(
                        StationSearchResult(
                            code=st.code,
                            name=st.name,
                            state=st.state,
                            zone=st.zone,
                            latitude=st.latitude,
                            longitude=st.longitude,
                            label=f"{st.name} ({st.code})",
                        )
                    )
            return results

        q_upper = q.upper()
        ranked_matches: list[tuple[int, Station]] = []

        for code, name_lower, _ in self._search_index:
            st = self.stations[code]
            if code == q_upper:
                ranked_matches.append((1, st))
            elif code.startswith(q_upper):
                ranked_matches.append((2, st))
            elif name_lower.startswith(q):
                ranked_matches.append((3, st))
            elif any(word.startswith(q) for word in name_lower.split()):
                ranked_matches.append((4, st))
            elif q in name_lower or q_upper in code:
                ranked_matches.append((5, st))

        ranked_matches.sort(key=lambda x: (x[0], x[1].name))

        output: list[StationSearchResult] = []
        for _, st in ranked_matches[:limit]:
            output.append(
                StationSearchResult(
                    code=st.code,
                    name=st.name,
                    state=st.state,
                    zone=st.zone,
                    latitude=st.latitude,
                    longitude=st.longitude,
                    label=f"{st.name} ({st.code})",
                )
            )
        return output

    def get_station(self, code: str) -> Station | None:
        return self.stations.get(code.strip().upper())

    def get_train(self, number: str) -> Train | None:
        return self.trains.get(number.strip())

    def get_schedule(self, number: str) -> list[TrainStop] | None:
        return self.schedules.get(number.strip())


# Global singleton instance
timetable_store = TimetableStore()
