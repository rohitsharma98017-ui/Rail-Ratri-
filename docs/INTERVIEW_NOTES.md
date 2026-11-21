# Engineering Notes & Technical Explanations (`docs/INTERVIEW_NOTES.md`)

This document provides concise technical explanations of key software engineering concepts applied during Milestone 0 of **RailRoute**, followed by three in-depth interview-style technical questions and answers.

---

## 1. Core Technical Explanations

### 1.1. Dataset Auditing
**What it is:** A systematic, programmatic inspection of raw data before designing data models or writing application code.
**Why it matters:** Real-world datasets—especially community-curated, scraped, or public sector datasets—inevitably harbor edge cases, formatting errors, corrupted fields, and schema drift. Auditing uncovers issues such as string `"None"` in place of timestamps, corrupted day offsets on short journeys, missing coordinates, and duplicate records. Writing code based on idealized assumptions leads to silent bugs, incorrect routing, or runtime crashes in production.

### 1.2. Git Commit Pinning
**What it is:** Referencing an external Git repository by its exact 40-character commit SHA (e.g. `e0c538a1e41ae5eace454d2818902e1065608e16`) rather than a branch pointer (`master`, `main`) or tag (`v1.0`).
**Why it matters:** Git branch tips are mutable; new commits, forced pushes, or branch deletions can silently alter or break the build. Tags, while conventionally stable, can also be moved or deleted. A Git commit SHA is an immutable cryptographic hash computed over the repository tree, parent commit, author, and timestamp. Pinning guarantees that any developer or CI runner downloads the exact byte-for-byte dataset across years.

### 1.3. SHA-256 Checksums
**What it is:** A cryptographic hash function from the SHA-2 family that produces a deterministic 256-bit (64-character hexadecimal) digest for any input file.
**Why it matters:** Even when downloading from a pinned commit URL, network corruption, truncated streams, MITM proxies, or file tampering can result in damaged data files. Computing the SHA-256 hash immediately after download and verifying it against hardcoded, audited digests ensures cryptographic data integrity. If even a single byte differs, the verification fails before corrupted data reaches the loader.

### 1.4. Data Validation (Pydantic / Typed Schemas)
**What it is:** Enforcing strict type annotations and data contracts at the boundaries of the system (input parsing, JSON deserialization, and API payloads).
**Why it matters:** Python is dynamically typed. Without structural validation, runtime errors (`AttributeError`, `TypeError`) can manifest deep inside complex graph search algorithms. Using Pydantic models with custom validators enables early failure, coercion, timestamp normalization, and informative error messages at the edge of the system.

### 1.5. Missing and Inconsistent Data in Public Transit
**What it is:** Managing the reality that public transit schedules often lack complete metadata—such as operating days of the week, platform-to-platform transfer times, and geographic coordinates for all halts.
**Why it matters:** Instead of silently dropping records or inventing plausible data (e.g., guessing coordinates or fabricating running days), rigorous systems:
1. Log and document the anomaly with exact frequencies.
2. Formulate explicit, transparent fallbacks (e.g. assuming daily operation).
3. Disclose assumptions clearly to end users in the UI.

---

## 2. In-Depth Technical Questions & Answers

### Q1: How does RAPTOR compare to Dijkstra on a time-expanded graph for timetable transit routing, and why implement both?

**Answer:**
A **Time-Expanded Graph** models timetable routing by creating a distinct node for every station at every minute a train arrives or departs. While conceptually straightforward—allowing standard shortest-path algorithms like Dijkstra to find the earliest arrival time—the graph explodes rapidly in size. For Indian Railways (5,208 trains, 417,080 stop events), creating time-expanded nodes and transfer edges across several days can yield millions of nodes and edges, resulting in high memory usage and non-trivial priority-queue overhead during Dijkstra’s label expansions.

**RAPTOR (Round-Based Public Transit Routing)**, developed by Delling, Pajor, and Werneck (Microsoft Research, 2012), fundamentally avoids graph representations. Instead:
- It processes journeys in discrete rounds $k = 1, 2, \dots, K$.
- Round $k$ computes the earliest arrival times to all stations reachable with at most $k-1$ transfers.
- It scans routes sequentially using flat arrays and simple pointer arithmetic, operating cache-efficiently without priority queues.
- In round $k$, it only scans routes passing through stations whose arrival times were improved in round $k-1$.
- It naturally outputs the complete Pareto-optimal trade-off frontier between arrival time and number of transfers.

