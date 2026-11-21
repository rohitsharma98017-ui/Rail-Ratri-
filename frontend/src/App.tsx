import React, { useState } from "react";
import { Header } from "./components/Header";
import { StationAutocomplete } from "./components/StationAutocomplete";
import { ItineraryCard } from "./components/ItineraryCard";
import { MapView } from "./components/MapView";
import type { RouteResponse, StationSearchResult } from "./types";
import { getRoute } from "./api/client";
import {
  ArrowRightLeft,
  Search,
  Calendar,
  Clock,
  Users,
  Shield,
  Layers,
  SlidersHorizontal,
  ArrowUpDown,
  Train,
  AlertCircle,
} from "lucide-react";

export const App: React.FC = () => {
  const [fromStation, setFromStation] = useState<StationSearchResult | null>(null);
  const [toStation, setToStation] = useState<StationSearchResult | null>(null);
  const [date, setDate] = useState<string>(new Date().toISOString().split("T")[0]);
  const [time, setTime] = useState<string>("00:00");
  const [travelClass, setTravelClass] = useState<string>("ALL");
  const [quota, setQuota] = useState<string>("GN");
  const [adults, setAdults] = useState<number>(1);
  const [children, setChildren] = useState<number>(0);

  // Filters & Sorting
  const [minTransfer, setMinTransfer] = useState<number>(15);
  const [maxTransfers, setMaxTransfers] = useState<number>(2);
  const [sortBy, setSortBy] = useState<string>("departure");
  const [depWindow, setDepWindow] = useState<string>("all");
  const [filterJourneyType, setFilterJourneyType] = useState<"all" | "direct" | "one_tx" | "multi_tx">("all");
  const [showAdvanced, setShowAdvanced] = useState<boolean>(false);

  // UI state
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [routeResponse, setRouteResponse] = useState<RouteResponse | null>(null);
  const [selectedItineraryId, setSelectedItineraryId] = useState<string | null>(null);

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!fromStation || !toStation) {
      setError("Please select both origin and destination stations.");
      return;
    }
    if (fromStation.code === toStation.code) {
      setError("Origin and destination stations cannot be the same.");
      return;
    }

    setIsLoading(true);
    setError(null);
    try {
      const res = await getRoute({
        fromStation: fromStation.code,
        toStation: toStation.code,
        date: date,
        time: time,
        travelClass: travelClass,
        quota: quota,
        adults: adults,
        children: children,
        minTransfer: minTransfer,
        maxTransfers: maxTransfers,
        sortBy: sortBy,
        depWindow: depWindow,
      });
      setRouteResponse(res);
      if (res.itineraries.length > 0) {
        setSelectedItineraryId(res.itineraries[0].id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to search train connections.");
      setRouteResponse(null);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSwapStations = () => {
    const temp = fromStation;
    setFromStation(toStation);
    setToStation(temp);
  };

  // Filter itineraries by Journey Type tab
  const allItins = routeResponse?.itineraries || [];
  const filteredItineraries = allItins.filter((it) => {
    if (filterJourneyType === "direct") return it.is_direct;
    if (filterJourneyType === "one_tx") return it.transfers_count === 1;
    if (filterJourneyType === "multi_tx") return it.transfers_count > 1;
    return true;
  });

  const selectedItinerary =
    allItins.find((it) => it.id === selectedItineraryId) ||
    filteredItineraries[0] ||
    null;

  return (
    <div className="app-layout">
      <Header />

      <main className="main-content">
        {/* Railway Booking-Style Search Hero */}
        <section className="search-section">
          <form className="booking-search-card" onSubmit={handleSearch}>
            <div className="card-top-row">
              <span className="card-title">Book Train Tickets & Plan Journeys</span>
              <span className="card-subtitle">Official Offline Timetable & Authentic Telescopic Fares</span>
            </div>

            {/* Stations Row */}
            <div className="stations-row">
              <StationAutocomplete
                label="From Station"
                placeholder="Enter city or code (e.g. New Delhi, NDLS)"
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
                label="To Station"
                placeholder="Enter city or code (e.g. Muzaffarpur, MFP)"
                selectedStation={toStation}
                onSelectStation={setToStation}
              />
            </div>

            {/* Date, Time, Class, Quota, Passengers Row */}
            <div className="booking-details-grid">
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
                  <Clock size={15} /> Departure Time
                </label>
                <input
                  type="time"
                  className="search-input"
                  value={time}
                  onChange={(e) => setTime(e.target.value)}
                />
              </div>

              <div className="input-group">
                <label className="input-label">
                  <Layers size={15} /> Travel Class
                </label>
                <select
                  className="search-input select-styled"
                  value={travelClass}
                  onChange={(e) => setTravelClass(e.target.value)}
                >
                  <option value="ALL">All Classes</option>
                  <option value="1A">1A — AC First Class</option>
                  <option value="2A">2A — AC 2 Tier</option>
                  <option value="3A">3A — AC 3 Tier</option>
                  <option value="3E">3E — AC 3 Economy</option>
                  <option value="SL">SL — Sleeper Class</option>
                  <option value="CC">CC — AC Chair Car</option>
                  <option value="EC">EC — Executive Chair Car</option>
                  <option value="2S">2S — Second Sitting</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label">
                  <Shield size={15} /> Quota
                </label>
                <select
                  className="search-input select-styled"
                  value={quota}
                  onChange={(e) => setQuota(e.target.value)}
                >
                  <option value="GN">General Quota (GN)</option>
                  <option value="Tatkal">Tatkal Quota (TQ)</option>
                  <option value="Premium Tatkal">Premium Tatkal (PT)</option>
                  <option value="Ladies">Ladies Quota (LD)</option>
                  <option value="Senior Citizen">Senior Citizen (SS)</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label">
                  <Users size={15} /> Passengers
                </label>
                <div className="passenger-inputs-wrap">
                  <select
                    className="passenger-select"
                    value={adults}
                    onChange={(e) => setAdults(Number(e.target.value))}
                  >
                    {[1, 2, 3, 4, 5, 6].map((num) => (
                      <option key={num} value={num}>
                        {num} Adult{num > 1 ? "s" : ""}
                      </option>
                    ))}
                  </select>
                  <select
                    className="passenger-select"
                    value={children}
                    onChange={(e) => setChildren(Number(e.target.value))}
                  >
                    {[0, 1, 2, 3, 4].map((num) => (
                      <option key={num} value={num}>
                        {num} Child{num !== 1 ? "ren" : ""}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {/* Filter Toggle & Submit Button */}
            <div className="booking-action-bar">
              <button
                type="button"
                className="filter-toggle-pill"
                onClick={() => setShowAdvanced(!showAdvanced)}
              >
                <SlidersHorizontal size={14} /> Connection & Sort Filters {showAdvanced ? "▲" : "▼"}
              </button>

              <button type="submit" className="booking-search-btn" disabled={isLoading}>
                <Search size={18} /> {isLoading ? "Searching Schedules..." : "Search Trains & Fares"}
              </button>
            </div>

            {/* Advanced Filters Drawer */}
            {showAdvanced && (
              <div className="advanced-filters-drawer">
                <div className="drawer-field">
                  <label>Sort By:</label>
                  <select
                    value={sortBy}
                    onChange={(e) => {
                      setSortBy(e.target.value);
                      if (fromStation && toStation) handleSearch();
                    }}
                    className="drawer-select"
                  >
                    <option value="departure">Earliest Departure</option>
                    <option value="arrival">Earliest Arrival</option>
                    <option value="duration">Fastest Journey</option>
                    <option value="fare">Lowest Fare</option>
                    <option value="transfers">Fewest Transfers</option>
                    <option value="distance">Shortest Distance</option>
                  </select>
                </div>

                <div className="drawer-field">
                  <label>Departure Time Window:</label>
                  <select
                    value={depWindow}
                    onChange={(e) => {
                      setDepWindow(e.target.value);
                      if (fromStation && toStation) handleSearch();
                    }}
                    className="drawer-select"
                  >
                    <option value="all">Any Time (00:00 - 24:00)</option>
                    <option value="early_morning">Early Morning (00:00 - 06:00)</option>
                    <option value="morning">Morning (06:00 - 12:00)</option>
                    <option value="afternoon">Afternoon (12:00 - 18:00)</option>
                    <option value="evening">Evening & Night (18:00 - 24:00)</option>
                  </select>
                </div>

                <div className="drawer-field">
                  <label>Max Allowed Transfers:</label>
                  <select
                    value={maxTransfers}
                    onChange={(e) => setMaxTransfers(Number(e.target.value))}
                    className="drawer-select"
                  >
                    <option value={0}>Direct Trains Only</option>
                    <option value={1}>Up to 1 Transfer</option>
                    <option value={2}>Up to 2 Transfers</option>
                  </select>
                </div>

                <div className="drawer-field">
                  <label>Min Transfer Buffer:</label>
                  <select
                    value={minTransfer}
                    onChange={(e) => setMinTransfer(Number(e.target.value))}
                    className="drawer-select"
                  >
                    <option value={15}>15 minutes (Standard)</option>
                    <option value={30}>30 minutes</option>
                    <option value={45}>45 minutes</option>
                    <option value={60}>60 minutes</option>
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

        {/* Results Layout */}
        <section className="results-container">
          <div className="results-list-col">
            {routeResponse && (
              <div className="results-header-card">
                <div className="results-title-row">
                  <div>
                    <h2 className="route-headline">
                      {routeResponse.from_station_name} ({routeResponse.from_station_code}) &rarr;{" "}
                      {routeResponse.to_station_name} ({routeResponse.to_station_code})
                    </h2>
                    <span className="route-meta-sub">
                      {routeResponse.total_itineraries_found} Trains & Connections Found &bull;{" "}
                      {routeResponse.requested_date} &bull; Class: {routeResponse.requested_class} &bull; Quota: {routeResponse.requested_quota}
                    </span>
                  </div>

                  <div className="sort-indicator">
                    <ArrowUpDown size={14} /> Sorted by: <strong>{sortBy.replace("_", " ")}</strong>
                  </div>
                </div>

                {/* Filter Tabs */}
                {allItins.length > 0 && (
                  <div className="journey-tabs-bar">
                    <button
                      type="button"
                      className={`j-tab ${filterJourneyType === "all" ? "active" : ""}`}
                      onClick={() => setFilterJourneyType("all")}
                    >
                      All Trains ({allItins.length})
                    </button>
                    <button
                      type="button"
                      className={`j-tab ${filterJourneyType === "direct" ? "active" : ""}`}
                      onClick={() => setFilterJourneyType("direct")}
                    >
                      Direct ({routeResponse.direct_itineraries_count})
                    </button>
                    <button
                      type="button"
                      className={`j-tab ${filterJourneyType === "one_tx" ? "active" : ""}`}
                      onClick={() => setFilterJourneyType("one_tx")}
                    >
                      1 Transfer ({allItins.filter((i) => i.transfers_count === 1).length})
                    </button>
                    <button
                      type="button"
                      className={`j-tab ${filterJourneyType === "multi_tx" ? "active" : ""}`}
                      onClick={() => setFilterJourneyType("multi_tx")}
                    >
                      Multi-Transfer ({allItins.filter((i) => i.transfers_count > 1).length})
                    </button>
                  </div>
                )}
              </div>
            )}

            {isLoading && (
              <div className="loading-state">
                <div className="spinner"></div>
                <h3>Scanning Indian Railways Schedules...</h3>
                <p>Searching 417,080 stop events, calculating telescopic fares, and verifying transfer buffers.</p>
              </div>
            )}

            {!isLoading && routeResponse && filteredItineraries.length === 0 && (
              <div className="empty-results-card">
                <Train size={44} className="empty-icon" />
                <h3>No Matching Itineraries Found</h3>
                <p className="empty-desc">
                  {routeResponse.diagnostics ||
                    "No valid train connections match your selected class, departure window, or transfer limit. Try selecting 'All Classes', widening the departure window, or allowing up to 2 transfers."}
                </p>
              </div>
            )}

            {!isLoading && !routeResponse && (
              <div className="welcome-prompt-card">
                <Train size={48} className="welcome-icon" />
                <h3>Welcome to RailRoute</h3>
                <p>
                  Enter origin and destination railway stations above to search real scheduled trains, 
                  accurate telescopic passenger fares, and time-aware connecting itineraries.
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
          RailRoute &bull; Complete Indian Railways Train Search &amp; Fare Engine &bull;
          Offline Timetable Snapshot: August 8, 2016 &bull; Attribution: DataMeet (CC0 1.0 Universal)
        </p>
      </footer>
    </div>
  );
};

export default App;
