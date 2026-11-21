import React, { useState, useEffect } from "react";
import { Header } from "./components/Header";
import { StationAutocomplete } from "./components/StationAutocomplete";
import { ItineraryCard } from "./components/ItineraryCard";
import { MapView } from "./components/MapView";
import type { RouteResponse, StationSearchResult } from "./types";
import { getRoute, searchStations } from "./api/client";
import {
  ArrowRightLeft,
  Search,
  Calendar,
  Clock,
  Settings,
  AlertCircle,
  Train,
} from "lucide-react";

export const App: React.FC = () => {
  const [fromStation, setFromStation] = useState<StationSearchResult | null>(null);
  const [toStation, setToStation] = useState<StationSearchResult | null>(null);
  const [date, setDate] = useState<string>(new Date().toISOString().split("T")[0]);
  const [time, setTime] = useState<string>("00:00");
  const [minTransfer, setMinTransfer] = useState<number>(15);
  const [maxTransfers, setMaxTransfers] = useState<number>(2);
  const [algorithm, setAlgorithm] = useState<string>("raptor");
  const [showAdvanced, setShowAdvanced] = useState<boolean>(false);

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [routeResponse, setRouteResponse] = useState<RouteResponse | null>(null);
  const [selectedItineraryId, setSelectedItineraryId] = useState<string | null>(null);
  const [filterTab, setFilterTab] = useState<"all" | "direct" | "one_tx" | "multi_tx">("all");

  // Load default test route (Danapur to Vijayawada) on initial mount
  useEffect(() => {
    async function loadDefaults() {
      const dnrResults = await searchStations("DNR");
      const bzaResults = await searchStations("BZA");
      const dnr = dnrResults.find((s) => s.code === "DNR") || dnrResults[0];
      const bza = bzaResults.find((s) => s.code === "BZA") || bzaResults[0];
      if (dnr && bza) {
        setFromStation(dnr);
        setToStation(bza);
        executeSearch(dnr.code, bza.code, date, time, minTransfer, maxTransfers, algorithm);
      }
    }
    loadDefaults();
  }, []);

  const executeSearch = async (
    fromCode: string,
    toCode: string,
    qDate: string,
    qTime: string,
    minTx: number,
    maxTx: number,
    algo: string
  ) => {
    setIsLoading(true);
    setError(null);
    setRouteResponse(null);
    try {
      const res = await getRoute({
        fromStation: fromCode,
        toStation: toCode,
        date: qDate,
        time: qTime,
        minTransfer: minTx,
        maxTransfers: maxTx,
        algorithm: algo,
      });
      setRouteResponse(res);
      if (res.itineraries.length > 0) {
        setSelectedItineraryId(res.itineraries[0].id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to calculate routes.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!fromStation || !toStation) {
      setError("Please select both origin and destination stations.");
      return;
    }
    if (fromStation.code === toStation.code) {
      setError("Origin and destination stations cannot be the same.");
      return;
    }
    executeSearch(
      fromStation.code,
      toStation.code,
      date,
      time,
      minTransfer,
      maxTransfers,
      algorithm
    );
  };

  const handleSwapStations = () => {
    const temp = fromStation;
    setFromStation(toStation);
    setToStation(temp);
  };

  const setPresetRoute = async (srcCode: string, dstCode: string) => {
    const srcResults = await searchStations(srcCode);
    const dstResults = await searchStations(dstCode);
    const src = srcResults.find((s) => s.code === srcCode) || srcResults[0];
    const dst = dstResults.find((s) => s.code === dstCode) || dstResults[0];
    if (src && dst) {
      setFromStation(src);
      setToStation(dst);
      executeSearch(src.code, dst.code, date, time, minTransfer, maxTransfers, algorithm);
    }
  };

  // Filtered itineraries
  const itineraries = routeResponse?.itineraries || [];
  const filteredItineraries = itineraries.filter((it) => {
    if (filterTab === "direct") return it.is_direct;
    if (filterTab === "one_tx") return it.transfers_count === 1;
    if (filterTab === "multi_tx") return it.transfers_count > 1;
    return true;
  });

  const selectedItinerary =
    itineraries.find((it) => it.id === selectedItineraryId) ||
    filteredItineraries[0] ||
    null;

  return (
    <div className="app-layout">
      <Header />

      <main className="main-content">
        <section className="search-section">
          {/* Preset regression test chips */}
          <div className="preset-bar">
            <span className="preset-title">Mandatory Regression Routes:</span>
            <button
              type="button"
              className="preset-chip"
              onClick={() => setPresetRoute("DNR", "BZA")}
            >
              Danapur (DNR) &rarr; Vijayawada (BZA)
            </button>
            <button
              type="button"
              className="preset-chip"
              onClick={() => setPresetRoute("SPJ", "BZA")}
            >
              Samastipur (SPJ) &rarr; Vijayawada (BZA)
            </button>
            <button
              type="button"
              className="preset-chip"
              onClick={() => setPresetRoute("RNC", "BZA")}
            >
              Ranchi (RNC) &rarr; Vijayawada (BZA)
            </button>
          </div>

          <form className="search-card" onSubmit={handleSearchSubmit}>
            <div className="stations-row">
              <StationAutocomplete
                label="Origin Station"
                placeholder="Enter city or code (e.g. Danapur, DNR)"
                selectedStation={fromStation}
                onSelectStation={setFromStation}
              />

              <button
                type="button"
                className="swap-button"
                onClick={handleSwapStations}
                title="Swap stations"
              >
                <ArrowRightLeft size={18} />
              </button>

              <StationAutocomplete
                label="Destination Station"
                placeholder="Enter city or code (e.g. Vijayawada, BZA)"
                selectedStation={toStation}
                onSelectStation={setToStation}
              />
            </div>

            <div className="datetime-row">
              <div className="input-group">
                <label className="input-label">
                  <Calendar size={15} /> Journey Date
                </label>
                <input
                  type="date"
                  className="search-input"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
              </div>

              <div className="input-group">
                <label className="input-label">
                  <Clock size={15} /> Earliest Departure
                </label>
                <input
                  type="time"
                  className="search-input"
                  value={time}
                  onChange={(e) => setTime(e.target.value)}
                />
              </div>

              <div className="search-btn-wrapper">
                <button
                  type="button"
                  className="advanced-toggle-btn"
                  onClick={() => setShowAdvanced(!showAdvanced)}
                >
                  <Settings size={16} /> Filters
                </button>
                <button type="submit" className="submit-search-btn" disabled={isLoading}>
                  <Search size={18} /> {isLoading ? "Searching Schedules..." : "Find Trains"}
                </button>
              </div>
            </div>

            {showAdvanced && (
              <div className="advanced-options-panel">
                <div className="advanced-field">
                  <label>Min Transfer Buffer:</label>
                  <select
                    value={minTransfer}
                    onChange={(e) => setMinTransfer(Number(e.target.value))}
                    className="select-dropdown"
                  >
                    <option value={15}>15 minutes (Standard)</option>
                    <option value={30}>30 minutes</option>
                    <option value={45}>45 minutes</option>
                    <option value={60}>60 minutes (Relaxed)</option>
                  </select>
                </div>

                <div className="advanced-field">
                  <label>Max Transfers:</label>
                  <select
                    value={maxTransfers}
                    onChange={(e) => setMaxTransfers(Number(e.target.value))}
                    className="select-dropdown"
                  >
                    <option value={0}>Direct Trains Only</option>
                    <option value={1}>Up to 1 Transfer</option>
                    <option value={2}>Up to 2 Transfers</option>
                  </select>
                </div>

                <div className="advanced-field">
                  <label>Routing Algorithm:</label>
                  <select
                    value={algorithm}
                    onChange={(e) => setAlgorithm(e.target.value)}
                    className="select-dropdown"
                  >
                    <option value="raptor">RAPTOR (Round-Based Transit Routing)</option>
                    <option value="dijkstra">Baseline Time-Expanded Dijkstra</option>
                  </select>
                </div>
              </div>
            )}
          </form>
        </section>

        {error && (
          <div className="error-alert">
            <AlertCircle size={20} />
            <span>{error}</span>
          </div>
        )}

        <section className="results-container">
          <div className="results-list-col">
            {routeResponse && (
              <div className="results-header">
                <div className="results-stats">
                  <h2>
                    {routeResponse.from_station_name} ({routeResponse.from_station_code}) &rarr;{" "}
                    {routeResponse.to_station_name} ({routeResponse.to_station_code})
                  </h2>
                  <span className="stats-sub">
                    {routeResponse.total_itineraries_found} itineraries calculated via{" "}
                    <strong>{routeResponse.algorithm_used}</strong> engine
                  </span>
                </div>

                {itineraries.length > 0 && (
                  <div className="filter-tabs">
                    <button
                      type="button"
                      className={`tab-btn ${filterTab === "all" ? "active" : ""}`}
                      onClick={() => setFilterTab("all")}
                    >
                      All ({itineraries.length})
                    </button>
                    <button
                      type="button"
                      className={`tab-btn ${filterTab === "direct" ? "active" : ""}`}
                      onClick={() => setFilterTab("direct")}
                    >
                      Direct ({routeResponse.direct_itineraries_count})
                    </button>
                    <button
                      type="button"
                      className={`tab-btn ${filterTab === "one_tx" ? "active" : ""}`}
                      onClick={() => setFilterTab("one_tx")}
                    >
                      1 Transfer (
                      {itineraries.filter((i) => i.transfers_count === 1).length})
                    </button>
                    <button
                      type="button"
                      className={`tab-btn ${filterTab === "multi_tx" ? "active" : ""}`}
                      onClick={() => setFilterTab("multi_tx")}
                    >
                      Multi-Transfer (
                      {itineraries.filter((i) => i.transfers_count > 1).length})
                    </button>
                  </div>
                )}
              </div>
            )}

            {isLoading && (
              <div className="loading-state">
                <div className="spinner"></div>
                <p>Scanning 417,080 schedule records and time-expanded connections...</p>
              </div>
            )}

            {!isLoading && routeResponse && filteredItineraries.length === 0 && (
              <div className="empty-results-card">
                <Train size={42} className="empty-icon" />
                <h3>No Itineraries Found</h3>
                <p className="empty-desc">
                  {routeResponse.diagnostics ||
                    "No valid train connections match the requested parameters. Try increasing the maximum transfers or checking alternative dates."}
                </p>
              </div>
            )}

            {!isLoading &&
              filteredItineraries.map((itin) => (
                <ItineraryCard
                  key={itin.id}
                  itinerary={itin}
                  isSelected={selectedItinerary?.id === itin.id}
                  onSelect={() => setSelectedItineraryId(itin.id)}
                />
              ))}
          </div>

          <div className="map-view-col">
            <MapView
              itinerary={selectedItinerary}
              fromStation={fromStation}
              toStation={toStation}
            />
          </div>
        </section>
      </main>

      <footer className="footer-container">
        <p>
          RailRoute &bull; Indian Railways Offline Timetable Planner &bull; Dataset snapshot: August 8, 2016
          &bull; CC0 Public Domain Attribution: DataMeet, Sanjay Bhangar & Sajjad Anwar.
        </p>
      </footer>
    </div>
  );
};

export default App;
