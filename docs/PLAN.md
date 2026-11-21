# RailRoute Architectural Plan & System Design (`docs/PLAN.md`)

This document outlines the system architecture, routing algorithms, testing strategies, benchmarking methodology, and deployment plan for **RailRoute**, a time-aware Indian Railways journey planner.

---

## 1. System Architecture Overview

RailRoute follows a modular, clean-architecture pattern separating:
1. **Data Layer:** Streaming JSON ingestion, sanitization, validation, and in-memory spatial & schedule indexing.
2. **Domain & Routing Engine Layer:** Pure algorithmic core containing two independent routing implementations (Time-Expanded Dijkstra and RAPTOR), Pareto-frontier calculation, and connection validation.
3. **Application & API Layer:** FastAPI framework serving typed REST endpoints, parameter validation, error handling, and OpenAPI documentation.
4. **Presentation Layer:** React + Vite + TypeScript single-page application with responsive UI and interactive Leaflet map rendering.

```mermaid
flowchart TD
    subgraph Data Layer
        RAW["Raw Pinned JSON Dataset<br/>(stations, trains, schedules)"]
        LOADER["Data Loader & Sanitizer<br/>(Pydantic Models & Midnight Fixes)"]
        STORE["In-Memory Timetable & Spatial Index<br/>(Adjacency Lists, Station Code Lookups, Routes)"]
    end

    subgraph Domain & Routing Engine
        QUERY["Routing Query<br/>(Origin, Destination, Departure Time, Min Transfer)"]
        RAPTOR["RAPTOR Engine<br/>(Round-based Route Scanning)"]
        DIJKSTRA["Baseline Time-Expanded Dijkstra<br/>(Graph Search & Cross-Verification)"]
        PARETO["Pareto Filter<br/>(Earliest Arrival vs Fewest Transfers)"]
    end

    subgraph API Layer [FastAPI Application]
        EP_STATIONS["GET /stations?q="]
        EP_ROUTE["GET /route"]
        EP_TRAINS["GET /trains/{number}"]
        EP_HEALTH["GET /health"]
    end

    subgraph Frontend Layer [React + Vite + TypeScript]
        SEARCH["Search & Station Autocomplete"]
        RESULTS["Itinerary Cards & Timeline View"]
        MAP["Leaflet Map View"]
    end

    RAW --> LOADER
    LOADER --> STORE
    STORE --> RAPTOR
    STORE --> DIJKSTRA
    QUERY --> RAPTOR
    QUERY --> DIJKSTRA
    RAPTOR --> PARETO
    PARETO --> EP_ROUTE
    STORE --> EP_STATIONS
    STORE --> EP_TRAINS
    EP_ROUTE --> RESULTS
    EP_STATIONS --> SEARCH
    RESULTS --> MAP
```

---

## 2. Backend Architecture & Structure

The backend will be implemented in Python 3.12, adhering to strict typing (Mypy compliant) and clean formatting (Ruff compliant).

