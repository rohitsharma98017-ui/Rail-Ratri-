# RailRoute Dataset Audit & Specification (`docs/DATA.md`)

This document provides a comprehensive, programmatic audit of the Indian Railways dataset used by the RailRoute application.

---

## 1. Dataset Provenance & Attribution

- **Source Repository:** [datameet/railways](https://github.com/datameet/railways)
- **Data Curators:** Sanjay Bhangar and Sajjad Anwar ([DataMeet Community](http://datameet.org/))
- **Original Context:** Gathered over several months and published in August 2016 ([Reference Blog Post](http://sajjad.in/2016/08/gathering-indian-railways-data/)).
- **Snapshot Date:** August 8, 2016
- **License:** **Creative Commons Zero 1.0 Universal (CC0)** — Public Domain Dedication.
- **Attribution Notice:** This project uses open railway data curated by the DataMeet community. The data represents an offline snapshot from August 2016 and is neither live nor affiliated with the Ministry of Railways, IRCTC, or CRIS.

---

## 2. Version Pinning & Cryptographic Integrity

To ensure 100% reproducible builds and guard against upstream modifications or network tampering, RailRoute pins the dataset to a specific, immutable Git commit SHA.

- **Pinned Git Commit SHA:** `e0c538a1e41ae5eace454d2818902e1065608e16`
- **Download Source Base URL:**
  `https://raw.githubusercontent.com/datameet/railways/e0c538a1e41ae5eace454d2818902e1065608e16`

### Verified File Checksums (SHA-256)

| File Name | Size (Bytes) | Size (MB) | SHA-256 Checksum | Description |
| :--- | :--- | :--- | :--- | :--- |
| `stations.json` | 1,864,683 | ~1.78 MB | `9bd5e1da3a859e5359a95f40b6009aa468efb177da4faac57ffdcd7daeb4df18` | GeoJSON FeatureCollection of Indian railway stations |
| `trains.json` | 14,768,598 | ~14.08 MB | `e434d9c56016ccdf2291ccd446586ef87a7fab101084efa5f68871ab27800167` | GeoJSON FeatureCollection of passenger trains & routes |
| `schedules.json` | 82,174,280 | ~78.37 MB | `105d63816acb177eac30a7d156eb2d312625a42ddebd273edee810d2989878ec` | JSON array of stop-by-stop scheduled timetable entries |

### Reproduction & Download Instructions

Download and automatically verify all files into `data/`:

```bash
# Download and verify checksums
python scripts/download_data.py

# Verify existing downloaded files without re-downloading
python scripts/download_data.py --verify-only

# Force re-download and re-verify
python scripts/download_data.py --force
```

---

## 3. Comprehensive Programmatic Audit Findings

The audit was conducted using `scripts/audit_data.py` on the raw, unmodified JSON files. Full JSON findings are preserved in `docs/audit_results.json`.

```
======================================================================
DATASET AUDIT SUMMARY
======================================================================
Stations:        8,990 records (8,990 unique codes, 0 duplicates)
Trains:          5,208 records (5,208 unique numbers, 0 duplicates)
Schedules:     417,080 records (5,208 trains, 8,539 unique stations)
Cross-Refs:          0 missing train references; 0 missing station references
======================================================================
```

---

### 3.1. Stations (`stations.json`)

`stations.json` is formatted as a GeoJSON `FeatureCollection`. Each feature has `geometry` (Point or null) and `properties` (`code`, `name`, `state`, `zone`, `address`).

| Metric | Count | Percentage | Finding & Impact |
| :--- | :--- | :--- | :--- |
| **Total station records** | 8,990 | 100.0% | Total stations catalogued in India. |
| **Unique station codes** | 8,990 | 100.0% | Station codes are strictly unique. |
| **Duplicate station codes** | 0 | 0.0% | No duplicate codes exist in `stations.json`. |
| **Missing station names** | 1 | 0.011% | Code `P` has an empty name string (`""`). |
| **Missing coordinates** | 293 | 3.26% | `geometry` is `null` (e.g. `XX-BECE`, `XX-BSPY`, `YY-BPLC`). |
| **Invalid coordinates** | 0 | 0.0% | All non-null coordinates fall within the valid Indian bounding box (Lat: 6.0–38.0°N, Lon: 68.0–98.0°E). |

#### Representative Examples & Analysis:
1. **Missing Station Name:**
   - Record: `{"code": "P", "name": "", "zone": "?", "address": "", "state": ""}`
   - *Impact:* Displaying an empty string in the UI will degrade UX.
   - *Recommendation:* Fallback to `code` as the name when `name` is blank (`name = code`).
2. **Missing Coordinates (`geometry: null`):**
   - Codes prefixed with `XX-` and `YY-` (e.g., `XX-BECE`, `XX-BSPY`, `YY-BPLC`) represent operational block cabins, siding junctions, or deprecated station codes.
   - *Impact:* Cannot be rendered with pinpoints on Leaflet map.
   - *Recommendation:* Allow these stations to participate in textual itinerary planning; when plotting on the map, omit or interpolate between adjacent stations with valid coordinates.

---

### 3.2. Trains (`trains.json`)

`trains.json` is formatted as a GeoJSON `FeatureCollection`. Each feature has `geometry` (LineString connecting track coordinates) and `properties` (`number`, `name`, `type`, `zone`, `from_station_code`, `to_station_code`, `departure`, `arrival`, `duration_h`, `duration_m`, `distance`, etc.).

| Metric | Count | Percentage | Finding & Impact |
| :--- | :--- | :--- | :--- |
| **Total train records** | 5,208 | 100.0% | Total passenger and express trains catalogued. |
| **Unique train numbers** | 5,208 | 100.0% | Train numbers are 100% unique primary keys. |
| **Duplicate train numbers** | 0 | 0.0% | No duplicate train numbers exist. |
| **Missing train names** | 1 | 0.019% | Train `06345` has an empty name string (`""`). |
| **Missing from/to codes** | 0 | 0.0% | All train records have non-empty origin and destination codes. |
| **Dominant Train Types** | Top: `Exp` (2,607), `Pass` (1,677), `SF` (577), `Raj` (48), `Drnt` (46), `Garib` (35) | — | Diverse fleet across all Indian Railways categories. |

#### Representative Examples & Analysis:
1. **Missing Train Name:**
   - Record: Train `06345` (Pollachi Jn `POY` to Palghat Town `PGTN`, Special Express) has `name: ""`.
   - *Recommendation:* If name is empty, assign fallback `f"Train {number}"` or `f"{from_station_name} - {to_station_name} Special"`.
2. **Leading Zeros in Train Numbers:**
   - Numbers like `"01101"`, `"06345"` have leading zeros (denoting special or holiday trains).
   - *Recommendation:* Store `train_number` strictly as a normalized string, never convert to integer, to preserve the leading zeros.

---

### 3.3. Timetable Schedules (`schedules.json`)

`schedules.json` is a flat array of 417,080 schedule objects. Each object specifies a stop along a train's journey:
`{"id": int, "train_number": str, "train_name": str, "station_code": str, "station_name": str, "arrival": str, "departure": str, "day": int | null}`.

| Metric | Count | Percentage | Finding & Impact |
| :--- | :--- | :--- | :--- |
| **Total schedule entries** | 417,080 | 100.0% | Timetable stop events. |
| **Arrival string `"None"`** | 27,835 | 6.67% | Scheduled stops without arrival time (includes origin stops). |
| **Departure string `"None"`** | 27,827 | 6.67% | Scheduled stops without departure time (includes terminus stops). |
| **Both arrival & departure `"None"`** | 22,689 | 5.44% | Stops with no scheduled passenger times. |
| **Trains with ALL stops `"None"`** | 17 | 0.33% | 17 trains have zero timed stops in the dataset. |
| **Trains with PARTIAL `"None"` stops** | 642 | 12.33% | Intermediate pass-through/waypoint entries without times. |
| **Invalid time format count** | 0 | 0.0% | All non-`"None"` times strictly match `HH:MM:SS`. |
| **Day distribution** | Day 1: 183,993; Day 2: 174,878; Day 3: 32,888; Day 4: 2,591; Day 5: 124; Day 6: 4; Day 7: 6; Day 8: 5; Day 9: 5; Day 10: 14; Day 11: 5; Day 12: 5; Day 13: 1; `None`: 22,561 | — | Most journeys span 1–3 days. Anomalous days 8–13 occur on 4 suburban trains. |
| **Multi-day trains** | 1,971 | 37.85% | 1,971 out of 5,208 trains span 2 or more days. |
| **Overnight stops (`departure < arrival`)** | 121 | 0.029% | Midnight rollover where departure is on day+1 but day wasn't incremented in raw data. |
| **Duplicate schedule entries** | 429 | 0.103% | Exact duplicates across `(train, station, day, arr, dep)`. |
| **Running-day information** | **0 / Completely absent** | 0.0% | No fields indicating days of the week (Mon–Sun) or operating calendar. |

---

### 3.4. In-Depth Root Cause Analysis of Data Anomalies

#### 1. String `"None"` at Origins and Termini
- **Origin stops:** In railway operations, a train originates at its departure station; there is no scheduled inbound arrival. The dataset represents this with `"arrival": "None"`.
- **Terminus stops:** Similarly, a train terminates upon arrival; there is no onward departure. Represented as `"departure": "None"`.
- **Handling Strategy:**
  - For origin stop: Set effective arrival time = scheduled departure time (dwell = 0).
  - For terminus stop: Set effective departure time = scheduled arrival time (dwell = 0).

#### 2. Stops with Both Arrival and Departure `"None"` (22,689 stops)
- **Investigation:** 17 trains have zero timed stops (e.g., Train 12412 Amritsar–Chandigarh Intercity, Train 12584 Anand Vihar–Lucknow Double Decker). Another 642 trains list waypoints or technical halts without commercial timings.
- **Handling Strategy:**
  - In Milestone 1, exclude non-timed stops from routing graph building, as no valid edge weight (travel time) can be derived without scheduled times.
  - Retain them for geographic track visualization if needed.

#### 3. Overnight Rollover Within Station Halt (`departure < arrival` on same day, 121 stops)
- **Representative Example:**
  - Train `19269` (Porbandar Muzaffarpur Express) at Moradabad (`MB`):
    `{"arrival": "23:50:00", "departure": "00:05:00", "day": 2}`
  - Notice the train arrives at 23:50 on Day 2 and departs at 00:05. In reality, 00:05 is on Day 3, but the raw dataset stamped `day: 2` on both!
- **Handling Strategy:**
  - When loading a stop, if `arrival != "None"` and `departure != "None"` and `departure < arrival`, the departure belongs to `day + 1`.

#### 4. Corrupted Day Increments on Suburban Trains (35 stops, up to Day 13)
- **Representative Example:**
  - Train `41112` (Velachery Chennai Beach Passenger) is an EMU suburban local taking 40 minutes total (19:00:00 to 19:40:00).
  - The raw dataset shows:
    - Velachery (`VLCY`): `19:00`, Day 1
    - Perungudi (`PRGD`): `19:02`, Day 1
    - Tiruvanmiyur (`TYMR`): `19:07`, Day 1
    - Indira Nagar (`INDR`): `19:08`, **Day 2**
    - Kotturpuram (`KTPM`): `19:12`, **Day 3**
    - ...
    - Chennai Beach (`MSB`): `19:40`, **Day 12**
- **Root Cause:** A scraper bug in the upstream generation script incorrectly incremented the day counter on every few stations instead of when crossing midnight.
- **Handling Strategy:**
  - Implement a chronological day sanitizer: calculate elapsed time from origin. If consecutive stop times are strictly increasing (or reasonable minutes apart) without crossing midnight, keep `day = current_day`. Only increment `day` when `arrival_time < previous_departure_time`.

#### 5. Missing Running-Day Information (CRITICAL FALLBACK)
- **Finding:** Neither `trains.json` nor `schedules.json` contains weekly operating days (e.g., "Runs on Mon, Wed, Fri").
- **Mandatory Fallback:** Assume **daily operation** for all trains.
- **User Disclosure:** This assumption MUST be prominently displayed in the UI (e.g., an informational banner: *"Schedules assume daily operation based on the August 2016 timetable snapshot. Check actual railway notices for seasonal or non-daily services."*) and in all documentation.

---

### 3.5. Cross-Entity Integrity

We verified foreign key consistency across all three dataset files:
1. **Train Numbers:**
   - 5,208 unique train numbers in `schedules.json`.
   - 5,208 unique train numbers in `trains.json`.
   - **Discrepancy:** 0. Exactly 100% of trains in schedules exist in `trains.json` and vice-versa.
2. **Station Codes:**
   - 8,539 unique station codes appear in `schedules.json`.
   - 8,990 unique station codes exist in `stations.json`.
   - **Missing Stations:** 0. 100% of stations referenced in schedules exist in `stations.json`.
   - **Unused Stations:** 451 stations in `stations.json` have no scheduled passenger train stops (freight sidings, closed stations, or remote junction cabins).
3. **Route Sequence Monotonicity:**
   - In 5,199 of 5,208 trains (99.83%), schedule record `id`s are strictly monotonically increasing along the route.
   - Origin matches `from_station_code` in 99.9% of trains; destination matches `to_station_code` in 99.7% of trains. Discrepancies correspond to slip coaches (e.g. Train 18190 Alleppey-Dhanbad Slip Express) and circular routes.

---

## 4. Summary of Data Cleaning Rules for Milestone 1

| Anomaly | Frequency | Mitigation Rule in Data Loader |
| :--- | :--- | :--- |
| `arrival == "None"` at origin | 27,835 | Set `effective_arrival = departure` |
| `departure == "None"` at terminus | 27,827 | Set `effective_departure = arrival` |
| Both `arrival` and `departure` are `"None"` | 22,689 | Discard from routing graph; retain as non-timed waypoint |
| `departure < arrival` at same stop | 121 | Advance `departure_day = arrival_day + 1` |
| Erroneous day increments on short runs | 35 | Recalculate `day` using monotonic time-delta checks from origin |
| Duplicate schedule entries | 429 | Deduplicate by `(train_number, station_code, arrival, departure, day)` |
| Missing station/train name | 2 | Fallback to code or formatted placeholder string |
| Missing coordinates | 293 | Station model permits `None` coordinates; UI hides pin |
| Missing running-day flags | All | Apply documented daily operation fallback |
