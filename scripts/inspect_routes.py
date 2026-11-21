import json
from collections import defaultdict

with open('data/schedules.json', encoding='utf-8') as f:
    schedules = json.load(f)

train_stops = defaultdict(list)
for s in schedules:
    train_stops[s['train_number']].append(s)

def find_direct(src, dst):
    results = []
    for tnum, stops in train_stops.items():
        src_stop = None
        dst_stop = None
        for s in stops:
            if s['station_code'] == src and not src_stop:
                src_stop = s
            elif s['station_code'] == dst and src_stop and not dst_stop:
                dst_stop = s
        if src_stop and dst_stop:
            results.append((tnum, src_stop['train_name'], src_stop, dst_stop))
    return results

print('Direct DNR -> BZA:')
direct_dnr_bza = find_direct('DNR', 'BZA')
for tnum, name, s_stop, d_stop in direct_dnr_bza:
    print(f"  Train {tnum} ({name}): Dep {s_stop.get('departure')} (Day {s_stop.get('day')}) -> Arr {d_stop.get('arrival')} (Day {d_stop.get('day')})")
print(f"Total direct: {len(direct_dnr_bza)}")

print('\nDirect SPJ -> BZA:')
direct_spj_bza = find_direct('SPJ', 'BZA')
for tnum, name, s_stop, d_stop in direct_spj_bza:
    print(f"  Train {tnum} ({name}): Dep {s_stop.get('departure')} (Day {s_stop.get('day')}) -> Arr {d_stop.get('arrival')} (Day {d_stop.get('day')})")
print(f"Total direct: {len(direct_spj_bza)}")

print('\nDirect RNC -> BZA:')
direct_rnc_bza = find_direct('RNC', 'BZA')
for tnum, name, s_stop, d_stop in direct_rnc_bza:
    print(f"  Train {tnum} ({name}): Dep {s_stop.get('departure')} (Day {s_stop.get('day')}) -> Arr {d_stop.get('arrival')} (Day {d_stop.get('day')})")
print(f"Total direct: {len(direct_rnc_bza)}")