### Directory Layout

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory, CORS, lifecycle hooks
│   ├── config.py                # Environment & configuration settings
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py            # API endpoints: /stations, /route, /trains, /health
│   │   └── dependencies.py      # Dependency injection for TimetableStore
│   ├── models/
│   │   ├── __init__.py
│   │   ├── station.py           # Pydantic models: Station, StationGeoJSON
│   │   ├── train.py             # Pydantic models: Train, TrainStop, TrainType
│   │   ├── schedule.py          # Pydantic models: RawSchedule, CleanStop
│   │   └── itinerary.py         # Pydantic models: Leg, Itinerary, RouteResponse
│   ├── core/
│   │   ├── __init__.py
│   │   ├── time_utils.py        # Minutes-from-midnight conversion, duration formatting
│   │   ├── timetable.py         # In-memory TimetableStore & indexing
│   │   └── loader.py            # Dataset loading, sanitization, fallback handling
│   └── routing/
│       ├── __init__.py
│       ├── base.py              # Abstract Base Class: BaseRouter
│       ├── dijkstra.py          # Time-Expanded Graph + Dijkstra router
│       ├── raptor.py            # Round-Based Public Transit Router (RAPTOR)
│       └── pareto.py            # Pareto optimality filtering
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Test fixtures (sample mock timetable, real dataset fixture)
│   ├── test_models.py           # Pydantic serialization & validation tests
│   ├── test_loader.py           # Sanitization, overnight rollover, missing values tests
│   ├── test_dijkstra.py         # Dijkstra unit & edge-case tests
│   ├── test_raptor.py           # RAPTOR unit & edge-case tests
│   ├── test_equivalence.py      # Hypothesis property tests: Dijkstra vs RAPTOR
│   └── test_api.py              # FastAPI TestClient endpoint integration tests
├── pyproject.toml               # Poetry/Pip project config, Ruff & Mypy settings
└── Dockerfile                   # Multi-stage production container
```

---

## 3. Frontend Architecture & Component Hierarchy

The frontend is built using React 18+, Vite, TypeScript, and TailwindCSS, with Leaflet for geospatial rendering.

```
frontend/
├── src/
│   ├── main.tsx                 # Entrypoint
│   ├── App.tsx                  # Root application component & layout
│   ├── api/
│   │   └── client.ts            # Typed Axios / Fetch wrapper for RailRoute API
│   ├── components/
│   │   ├── Navbar.tsx           # Header with snapshot disclaimer & daily assumption badge
│   │   ├── SearchPanel.tsx      # Source/Dest autocomplete, Date & Time pickers, Transfer buffer
│   │   ├── StationInput.tsx     # Debounced station search dropdown
│   │   ├── ItineraryList.tsx    # List of Pareto-optimal routes (Fastest, Fewest Transfers)
│   │   ├── ItineraryCard.tsx    # Individual itinerary card with summary badges
│   │   ├── LegTimeline.tsx      # Step-by-step train journey timeline with transfer waiting badges
│   │   ├── MapView.tsx          # Leaflet map displaying stations, legs, and transfer points
│   │   ├── LoadingSkeleton.tsx  # Smooth skeleton states
│   │   └── DisclaimerModal.tsx  # Offline dataset & daily operation disclosure
│   ├── types/
│   │   └── api.ts               # TypeScript interfaces mirroring Pydantic schemas
│   └── utils/
│       └── time.ts              # Time formatting, duration display
├── package.json
├── tsconfig.json
├── vite.config.ts
└── tailwind.config.js
```

---

## 4. Routing Engine Design: Dual-Engine Strategy

To ensure absolute correctness and provide a rigorous benchmark baseline, RailRoute will implement **two independent routing engines**.

```mermaid
flowchart LR
    subgraph Query
        Q["(Origin, Destination, Departure Time, Min Transfer Buffer)"]
    end

    subgraph Baseline: Dijkstra
        TG["Construct / Scan Time-Expanded Graph"]
        PQ["Priority Queue by Earliest Arrival Time"]
        RES_D["Earliest Arrival Time T_d"]
    end

    subgraph Optimized: RAPTOR
        R0["Round 0: Origin initialized"]
        R1["Round 1: Direct trains (0 transfers)"]
        R2["Round 2: 1-Transfer trains"]
        RK["Round K: (K-1) Transfers"]
        RES_R["Pareto Set {(T_1, 0), (T_2, 1), ...}"]
    end

    Q --> TG --> PQ --> RES_D
    Q --> R0 --> R1 --> R2 --> RK --> RES_R
    RES_D -.->|Must Equal T_k where min transfer| RES_R
