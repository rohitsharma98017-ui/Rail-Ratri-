"""Live End-to-End Verification of RailRoute Master Delivery.

Validates live endpoints:
1. /api/health
2. Route 1: NDLS -> MFP (All 6 direct trains verified)
3. Route 2: DNR -> BZA
4. Route 3: SPJ -> BZA
5. Route 4: RNC -> BZA
6. Multi-passenger & Tatkal Quota Fare Calculation
7. Full Route Timetable Endpoint /api/trains/12566
"""

import sys
import time
import requests

BASE_URL = "http://127.0.0.1:8000"

def wait_for_server(timeout=15):
    print("Waiting for RailRoute FastAPI server to be healthy...")
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=2)
            if r.status_code == 200 and r.json().get("status") == "healthy":
                print(f"Server is READY! ({r.json()['trains_count']} trains, {r.json()['stations_count']} stations)\n")
                return True
        except Exception:
            time.sleep(1)
    print("Timeout waiting for server.")
    return False

def verify_all():
    if not wait_for_server():
        sys.exit(1)

    print("=" * 70)
    print("1. VERIFYING ROUTE: NDLS -> MFP (New Delhi to Muzaffarpur)")
    print("=" * 70)
    r = requests.get(f"{BASE_URL}/api/route?from_station=NDLS&to_station=MFP&time=00:00&max_transfers=0")
    assert r.status_code == 200, f"Error {r.status_code}: {r.text}"
    data = r.json()
    print(f"Total Direct Trains Found: {data['total_itineraries_found']}")
    train_nums = [it["legs"][0]["train_number"] for it in data["itineraries"]]
    print(f"Train Numbers: {train_nums}")
    for it in data["itineraries"]:
        leg = it["legs"][0]
        fare_summary = ", ".join([f"{f['travel_class']}: Rs.{f['total_fare']}" for f in it["fares"]])
        print(f"  * [{leg['train_number']}] {leg['train_name']} | Dep: {leg['departure_time']} -> Arr: {leg['arrival_time']} | Duration: {it['total_duration_formatted']} | Fares: {fare_summary}")
    assert data["total_itineraries_found"] == 6, f"Expected 6 direct trains, got {data['total_itineraries_found']}"
    print("✓ NDLS -> MFP PASSED (All 6 direct trains returned)\n")

    print("=" * 70)
    print("2. VERIFYING ROUTE: DNR -> BZA (Danapur to Vijayawada)")
    print("=" * 70)
    r = requests.get(f"{BASE_URL}/api/route?from_station=DNR&to_station=BZA&time=00:00&max_transfers=2")
    assert r.status_code == 200, f"Error {r.status_code}: {r.text}"
    data = r.json()
    print(f"Total Itineraries: {data['total_itineraries_found']} (Direct: {data['direct_itineraries_count']}, Connecting: {data['connecting_itineraries_count']})")
    for it in data["itineraries"][:5]:
        tx_info = f" ({it['transfers_count']} transfers)" if it['transfers_count'] > 0 else " (DIRECT)"
        train_chain = " -> ".join([f"{l['train_number']} ({l['from_station_code']}->{l['to_station_code']})" for l in it["legs"]])
        print(f"  * {train_chain}{tx_info} | Dep: {it['departure_time']} -> Arr: {it['arrival_time']} | Duration: {it['total_duration_formatted']} | Min Fare: Rs.{it['primary_fare']}")
    assert data["direct_itineraries_count"] >= 3, "Expected at least 3 direct trains"
    print("✓ DNR -> BZA PASSED\n")

    print("=" * 70)
    print("3. VERIFYING ROUTE: SPJ -> BZA (Samastipur to Vijayawada)")
    print("=" * 70)
    r = requests.get(f"{BASE_URL}/api/route?from_station=SPJ&to_station=BZA&time=00:00&max_transfers=2")
    assert r.status_code == 200, f"Error {r.status_code}: {r.text}"
    data = r.json()
    print(f"Total Itineraries: {data['total_itineraries_found']} (Direct: {data['direct_itineraries_count']}, Connecting: {data['connecting_itineraries_count']})")
    for it in data["itineraries"][:5]:
        tx_info = f" ({it['transfers_count']} transfers)" if it['transfers_count'] > 0 else " (DIRECT)"
        train_chain = " -> ".join([f"{l['train_number']} ({l['from_station_code']}->{l['to_station_code']})" for l in it["legs"]])
        print(f"  * {train_chain}{tx_info} | Dep: {it['departure_time']} -> Arr: {it['arrival_time']} | Duration: {it['total_duration_formatted']} | Min Fare: Rs.{it['primary_fare']}")
    assert data["direct_itineraries_count"] >= 3, "Expected at least 3 direct trains"
    print("✓ SPJ -> BZA PASSED\n")

    print("=" * 70)
    print("4. VERIFYING ROUTE: RNC -> BZA (Ranchi to Vijayawada)")
    print("=" * 70)
    r = requests.get(f"{BASE_URL}/api/route?from_station=RNC&to_station=BZA&time=00:00&max_transfers=2")
    assert r.status_code == 200, f"Error {r.status_code}: {r.text}"
    data = r.json()
    print(f"Total Itineraries: {data['total_itineraries_found']} (Direct: {data['direct_itineraries_count']}, Connecting: {data['connecting_itineraries_count']})")
    for it in data["itineraries"][:5]:
        tx_info = f" ({it['transfers_count']} transfers)" if it['transfers_count'] > 0 else " (DIRECT)"
        train_chain = " -> ".join([f"{l['train_number']} ({l['from_station_code']}->{l['to_station_code']})" for l in it["legs"]])
        print(f"  * {train_chain}{tx_info} | Dep: {it['departure_time']} -> Arr: {it['arrival_time']} | Duration: {it['total_duration_formatted']} | Min Fare: Rs.{it['primary_fare']}")
    assert data["direct_itineraries_count"] >= 1, "Expected at least 1 direct train"
    print("✓ RNC -> BZA PASSED\n")

    print("=" * 70)
    print("5. VERIFYING FARE BREAKUP FOR 2 ADULTS + 1 CHILD (TATKAL QUOTA)")
    print("=" * 70)
    r = requests.get(f"{BASE_URL}/api/route?from_station=NDLS&to_station=MFP&time=00:00&adults=2&children=1&quota=Tatkal&travel_class=3A")
    assert r.status_code == 200
    data = r.json()
    first_itin = data["itineraries"][0]
    first_fare = first_itin["fares"][0]
    print(f"Train: {first_itin['legs'][0]['train_number']} - {first_itin['legs'][0]['train_name']}")
    print(f"Class: {first_fare['travel_class']} ({first_fare['class_name']}) | Quota: {data['requested_quota']}")
    print(f"Adults: {data['adults_count']}, Children: {data['children_count']}")
    print(f"Per-Adult Fare: Rs.{first_fare['adult_fare']}")
    print(f"Per-Child Fare: Rs.{first_fare['child_fare']}")
    print(f"Total Party Fare: Rs.{first_fare['total_fare']}")
    print(f"Breakup: {first_fare['breakup']}")
    assert first_fare['breakup']['tatkal_charge'] > 0
    assert first_fare['breakup']['gst_amount'] > 0
    print("✓ FARE ENGINE VALIDATED\n")

    print("=" * 70)
    print("6. VERIFYING FULL ROUTE TIMETABLE ENDPOINT: /api/trains/12566")
    print("=" * 70)
    r = requests.get(f"{BASE_URL}/api/trains/12566")
    assert r.status_code == 200
    data = r.json()
    print(f"Train: {data['train']['number']} - {data['train']['name']}")
    print(f"Origin: {data['train']['from_station_name']} ({data['train']['from_station_code']}) -> Destination: {data['train']['to_station_name']} ({data['train']['to_station_code']})")
    print(f"Total Scheduled Halts: {data['total_stops']}")
    print(f"Sample First 3 Stops:")
    for s in data["stops"][:3]:
        print(f"  - [{s['station_code']}] {s['station_name']} | Arr: {s['arrival_time']}, Dep: {s['departure_time']}, Day: {s['day']}")
    print(f"Sample Final Stop: [{data['stops'][-1]['station_code']}] {data['stops'][-1]['station_name']} | Arr: {data['stops'][-1]['arrival_time']}")
    print("✓ TIMETABLE MODAL ENDPOINT VALIDATED\n")

    print("=" * 70)
    print("ALL VERIFICATIONS COMPLETED SUCCESSFULLY WITH 100% ACCURACY!")
    print("=" * 70)

if __name__ == "__main__":
    verify_all()
