import json
from collections import defaultdict

with open('data/schedules.json', encoding='utf-8') as f:
    schedules = json.load(f)

train_stops = defaultdict(list)
for s in schedules:
    train_stops[s['train_number']].append(s)

# Convert HH:MM:SS and day to absolute minutes from Day 1 00:00:00
def to_abs_mins(time_str, day):
    if not time_str or time_str == 'None':
        return None
    day = day if day is not None else 1
    h, m, s = [int(x) for x in time_str.split(':')]
    return (day - 1) * 1440 + h * 60 + m

# Pre-parse train stop sequences with absolute times
parsed_trains = {}
for tnum, stops in train_stops.items():
    cleaned = []
    current_day = 1
    prev_dep_mins = None
    for stop in stops:
        arr = stop.get('arrival')
        dep = stop.get('departure')
        raw_day = stop.get('day')
        if arr == 'None' and dep == 'None':
            continue
        
        # If day is given, use it, but fix dep < arr rollover
        day = raw_day if isinstance(raw_day, int) and raw_day >= 1 else current_day
        arr_mins = to_abs_mins(arr, day)
        dep_mins = to_abs_mins(dep, day)

        if arr_mins is not None and dep_mins is not None and dep_mins < arr_mins:
            # Midnight rollover at same station
            dep_mins += 1440
        
        if arr_mins is None and dep_mins is not None:
            arr_mins = dep_mins
        elif dep_mins is None and arr_mins is not None:
            dep_mins = arr_mins

        cleaned.append({
            'code': stop['station_code'],
            'name': stop['station_name'],
            'arr': arr_mins,
            'dep': dep_mins,
            'raw_arr': arr,
            'raw_dep': dep,
            'day': day
        })
    if cleaned:
        parsed_trains[tnum] = {
            'name': stops[0].get('train_name'),
            'stops': cleaned
        }

print(f"Parsed {len(parsed_trains)} active trains with valid schedules.")

# Let's search 1-transfer connecting routes from Danapur (DNR) to Vijayawada (BZA)
# Transfer buffer: 15 to 360 mins (6 hours max wait)
def search_1_transfer(src, dst, max_results=5):
    # Find trains passing through src
    trains_from_src = []
    for tnum, tdata in parsed_trains.items():
        for i, s in enumerate(tdata['stops']):
            if s['code'] == src:
                trains_from_src.append((tnum, tdata, i))
                break

    # Map of candidate transfer stations reachable from src
    results = []
    for tnum1, tdata1, src_idx in trains_from_src:
        for x_idx in range(src_idx + 1, len(tdata1['stops'])):
            x_stop = tdata1['stops'][x_idx]
            x_code = x_stop['code']
            t1_arr = x_stop['arr']
            
            # Now find trains from x_code to dst
            for tnum2, tdata2 in parsed_trains.items():
                if tnum2 == tnum1:
                    continue
                # Find x_code in tdata2
                x_idx2 = None
                dst_idx2 = None
                for j, s in enumerate(tdata2['stops']):
                    if s['code'] == x_code and x_idx2 is None:
                        x_idx2 = j
                    elif s['code'] == dst and x_idx2 is not None:
                        dst_idx2 = j
                        break
                
                if x_idx2 is not None and dst_idx2 is not None:
                    t2_dep = tdata2['stops'][x_idx2]['dep']
                    # Check transfer wait:
                    # In a daily repeating schedule, transfer wait:
                    wait = (t2_dep - t1_arr) % 1440
                    if wait < 15:
                        wait += 1440
                    if 15 <= wait <= 360: # valid transfer between 15 mins and 6 hours
                        total_duration = (x_stop['arr'] - tdata1['stops'][src_idx]['dep']) + wait + (tdata2['stops'][dst_idx2]['arr'] - t2_dep)
                        results.append({
                            't1': (tnum1, tdata1['name'], tdata1['stops'][src_idx]['raw_dep'], x_stop['raw_arr']),
                            'transfer_station': (x_code, x_stop['name']),
                            'wait_mins': wait,
                            't2': (tnum2, tdata2['name'], tdata2['stops'][x_idx2]['raw_dep'], tdata2['stops'][dst_idx2]['raw_arr']),
                            'total_duration_hours': total_duration / 60.0
                        })
                        if len(results) >= max_results:
                            return results
    return results

conn_dnr_bza = search_1_transfer('DNR', 'BZA')
print(f"\n1-Transfer DNR -> BZA samples ({len(conn_dnr_bza)} found):")
for c in conn_dnr_bza:
    print(f"  Leg 1: Train {c['t1'][0]} ({c['t1'][1]}) DNR -> {c['transfer_station'][0]} (Wait {c['wait_mins']} mins)")
    print(f"  Leg 2: Train {c['t2'][0]} ({c['t2'][1]}) {c['transfer_station'][0]} -> BZA | Total: {c['total_duration_hours']:.1f} hrs")