```

### 4.1. Baseline Engine: Time-Expanded Dijkstra
- **Graph Formulation:**
  - Nodes: `(station_code, time_in_minutes_from_epoch)`.
  - Edges:
    1. *Transit edges:* Connecting departure at station $A$ at time $t_{dep}$ to arrival at station $B$ at time $t_{arr}$ on train $T$.
    2. *Transfer / Dwell edges:* Connecting arrival at station $S$ at time $t_{arr}$ to a departure at station $S$ at time $t_{dep} \ge t_{arr} + \text{min\_transfer\_minutes}$.
- **Algorithm:** Dijkstra search with a min-heap priority queue ordered by earliest arrival time.
- **Role:** Serves as the formal ground-truth oracle for verifying the correctness of RAPTOR.

### 4.2. Optimized Engine: RAPTOR (Round-Based Public Transit Routing)
- **Concept:** RAPTOR operates in discrete rounds $k = 1, 2, \dots, K$.
  - Round $k$ computes the earliest arrival times to all reachable stations using at most $k-1$ transfers (i.e. using exactly $k$ train trips).
- **Core Optimizations:**
  1. *Route Grouping:* Consecutive train schedules with the same sequence of station stops are grouped into routes.
  2. *Marked Stations:* Only stations whose arrival times improved in round $k-1$ trigger route scans in round $k$.
  3. *Earliest Trip Catching:* For a marked station on route $R$, find the earliest scheduled train departing after the recorded arrival time plus minimum transfer buffer.
- **Transfer Handling:**
  - Default minimum transfer buffer: **15 minutes**.
  - Configurable between 5 and 120 minutes.
  - In v1, transfers occur strictly within the same station code (no walking between distant stations).
- **Pareto Optimality:**
  - An itinerary is Pareto-optimal if no other itinerary arrives earlier with equal or fewer transfers, or has fewer transfers with equal or earlier arrival time.
  - Returns the non-dominated Pareto frontier: e.g., the fastest itinerary vs the itinerary with the fewest transfers.

---

## 5. Testing & Verification Strategy

Correctness is prioritized above all else. The test suite will enforce:

1. **Unit Testing (`pytest`):**
   - Time conversion functions (midnight wrap-around, minutes arithmetic).
   - Data sanitization rules (origin arrival fix, terminus departure fix, multi-day adjustments).
   - Graph edge creation and adjacency properties.
2. **Property-Based Testing (`Hypothesis`):**
   - Invariant: In every returned itinerary, $\text{arrival\_time} \ge \text{departure\_time}$.
   - Invariant: For every transfer between train $T_1$ and $T_2$ at station $S$, $\text{departure}(T_2, S) - \text{arrival}(T_1, S) \ge \text{min\_transfer\_buffer}$.
   - Invariant: No returned itinerary is Pareto-dominated by another returned itinerary in the same response.
3. **Cross-Engine Equivalence Testing:**
   - Over hundreds of random `(source, destination, time)` queries, assert that:
     $$\text{EarliestArrival}_{\text{Dijkstra}}(u, v, t_0) = \min_{k} \left( \text{Arrival}_{\text{RAPTOR}}(u, v, t_0, k) \right)$$
   - If both engines find a route, their earliest arrival time under identical constraints MUST be identical.

---

## 6. Benchmarking Strategy (`docs/BENCHMARKS.md`)

In Milestone 3, performance will be benchmarked under reproducible conditions:
- **Query Set:** 1,000 randomly selected `(source, destination, departure_time)` queries sampled uniformly from active stations.
- **Fixed Random Seed:** `SEED = 42` for exact reproducibility across environments.
- **Metrics Tracked:**
  - Mean, Median (p50), 95th Percentile (p95), 99th Percentile (p99) query latency.
  - Algorithm comparison: Dijkstra vs RAPTOR execution time.
  - Memory footprint: Process Resident Set Size (RSS) before and after timetable loading and graph construction.
- **Documentation:** All results will be captured in `docs/BENCHMARKS.md` detailing the test hardware (CPU, RAM, OS, Python version) and reproduction command.

---

## 7. Deployment & DevOps Plan

1. **Containerization:**
   - Multi-stage `Dockerfile` with Python 3.12-slim base.
   - Separate lightweight Nginx container for serving the Vite React frontend.
   - `docker-compose.yml` orchestrating API (`:8000`) and Web (`:3000`) with built-in health checks (`/health`).
2. **Continuous Integration (GitHub Actions):**
   - On every pull request and push to `master`:
     - Python linting & formatting check with `ruff check .` and `ruff format --check .`
     - Static type checking with `mypy backend/`
     - Full test suite with `pytest -v tests/`
     - Frontend linting (`eslint`), typecheck (`tsc --noEmit`), and production build (`vite build`).

---

## 8. Technical Risks & Mitigation Matrix

| Identified Risk | Severity | Impact | Mitigation Strategy |
| :--- | :---: | :--- | :--- |
| **Missing Running-Day Data** | High | Router may suggest a train that runs only once a week as if it runs daily. | Clearly label daily operation assumption in UI banner and itinerary details. Add disclaimer modal. Snapshot date prominently displayed. |
| **Time-Expanded Graph Memory Blowup** | Medium | Constructing millions of nodes across days could consume excessive RAM. | Restrict baseline Dijkstra search horizon to a configurable window (e.g. 24–48 hours) or lazy-expand edges. Primary production engine will be RAPTOR, which uses compact route vectors. |
| **Suburban Day Corruption (Train 41112)** | Medium | Commute of 40 mins reported as taking 12 days. | Programmatic sanitizer calculates monotonic elapsed time and resets corrupted days. |
| **Transfers at Unconnected Platforms** | Low | Passenger cannot make connection in 15 mins at massive junction (e.g. Howrah / NDLS). | Configurable minimum transfer buffer slider in UI (15m, 30m, 45m, 60m). |
| **Missing Station GPS Coordinates (293 stations)** | Low | Map rendering crash when drawing itinerary. | Allow itinerary calculation; interpolate or omit map marker if coordinates are null. |
