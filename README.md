# RailRoute 🚂

> **A professional, reliable, time-aware Indian Railways journey planner.**

RailRoute computes optimal journey itineraries between railway stations in India using offline railway timetable data. It features dual routing engines (**Time-Expanded Dijkstra** and **RAPTOR**), Pareto-optimal trade-offs (earliest arrival vs. fewest transfers), and interactive route visualization.

---

## ⚠️ Important Disclaimer: Offline Dataset & Assumptions

- **Snapshot Date:** August 8, 2016 (Curated by [DataMeet](https://github.com/datameet/railways), Sanjay Bhangar, and Sajjad Anwar).
- **Not Live Tracking:** This application does **NOT** provide live train status, real-time delay tracking, or seat availability. Never assume real-time operations.
- **Operating Days Fallback:** The source dataset does not contain day-of-week operating calendar schedules (e.g., Mon/Wed/Fri). Therefore, **all trains are modeled assuming daily operation** as a clearly documented fallback.
- **Attribution & License:** Open dataset under **Creative Commons Zero 1.0 Universal (CC0)**.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph Data Pipeline
        RAW["Pinned Raw JSON<br/>(stations, trains, schedules)"] --> SCRIPT["scripts/download_data.py<br/>(SHA-256 verification)"]
        SCRIPT --> AUDIT["scripts/audit_data.py<br/>(Programmatic Audit)"]
        AUDIT --> DOCS["docs/DATA.md & audit_results.json"]
    end

    subgraph Core Engine [Milestones 1 & 2]
        DOCS -.-> LOADER["Pydantic Loader & Normalizer"]
        LOADER --> STORE["In-Memory Timetable Store"]
        STORE --> DIJKSTRA["Baseline: Time-Expanded Dijkstra"]
        STORE --> RAPTOR["Optimized: RAPTOR Engine"]
        DIJKSTRA -.->|Equivalence Testing| VERIFY["Hypothesis Test Suite"]
        RAPTOR -.->|Equivalence Testing| VERIFY
        RAPTOR --> PARETO["Pareto-Optimal Filter"]
    end

    subgraph Service Layer [Milestones 4 & 6]
        PARETO --> API["FastAPI REST API"]
        API --> UI["React + Vite + Leaflet UI"]
    end
```

---

## Project Status: Milestone 0 Completed ✅

Milestone 0 established the rigorous data audit, version pinning, integrity verification, and architectural design of the application.

### Verified Dataset Metrics

| Dataset File | Pinned SHA-256 Checksum | Records | Key Observations |
| :--- | :--- | :--- | :--- |
| **`stations.json`** | `9bd5e1da3a859e5359a95f40b6009aa468efb177da4faac57ffdcd7daeb4df18` | **8,990** | 8,990 unique station codes; 0 duplicates; 293 operational halts without GPS coordinates. |
| **`trains.json`** | `e434d9c56016ccdf2291ccd446586ef87a7fab101084efa5f68871ab27800167` | **5,208** | 5,208 unique train numbers; 0 duplicates; Express, Passenger, Superfast, Rajdhani, Duronto. |
| **`schedules.json`** | `105d63816acb177eac30a7d156eb2d312625a42ddebd273edee810d2989878ec` | **417,080** | 1,971 multi-day journeys; 121 station stops crossing midnight on same day; 22,689 untimed stops. |

Cross-reference verification confirmed **100% referential integrity**: every train in schedules exists in `trains.json`, and every station in schedules exists in `stations.json`.

---

## Project Structure

```
RailRoute/
├── scripts/
│   ├── download_data.py       # Pinned dataset downloader with SHA-256 validation
│   └── audit_data.py          # Programmatic data audit script
├── data/
│   ├── .gitkeep               # Gitkeep tracking the data directory
│   └── (stations.json, trains.json, schedules.json git-ignored)
├── docs/
│   ├── DATA.md                # Comprehensive dataset audit findings & cleaning rules
│   ├── PLAN.md                # System architecture, routing design, testing & deployment
│   ├── INTERVIEW_NOTES.md     # Technical explanations & interview Q&As
│   └── audit_results.json     # Detailed audit output artifact
├── .gitignore                 # Python, OS, and large JSON file exclusions
└── README.md                  # Project overview & milestone status
```

---

## Quickstart (Milestone 0)

### 1. Download & Verify Pinned Dataset

The download script retrieves the dataset from the pinned Git commit (`e0c538a1e41ae5eace454d2818902e1065608e16`) and cryptographically verifies the SHA-256 hashes:

```bash
# Download and verify
python scripts/download_data.py

# Verify existing local files without downloading
python scripts/download_data.py --verify-only
```

### 2. Run Data Audit

Perform the programmatic audit on all records:

```bash
python scripts/audit_data.py
```

Audit results are automatically saved to `docs/audit_results.json` and documented in `docs/DATA.md`.

---

## Development Milestones Roadmap

- [x] **Milestone 0: Data Audit and Project Plan** (Completed)
- [ ] **Milestone 1: Loader and Data Models** (Pydantic models, overnight/multi-day handling, unit tests)
- [ ] **Milestone 2: Routing Engine** (Time-expanded Dijkstra baseline & RAPTOR round-based engine)
- [ ] **Milestone 3: Testing and Benchmarking** (Hypothesis equivalence tests, 1,000 query benchmark)
- [ ] **Milestone 4: FastAPI Backend** (REST endpoints, in-memory indexes, OpenAPI specs)
- [ ] **Milestone 5: Connection Risk Assessment** (Transfer buffer heuristics)
- [ ] **Milestone 6: React Frontend** (Vite, TypeScript, TailwindCSS, Leaflet route visualization)
- [ ] **Milestone 7: Deployment & CI/CD** (Docker, Docker Compose, GitHub Actions)

---

## License

Original code licensed under the **MIT License**.
Underlying Indian Railways dataset courtesy of **DataMeet** under **Creative Commons Zero 1.0 Universal (CC0)**.
