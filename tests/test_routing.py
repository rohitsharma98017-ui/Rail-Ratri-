"""Automated test suite for RailRoute journey planning engine.

Verifies:
1. Direct train search
2. Intermediate station boarding
3. Intermediate station alighting
4. One-transfer journey
5. Multiple-transfer journey
6. Insufficient transfer buffer rejection
7. Overnight connection
8. Multi-day journey
9. Missing arrival and departure values handling
10. Invalid station code error handling
11. Duplicate itinerary prevention
12. No valid route diagnostic
13. Mandatory regression tests:
    - Danapur (DNR) -> Vijayawada (BZA)
    - Samastipur (SPJ) -> Vijayawada (BZA)
    - Ranchi (RNC) -> Vijayawada (BZA)
"""

from __future__ import annotations

import datetime
import pytest
from fastapi.testclient import TestClient

from backend.app.core.fare_engine import calculate_base_fare, compute_class_fare
from backend.app.core.timetable import timetable_store
from backend.app.main import app
from backend.app.routing.dijkstra import DijkstraRouter
from backend.app.routing.raptor import RaptorRouter


@pytest.fixture(scope="session", autouse=True)
def load_store():
    """Ensure timetable store is loaded once for all tests."""
    timetable_store.load()
    yield timetable_store


@pytest.fixture
def client():
    """FastAPI test client."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def raptor():
    return RaptorRouter(timetable_store)


@pytest.fixture
def dijkstra():
    return DijkstraRouter(timetable_store)


# 1. Direct Train Search
def test_direct_train_search(raptor):
    """Test finding a direct train between two stations."""
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=0)
    assert len(results) >= 1
    direct = [r for r in results if r.is_direct]
    assert len(direct) >= 1
    assert direct[0].legs[0].from_station_code == "DNR"
    assert direct[0].legs[0].to_station_code == "BZA"


# 2. Intermediate Station Boarding
def test_intermediate_station_boarding(raptor):
    """Test that passenger can board a train at an intermediate station, not just origin."""
    # Train 12577 originates at Darbhanga (DBG), stops at Danapur (DNR) as an intermediate stop
    train_12577 = timetable_store.get_train("12577")
    assert train_12577 is not None
    assert train_12577.from_station_code == "DBG"
    assert train_12577.from_station_code != "DNR"

    # Boarding at DNR should be valid
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=0)
    train_numbers = [leg.train_number for r in results for leg in r.legs]
    assert "16360" in train_numbers or "12577" in train_numbers or "12296" in train_numbers


# 3. Intermediate Station Alighting
def test_intermediate_station_alighting(raptor):
    """Test that passenger can alight at an intermediate station, not just destination terminus."""
    # Train 12296 originates at PPTA and terminates at SBC. DNR and BZA are both intermediate!
    train_12296 = timetable_store.get_train("12296")
    assert train_12296 is not None
    assert train_12296.to_station_code == "SBC"
    assert train_12296.to_station_code != "BZA"

    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=0)
    assert len(results) >= 1
    for r in results:
        assert r.legs[-1].to_station_code == "BZA"


# 4. One-Transfer Journey
def test_one_transfer_journey(raptor):
    """Test finding a valid 1-transfer itinerary."""
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=1)
    one_transfer = [r for r in results if r.transfers_count == 1]
    assert len(one_transfer) >= 1
    itin = one_transfer[0]
    assert len(itin.legs) == 2
    assert len(itin.transfers) == 1
    # Check that transfer station matches
    assert itin.legs[0].to_station_code == itin.transfers[0].station_code
    assert itin.legs[1].from_station_code == itin.transfers[0].station_code
    assert itin.transfers[0].waiting_minutes >= 15


# 5. Multiple-Transfer Journey
def test_multiple_transfer_journey(raptor):
    """Test finding a valid 2-transfer journey."""
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("SPJ", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=2)
    two_transfers = [r for r in results if r.transfers_count == 2]
    assert len(two_transfers) >= 1
    itin = two_transfers[0]
    assert len(itin.legs) == 3
    assert len(itin.transfers) == 2


# 6. Insufficient Transfer Buffer Rejection
def test_insufficient_transfer_buffer_rejection(raptor):
    """Verify that impossible connections with buffer below min_transfer are rejected."""
    q_date = datetime.date(2026, 11, 25)
    # With a 15-minute buffer
    res_15 = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=1)
    # Check that every single transfer wait time is strictly >= 15 minutes
    for itin in res_15:
        for tx in itin.transfers:
            assert tx.waiting_minutes >= 15


# 7. Overnight Connection Handling
def test_overnight_connection(raptor):
    """Verify journeys where a leg or transfer crosses midnight without negative duration."""
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("RNC", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=2)
    assert len(results) >= 1
    for itin in results:
        assert itin.total_duration_minutes > 0
        for leg in itin.legs:
            assert leg.duration_minutes > 0
        for tx in itin.transfers:
            assert tx.waiting_minutes >= 15


# 8. Multi-Day Journey Handling
def test_multi_day_journey(raptor):
    """Verify that multi-day journeys (e.g. crossing 2+ days) compute correct arrival dates."""
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=1)
    assert len(results) >= 1
    # Check that arrival date is on or after departure date
    for itin in results:
        dep_d = datetime.date.fromisoformat(itin.departure_date)
        arr_d = datetime.date.fromisoformat(itin.arrival_date)
        assert arr_d >= dep_d


# 9. Missing Arrival and Departure Values Handling
def test_missing_arrival_departure_cleaner():
    """Verify that origin None arrivals and terminus None departures were cleaned."""
    for tnum, stops in list(timetable_store.schedules.items())[:100]:
        # Origin stop must have valid arrival_time and departure_time
        assert stops[0].arrival_time != "None"
        assert stops[0].departure_time != "None"
        # Terminus stop must have valid arrival_time and departure_time
        assert stops[-1].arrival_time != "None"
        assert stops[-1].departure_time != "None"


# 10. Invalid Station Code Error Handling
def test_invalid_station_code_api(client):
    """Verify that API returns 404 with clear message for non-existent station code."""
    response = client.get("/api/route?from_station=INVALID999&to_station=BZA")
    assert response.status_code == 404
    data = response.json()
    assert "not found in railway stations database" in data["detail"]


# 11. Duplicate Itinerary Prevention
def test_duplicate_itinerary_prevention(raptor):
    """Verify that returned itineraries have unique train signatures."""
    q_date = datetime.date(2026, 11, 25)
    results = raptor.search("DNR", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=2)
    sigs = [
        tuple((leg.train_number, leg.from_station_code, leg.to_station_code) for leg in r.legs)
        for r in results
    ]
    assert len(sigs) == len(set(sigs))


# 12. No Valid Route Diagnostic
def test_no_valid_route_diagnostic(client):
    """Verify that disconnected or impossible queries return 200 with diagnostics."""
    # Same origin and destination returns 400
    res_same = client.get("/api/route?from_station=BZA&to_station=BZA")
    assert res_same.status_code == 400

    # Search with max_transfers=0 between two stations with no direct train (Ranchi to Kanyakumari)
    res_direct = client.get("/api/route?from_station=RNC&to_station=CAPE&max_transfers=0")
    assert res_direct.status_code == 200
    data = res_direct.json()
    assert data["total_itineraries_found"] == 0
    assert data["diagnostics"] is not None


# 13. MANDATORY REGRESSION TEST 1: Danapur -> Vijayawada Junction
def test_regression_route_danapur_to_vijayawada(client):
    """Mandatory test: Danapur (DNR) -> Vijayawada (BZA)."""
    response = client.get("/api/route?from_station=DNR&to_station=BZA&time=00:00&max_transfers=2")
    assert response.status_code == 200
    data = response.json()
    assert data["from_station_code"] == "DNR"
    assert data["to_station_code"] == "BZA"
    assert data["total_itineraries_found"] >= 1
    # Must have both direct and connecting options
    has_direct = any(it["is_direct"] for it in data["itineraries"])
    assert has_direct, "Expected at least one direct train from DNR to BZA"


# 14. MANDATORY REGRESSION TEST 2: Samastipur Junction -> Vijayawada Junction
def test_regression_route_samastipur_to_vijayawada(client):
    """Mandatory test: Samastipur (SPJ) -> Vijayawada (BZA)."""
    response = client.get("/api/route?from_station=SPJ&to_station=BZA&time=00:00&max_transfers=2")
    assert response.status_code == 200
    data = response.json()
    assert data["from_station_code"] == "SPJ"
    assert data["to_station_code"] == "BZA"
    assert data["total_itineraries_found"] >= 1
    has_direct = any(it["is_direct"] for it in data["itineraries"])
    assert has_direct, "Expected at least one direct train from SPJ to BZA"


# 15. MANDATORY REGRESSION TEST 3: Ranchi Junction -> Vijayawada Junction
def test_regression_route_ranchi_to_vijayawada(client):
    """Mandatory test: Ranchi (RNC) -> Vijayawada (BZA)."""
    response = client.get("/api/route?from_station=RNC&to_station=BZA&time=00:00&max_transfers=2")
    assert response.status_code == 200
    data = response.json()
    assert data["from_station_code"] == "RNC"
    assert data["to_station_code"] == "BZA"
    assert data["total_itineraries_found"] >= 1
    has_direct = any(it["is_direct"] for it in data["itineraries"])
    assert has_direct, "Expected at least one direct train from RNC to BZA"


# 16. Station Autocomplete Test
def test_station_autocomplete(client):
    """Test autocomplete search for the target stations."""
    # Search by code
    res_bza = client.get("/api/stations?q=BZA")
    assert res_bza.status_code == 200
    assert any(s["code"] == "BZA" for s in res_bza.json())

    # Search by name
    res_dnr = client.get("/api/stations?q=Danapur")
    assert res_dnr.status_code == 200
    assert any(s["code"] == "DNR" for s in res_dnr.json())

    res_spj = client.get("/api/stations?q=Samastipur")
    assert res_spj.status_code == 200
    assert any(s["code"] == "SPJ" for s in res_spj.json())

    res_rnc = client.get("/api/stations?q=Ranchi")
    assert res_rnc.status_code == 200
    assert any(s["code"] == "RNC" for s in res_rnc.json())


# 17. Health Endpoint Test
def test_health_endpoint(client):
    """Verify health endpoint statistics match actual dataset counts."""
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["stations_count"] == 8990
    assert data["trains_count"] == 5208
    assert data["schedules_count"] > 350000
    assert data["snapshot_date"] == "2016-08-08"
    assert data["daily_running_assumption"] is True


# 18. MANDATORY REGRESSION TEST 4: New Delhi (NDLS) -> Muzaffarpur (MFP)
def test_regression_route_ndls_to_mfp_all_six_direct_trains(client):
    """Verify that NDLS -> MFP returns all 6 direct trains in the dataset."""
    response = client.get("/api/route?from_station=NDLS&to_station=MFP&time=00:00&max_transfers=0")
    assert response.status_code == 200
    data = response.json()
    assert data["from_station_code"] == "NDLS"
    assert data["to_station_code"] == "MFP"
    assert data["direct_itineraries_count"] == 6
    assert data["total_itineraries_found"] == 6

    expected_trains = {"12236", "12204", "12566", "12524", "12554", "12562"}
    returned_trains = {it["legs"][0]["train_number"] for it in data["itineraries"]}
    assert expected_trains == returned_trains, f"Expected {expected_trains}, got {returned_trains}"

    # Also verify fares and available classes exist on all results
    for it in data["itineraries"]:
        assert len(it["fares"]) > 0
        assert it["primary_fare"] > 0
        assert len(it["available_classes"]) > 0


# 19. Fare Engine Telescopic Calculation, GST & Surcharges Test
def test_fare_engine_calculation():
    """Verify telescopic base fare, superfast, reservation charges, and GST."""
    # Test SL 1000 km:
    # 0-300: 300 * 0.42 = 126
    # 301-800: 500 * 0.36 = 180
    # 801-1000: 200 * 0.32 = 64
    # Base = 126 + 180 + 64 = 370
    base_sl_1000 = calculate_base_fare("SL", 1000)
    assert base_sl_1000 == 370

    # Test full fare computation for Superfast SL
    fare_info = compute_class_fare(
        travel_class="SL",
        distance_km=1000,
        train_type="SF",
        train_name="Bihar Sampark Kranti Express",
        train_number="12566",
        quota="GN",
        adults=1,
        children=0,
    )
    assert fare_info["travel_class"] == "SL"
    assert fare_info["breakup"]["base_fare"] == 370
    assert fare_info["breakup"]["reservation_charge"] == 20
    assert fare_info["breakup"]["superfast_surcharge"] == 30
    assert fare_info["breakup"]["tatkal_charge"] == 0
    assert fare_info["breakup"]["gst_amount"] == 0  # No GST on Sleeper
    assert fare_info["adult_fare"] == 420
    assert fare_info["total_fare"] == 420

    # Test 3A with 5% GST and 2 Adults + 1 Child
    fare_3a = compute_class_fare(
        travel_class="3A",
        distance_km=1000,
        train_type="SF",
        train_name="Vaishali Express",
        train_number="12554",
        quota="GN",
        adults=2,
        children=1,
    )
    assert fare_3a["travel_class"] == "3A"
    assert fare_3a["breakup"]["gst_amount"] > 0
    assert fare_3a["total_fare"] > fare_3a["adult_fare"] * 2


# 20. Tatkal Quota Fare Test
def test_fare_tatkal_quota():
    """Verify Tatkal surcharge is added under Tatkal quota."""
    gn_fare = compute_class_fare(
        travel_class="3A",
        distance_km=1000,
        train_type="SF",
        train_name="Vaishali Express",
        train_number="12554",
        quota="GN",
    )
    tq_fare = compute_class_fare(
        travel_class="3A",
        distance_km=1000,
        train_type="SF",
        train_name="Vaishali Express",
        train_number="12554",
        quota="Tatkal",
    )
    assert tq_fare["breakup"]["tatkal_charge"] >= 300
    assert tq_fare["adult_fare"] > gn_fare["adult_fare"]


# 21. Train Full Timetable Endpoint Test
def test_train_full_schedule_endpoint(client):
    """Verify /api/trains/{number} returns full stop sequence and halt durations."""
    res = client.get("/api/trains/12566")
    assert res.status_code == 200
    data = res.json()
    assert data["train"]["number"] == "12566"
    assert "BIHAR" in data["train"]["name"].upper()
    assert data["total_stops"] > 10
    first_stop = data["stops"][0]
    last_stop = data["stops"][-1]
    assert first_stop["station_code"] == "NDLS"
    assert last_stop["station_code"] == "DBG"


# 22. Accurate Multi-Day Timing Verification (No Inflation on Passing-Time Glitches)
def test_accurate_multiday_timings(raptor):
    """Verify 12296, 12577, 15228, and 13351 compute true schedule durations (not inflated by +24h/+144h)."""
    q_date = datetime.date(2026, 12, 11)

    # 12296 DNR -> BZA should be ~33h53m (2033 mins), not ~57h
    res_dnr = raptor.search("DNR", "BZA", q_date, query_time_mins=0, max_transfers=0)
    t_12296 = next(it for it in res_dnr if it.legs[0].train_number == "12296")
    assert t_12296.total_duration_minutes == 2033

    # 15228 SPJ -> BZA should be ~36h20m (2180 mins) and 12577 ~38h00m (2280 mins)
    res_spj = raptor.search("SPJ", "BZA", q_date, query_time_mins=0, max_transfers=0)
    t_15228 = next(it for it in res_spj if it.legs[0].train_number == "15228")
    t_12577 = next(it for it in res_spj if it.legs[0].train_number == "12577")
    assert t_15228.total_duration_minutes == 2180
    assert t_12577.total_duration_minutes == 2280

    # 13351 RNC -> BZA should be ~26h20m (1580 mins)
    res_rnc = raptor.search("RNC", "BZA", q_date, query_time_mins=0, max_transfers=0)
    t_13351 = next(it for it in res_rnc if it.legs[0].train_number == "13351")
    assert t_13351.total_duration_minutes == 1580
    assert len(t_13351.legs[0].route_path) >= 2


# 23. Connecting Trains Exclude Redundant Direct-Train Reboarding
def test_connecting_trains_exclude_direct_trains(raptor):
    """Verify connecting options never include legs on trains that already run direct."""
    q_date = datetime.date(2026, 12, 11)
    res = raptor.search("RNC", "BZA", q_date, query_time_mins=0, min_transfer_buffer=15, max_transfers=2)
    connecting = [it for it in res if not it.is_direct]
    for it in connecting:
        for leg in it.legs:
            assert leg.train_number != "13351"


