import urllib.request
import json

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'RailRoute-Tester'})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode('utf-8'))

print("--- Health Check ---")
health = get('http://127.0.0.1:8000/api/health')
print(json.dumps(health, indent=2))

routes = [
    ('DNR', 'BZA', 'Danapur -> Vijayawada'),
    ('SPJ', 'BZA', 'Samastipur -> Vijayawada'),
    ('RNC', 'BZA', 'Ranchi -> Vijayawada')
]

for src, dst, label in routes:
    print('\n' + '='*75)
    print(f"ROUTE SEARCH: {label} ({src} -> {dst})")
    print('='*75)
    res = get(f"http://127.0.0.1:8000/api/route?from_station={src}&to_station={dst}&time=00:00&max_transfers=2")
    tot = res['total_itineraries_found']
    dir_cnt = res['direct_itineraries_count']
    con_cnt = res['connecting_itineraries_count']
    print(f"Total Itineraries: {tot} (Direct: {dir_cnt}, Connecting: {con_cnt})")
    for i, it in enumerate(res['itineraries']):
        print(f"\n  [Itinerary {i+1}] {it['from_station_name']} ({it['from_station_code']}) -> {it['to_station_name']} ({it['to_station_code']})")
        print(f"    Departure: {it['departure_date']} {it['departure_time']} | Arrival: {it['arrival_date']} {it['arrival_time']} | Duration: {it['total_duration_formatted']} | Transfers: {it['transfers_count']}")
        for leg_idx, leg in enumerate(it['legs']):
            print(f"      Leg {leg_idx+1}: Train {leg['train_number']} - {leg['train_name']}")
            print(f"        Board: {leg['from_station_name']} ({leg['from_station_code']}) at {leg['departure_date']} {leg['departure_time']}")
            print(f"        Alight: {leg['to_station_name']} ({leg['to_station_code']}) at {leg['arrival_date']} {leg['arrival_time']}")
            print(f"        Leg Duration: {leg['duration_formatted']} | Intermediate Stops: {leg['intermediate_stops_count']}")
        for tx in it['transfers']:
            print(f"      * Transfer at {tx['station_name']} ({tx['station_code']}): Buffer / Wait = {tx['waiting_formatted']}")