**Why implement both?**
Implementing both provides an invaluable architectural separation between ground-truth correctness and high-performance optimization:
1. Dijkstra on the time-expanded graph serves as a simple, battle-tested **oracle**.
2. RAPTOR serves as the fast, production-grade **query engine**.
3. In property-based testing (`Hypothesis`), we can generate thousands of random queries and verify that both engines yield identical earliest arrival times. Any discrepancy immediately exposes edge-case bugs in transfer logic, route scanning, or trip selection.

---

### Q2: How should multi-day and overnight rail journeys be modeled to prevent midnight time wrap-around bugs?

**Answer:**
Indian Railways routes often span across several days (in our dataset, 1,971 trains cross multiple days, with some long-distance journeys taking 3 to 4 days across India).

A naive time model that stores times as `HH:MM:SS` (e.g. `23:45:00` followed by `00:30:00`) will suffer from midnight wrap-around bugs, where $00:30 < 23:45$, making it appear as though the train travelled backwards in time or had negative duration.

To eliminate wrap-around bugs cleanly:
1. **Absolute Epoch Minutes:** All timetable times must be converted into **monotonically increasing continuous minutes from the journey origin epoch**:
   $$\text{absolute\_minutes} = (\text{day} - 1) \times 1440 + (\text{hour} \times 60) + \text{minute}$$
2. **Station Halt Midnight Rollover:**
   In our audit, we discovered 121 station stops where `arrival = 23:50:00` and `departure = 00:05:00` were both stamped with the same `day: 2`. The loader must explicitly detect when `departure_time < arrival_time` at the same station stop and advance the departure day:
   $$\text{departure\_day} = \text{arrival\_day} + 1$$
3. **Monotonic Inter-Stop Progression:**
   When traversing stops along a train route, if `arrival_time(stop_{i}) < departure_time(stop_{i-1})`, the train crossed midnight en route, and the day offset must increment accordingly.

Converting every stop into an absolute integer timestamp enables trivial difference operations (`duration = arr - dep`), eliminates modulo arithmetic edge cases, and simplifies both Dijkstra priority queues and RAPTOR trip comparisons.

---

### Q3: Why is Pareto optimality necessary when comparing public transit routes, and how do we prune dominated itineraries?

**Answer:**
Unlike automobile navigation where the primary goal is minimizing single-objective travel time or toll cost, public transit routing is inherently **multi-objective**. Passengers care simultaneously about:
1. **Total Travel Time / Earliest Arrival Time.**
2. **Number of Transfers:** Transfers are stressful, risk missed connections due to platform delays, and require carrying luggage between platforms.

A journey with 0 transfers that arrives at 14:00 is often strongly preferred by passengers over a journey with 3 transfers that arrives at 13:45 (saving only 15 minutes at the cost of 3 frantic connections).

**Definition of Pareto Dominance:**
An itinerary $A = (T_A, C_A)$ (where $T$ is arrival time and $C$ is number of transfers) strictly dominates itinerary $B = (T_B, C_B)$ if and only if:
$$T_A \le T_B \quad \text{and} \quad C_A \le C_B$$
with at least one strict inequality ($T_A < T_B$ or $C_A < C_B$).

If $A$ strictly dominates $B$, $B$ is discarded because $A$ is both faster and has fewer (or equal) transfers.

**Pruning Algorithm:**
When all rounds of RAPTOR complete, we maintain an array $\tau(s)$ of earliest arrival times per round for the target destination station:
$$\tau_0(s), \tau_1(s), \dots, \tau_K(s)$$
where index $k$ represents $k$ transfers.
We prune any entry where $\tau_k(s) \ge \tau_j(s)$ for any $j < k$. That is, if a journey with 2 transfers does not arrive strictly earlier than the best journey with 1 transfer, it is Pareto-dominated and pruned. The resulting Pareto set contains only non-dominated options (e.g., fastest route vs direct route), giving the passenger genuine, distinct choices.
