   # RailRoute 🚂

> **A professional, reliable , time-aware Indian Railways journey planning and fare calculation system.**

RailRoute computes optimal journey itineraries between any two railway stations in India using authentic offline railway timetable data. It features dual routing engines (**RAPTOR** and **Time-Expanded Dijkstra**), exhaustive direct train discovery, multi-transfer connecting journeys, authentic distance-based passenger fare computation according to  Ministry of Railways rules, and an interactive Leaflet route map.

---

## ⚠️ Important Disclaimers & Assumption

- **Snapshot Date:** August 8, 2016 (Curated by [DataMeet](https://github.com/datameet/railways), Sanjay Bhangar, and Sajjad Anwar).
- **Not Live Tracking:** This application does **NOT** claim live train tracking or real-time running  delays.
- **Seat Availability:** Seat availability is not included in the offline schedule dataset. The UI provides direct, verified one-click redirection to official [IRCTC Train Search](https://www.irctc.co.in/nget/train-search) for live PNR and berth availability.
- **Operating Days Fallback:** The source dataset does not contain day-of-week operating calendar schedules (e.g., Mon/Wed/Fri). Therefore, **all trains are modeled assuming daily operation** as a clearly documented fallback.
- **Attribution & License:** Open dataset under **Creative Commons Zero 1.0 Universal (CC0)**. Original application code licensed under the **MIT License**.

---

## Key Features

1. **Complete Train Search Engine**:
   - Searches all scheduled direct trains between stations (origin or intermediate stops).
   - Solves the single-train limitation (e.g. `NDLS -> MFP` returns all 6 direct trains: 12236, 12204, 12566, 12524, 12554, 12562).
   - Generates valid 1-transfer and 2-transfer connecting itineraries with strict $\ge 15$-minute transfer buffers.
   - Handles multi-day journeys, overnight transfers, and origin/terminus "None" timestamps.

2. **Authentic Passenger Fare Calculation**:
   - Implements official Ministry of Railways telescopic passenger fare slabs across 4 distance tiers.
   - Supports 8 travel classes: **1A, 2A, 3A, 3E, SL, CC, EC, 2S**.
   - Calculates base fare, reservation charges, superfast surcharges, Tatkal surcharges, and 5% GST on AC classes.
   - Computes multi-passenger party totals for configurable adult (1-6) and child (0-4) counts.
   - Displays transparent itemized fare breakups with explicit estimation disclaimers.

3. **Booking-Style User Interface**:
   - Station search with fast keyboard-navigable autocomplete across 8,990 stations.
   - Travel class selector, Quota picker (`General`, `Tatkal`, `Premium Tatkal`, `Ladies`, `Senior Citizen`), and passenger counter.
   - Result sorting (Earliest Departure, Earliest Arrival, Fastest Duration, Lowest Fare, Fewest Transfers, Distance) and time-window filtering.
   - **"View Full Route" modal**: Displays the complete stop-by-stop train timetable with halt durations, day numbers, and scheduled timings.
   - Interactive **Leaflet route map** rendering geo-referenced railway lines and transfer nodes.

---

## Technology Stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn
- **Algorithms:** RAPTOR (Round-Based Public Transit Routing), Time-Expanded Dijkstra, Pareto Dominance Filter
- **Fare Engine:** Ministry of Railways Telescopic Fare Model + optional external live API adapter
- **Testing:** pytest, Hypothesis, httpx
- **Frontend:** React 19, Vite, TypeScript, Lucide Icons, Leaflet / React-Leaflet

---

## How to Run the Application

### Prerequisites

- Python 3.12+
- Node.js 18+ and npm

### 1. Backend Setup

```bash
# Optional: create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install fastapi uvicorn pydantic requests pytest hypothesis httpx

# Start the FastAPI backend server
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at `http://127.0.0.1:8000` (API documentation at `http://127.0.0.1:8000/docs`).

### 2. Frontend Setup

```bash
cd frontend

# Install frontend dependencies
npm install

# Start Vite development server
npm run dev
```

The frontend application will be running at `http://localhost:5173`.

### 3. Running Automated Tests

```bash
# Run complete test suite (all 21 automated regression tests)
python -m pytest tests/test_routing.py -v

# Run live system end-to-end verification script
python scripts/verify_live_system.py
```

---

## Mandatory Regression Routes Verified

#these are the tested routes

| Route | Origin | Destination | Direct Trains Verified | Status |
| :--- | :--- | :--- | :--- | :--- |
| **New Delhi -> Muzaffarpur** | `NDLS` | `MFP` | **6 direct trains** (12236, 12204, 12566, 12524, 12554, 12562) | ✅ Verified |
| **Danapur -> Vijayawada** | `DNR` | `BZA` | **3 direct trains** (12577, 12296, 16360) + Connecting | ✅ Verified |
| **Samastipur -> Vijayawada** | `SPJ` | `BZA` | **3 direct trains** (15228, 12577, 12521) + Connecting | ✅ Verified |
| **Ranchi -> Vijayawada** | `RNC` | `BZA` | **1 direct train** (13351) + Connecting | ✅ Verified |
