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
  TrainFront,
  AlertCircle,
  GitBranch,
  CheckCircle2,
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

  // Direct trains ONLY by default (maxTransfers = 0).
  // Users can opt into connecting trains anytime via the journey mode toggle.
  const [includeConnecting, setIncludeConnecting] = useState<boolean>(false);
  const [minTransfer, setMinTransfer] = useState<number>(15);
  const [maxTransfers, setMaxTransfers] = useState<number>(2);
  const [sortBy, setSortBy] = useState<string>("departure");
  const [depWindow, setDepWindow] = useState<string>("all");
  const [filterJourneyType, setFilterJourneyType] = useState<"all" | "direct" | "one_tx" | "multi_tx">("all");
  const [showAdvanced, setShowAdvanced] = useState<boolean>(false);
  const [autoFallbackNotice, setAutoFallbackNotice] = useState<string | null>(null);

  // UI state
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [routeResponse, setRouteResponse] = useState<RouteResponse | null>(null);
  const [selectedItineraryId, setSelectedItineraryId] = useState<string | null>(null);

  const runSearch = async (overrides?: {
    withConnecting?: boolean;
    sort?: string;
    window?: string;
    minTx?: number;
    maxTx?: number;
  }) => {
    if (!fromStation || !toStation) {
      setError("Please select both origin and destination railway stations.");
      return;
    }
    if (fromStation.code === toStation.code) {
      setError("Origin and destination stations cannot be the same.");
      return;
    }

    const useConn = overrides?.withConnecting ?? includeConnecting;
    const effectiveMaxTx = useConn ? (overrides?.maxTx ?? maxTransfers) : 0;
    const activeSort = overrides?.sort ?? sortBy;
    const activeWindow = overrides?.window ?? depWindow;
    const activeMinTx = overrides?.minTx ?? minTransfer;

    setIsLoading(true);
    setError(null);
    setAutoFallbackNotice(null);

    try {
      let res = await getRoute({
        fromStation: fromStation.code,
        toStation: toStation.code,
        date,
        time,
        travelClass,
        quota,
        adults,
        children,
        minTransfer: activeMinTx,
        maxTransfers: effectiveMaxTx,
        sortBy: activeSort,
        depWindow: activeWindow,
      });

      // If Direct Trains Only returned 0 direct trains, automatically check connecting trains
      // so the user isn't stranded on routes without direct connectivity.
      if (!useConn && res.total_itineraries_found === 0) {
        const fallbackRes = await getRoute({
          fromStation: fromStation.code,
          toStation: toStation.code,
          date,
          time,
          travelClass,
          quota,
          adults,
          children,
          minTransfer: activeMinTx,
          maxTransfers: 2,
          sortBy: activeSort,
          depWindow: activeWindow,
        });
        if (fallbackRes.total_itineraries_found > 0) {
          res = fallbackRes;
          setAutoFallbackNotice(
            `No direct train found between ${fromStation.code} and ${toStation.code}. Showing ${fallbackRes.total_itineraries_found} verified connecting options.`
          );
        }
      }

      setRouteResponse(res);
      setFilterJourneyType("all");
      if (res.itineraries.length > 0) {
        setSelectedItineraryId(res.itineraries[0].id);
      } else {
        setSelectedItineraryId(null);
      }
    } catch (err: any) {
      setError(err.message || "Failed to search train schedules.");
      setRouteResponse(null);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runSearch();
  };

  const handleSwapStations = () => {
    const temp = fromStation;
    setFromStation(toStation);
    setToStation(temp);
  };

  const handleToggleConnecting = (enable: boolean) => {
    setIncludeConnecting(enable);
    if (fromStation && toStation) {
      runSearch({ withConnecting: enable });
    }
  };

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
        {/* Vande Bharat Command Deck Search Card */}
        <section className="search-section">
          <form className="booking-search-card" onSubmit={handleSubmit}>
            <div className="card-top-row">
              <div>
                <h2 className="card-title">Search Trains &amp; Fares</h2>
                <p className="card-subtitle">
                  Instant direct train lookup across 8,990 stations and 5,208 scheduled trains
                </p>
              </div>

              {/* Clean Segmented Mode Switch */}
              <div className="vb-mode-switch" role="group" aria-label="Journey mode">
                <button
                  type="button"
                  className={`vb-mode-btn ${!includeConnecting ? "active" : ""}`}
                  onClick={() => handleToggleConnecting(false)}
                >
                  <CheckCircle2 size={14} /> Direct Trains Only
                </button>
                <button
                  type="button"
                  className={`vb-mode-btn ${includeConnecting ? "active" : ""}`}
                  onClick={() => handleToggleConnecting(true)}
                >
                  <GitBranch size={14} /> + Connecting Trains
                </button>
              </div>
            </div>

            {/* Origin & Destination Stations */}
            <div className="stations-row">
              <StationAutocomplete
                label="From Station"
                placeholder="City or station code (e.g. New Delhi, NDLS)"
                selectedStation={fromStation}
                onSelectStation={setFromStation}
              />

              <button
                type="button"
                className="swap-button"
                onClick={handleSwapStations}
                title="Swap origin and destination"
                aria-label="Swap origin and destination"
              >
                <ArrowRightLeft size={18} />
              </button>

              <StationAutocomplete
                label="To Station"
                placeholder="City or station code (e.g. Muzaffarpur, MFP)"
                selectedStation={toStation}
                onSelectStation={setToStation}
              />
            </div>

            {/* Date, Time, Class, Quota, Passengers */}
            <div className="booking-details-grid">
              <div className="input-group">
                <label className="input-label">
                  <Calendar size={14} className="label-icon-accent" /> Journey Date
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
                  <Clock size={14} className="label-icon-accent" /> Depart After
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
                  <Layers size={14} className="label-icon-accent" /> Travel Class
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
                  <Shield size={14} className="label-icon-accent" /> Quota
                </label>
                <select
                  className="search-input select-styled"
                  value={quota}
                  onChange={(e) => setQuota(e.target.value)}
                >
                  <option value="GN">General (GN)</option>
                  <option value="Tatkal">Tatkal (TQ)</option>
                  <option value="Premium Tatkal">Premium Tatkal (PT)</option>
                  <option value="Ladies">Ladies (LD)</option>
                  <option value="Senior Citizen">Senior Citizen (SS)</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label">
                  <Users size={14} className="label-icon-accent" /> Passengers
                </label>
                <div className="passenger-inputs-wrap">
                  <select
                    className="passenger-select"
                    value={adults}
                    onChange={(e) => setAdults(Number(e.target.value))}
                    aria-label="Adult passengers"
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
                    aria-label="Child passengers"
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

            {/* Action Bar */}
            <div className="booking-action-bar">
              <button
                type="button"
                className="filter-toggle-pill"
                onClick={() => setShowAdvanced(!showAdvanced)}
              >
                <SlidersHorizontal size={14} /> Filters &amp; Sorting {showAdvanced ? "▲" : "▼"}
              </button>

              <button type="submit" className="booking-search-btn" disabled={isLoading}>
                <Search size={18} />
                {isLoading ? "Searching Trains..." : "Search Trains"}
              </button>
            </div>

            {/* Advanced Filters Drawer */}
            {showAdvanced && (
              <div className="advanced-filters-drawer">
                <div className="drawer-field">
                  <label>Sort Results By</label>
                  <select
                    value={sortBy}
                    onChange={(e) => {
                      const val = e.target.value;
                      setSortBy(val);
                      if (fromStation && toStation) runSearch({ sort: val });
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
                  <label>Departure Window</label>
                  <select
                    value={depWindow}
                    onChange={(e) => {
                      const val = e.target.value;
                      setDepWindow(val);
                      if (fromStation && toStation) runSearch({ window: val });
                    }}
                    className="drawer-select"
                  >
                    <option value="all">Any Time (00:00 – 24:00)</option>
                    <option value="early_morning">Early Morning (00:00 – 06:00)</option>
                    <option value="morning">Morning (06:00 – 12:00)</option>
                    <option value="afternoon">Afternoon (12:00 – 18:00)</option>
                    <option value="evening">Evening &amp; Night (18:00 – 24:00)</option>
                  </select>
                </div>

                {includeConnecting && (
                  <>
                    <div className="drawer-field">
                      <label>Max Connecting Transfers</label>
                      <select
                        value={maxTransfers}
                        onChange={(e) => {
                          const val = Number(e.target.value);
                          setMaxTransfers(val);
                          if (fromStation && toStation) runSearch({ maxTx: val });
                        }}
                        className="drawer-select"
                      >
                        <option value={1}>Up to 1 Transfer</option>
                        <option value={2}>Up to 2 Transfers</option>
                      </select>
                    </div>

                    <div className="drawer-field">
                      <label>Min Transfer Buffer</label>
                      <select
                        value={minTransfer}
                        onChange={(e) => {
                          const val = Number(e.target.value);
                          setMinTransfer(val);
                          if (fromStation && toStation) runSearch({ minTx: val });
                        }}
                        className="drawer-select"
                      >
                        <option value={15}>15 minutes (Minimum)</option>
                        <option value={30}>30 minutes</option>
                        <option value={45}>45 minutes</option>
                        <option value={60}>60 minutes</option>
                      </select>
                    </div>
                  </>
                )}
              </div>
            )}
          </form>
        </section>

        {error && (
          <div className="error-alert" role="alert">
            <AlertCircle size={20} />
            <span>{error}</span>
          </div>
        )}

        {autoFallbackNotice && (
          <div className="info-alert" role="status">
            <GitBranch size={18} />
            <span>{autoFallbackNotice}</span>
          </div>
        )}

        {/* Main 2-Column Results + Corridor Map */}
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
                      {routeResponse.total_itineraries_found} Train
                      {routeResponse.total_itineraries_found !== 1 ? "s" : ""} Found &bull;{" "}
                      {routeResponse.requested_date} &bull; Class: {routeResponse.requested_class} &bull;{" "}
                      Quota: {routeResponse.requested_quota}
                    </span>
                  </div>

                  {/* Quick inline sort control */}
                  <div className="quick-sort-box">
                    <label htmlFor="quick-sort" className="sr-only">Sort trains</label>
                    <select
                      id="quick-sort"
                      className="quick-sort-select"
                      value={sortBy}
                      onChange={(e) => {
                        const val = e.target.value;
                        setSortBy(val);
                        if (fromStation && toStation) runSearch({ sort: val });
                      }}
                    >
                      <option value="departure">Sort: Earliest Departure</option>
                      <option value="arrival">Sort: Earliest Arrival</option>
                      <option value="duration">Sort: Fastest</option>
                      <option value="fare">Sort: Lowest Fare</option>
                    </select>
                  </div>
                </div>

                {/* Filter Tabs (only show connecting tabs when connecting trains exist) */}
                {allItins.length > 0 && routeResponse.connecting_itineraries_count > 0 && (
                  <div className="journey-tabs-bar">
                    <button
                      type="button"
                      className={`j-tab ${filterJourneyType === "all" ? "active" : ""}`}
                      onClick={() => setFilterJourneyType("all")}
                    >
                      All ({allItins.length})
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
                    {allItins.some((i) => i.transfers_count > 1) && (
                      <button
                        type="button"
                        className={`j-tab ${filterJourneyType === "multi_tx" ? "active" : ""}`}
                        onClick={() => setFilterJourneyType("multi_tx")}
                      >
                        2+ Transfers ({allItins.filter((i) => i.transfers_count > 1).length})
                      </button>
                    )}
                  </div>
                )}
              </div>
            )}

            {isLoading && (
              <div className="loading-state">
                <div className="spinner" />
                <h3>Scanning Scheduled Trains...</h3>
                <p>Checking station timetables, verifying departure times, and computing class fares.</p>
              </div>
            )}

            {!isLoading && routeResponse && filteredItineraries.length === 0 && (
              <div className="empty-results-card">
                <TrainFront size={44} className="empty-icon" />
                <h3>No Trains Match Your Filters</h3>
                <p className="empty-desc">
                  {routeResponse.diagnostics ||
                    "No valid scheduled services matched your selected class or departure window."}
                </p>
                {!includeConnecting && (
                  <button
                    type="button"
                    className="vb-fallback-btn"
                    onClick={() => handleToggleConnecting(true)}
                  >
                    <GitBranch size={15} /> Search Connecting Trains Instead
                  </button>
                )}
              </div>
            )}

            {!isLoading && !routeResponse && (
              <div className="welcome-prompt-card">
                <div className="welcome-badge-icon">
                  <TrainFront size={36} color="#ffffff" />
                </div>
                <h3>Plan Your Indian Railways Journey</h3>
                <p>
                  Select your Origin and Destination stations above to view direct trains, accurate
                  scheduled departure &amp; arrival timings, class-wise telescopic fares, and live track geometry.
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

          <aside className="map-view-col">
            <MapView
              itinerary={selectedItinerary}
              fromStation={fromStation}
              toStation={toStation}
            />
          </aside>
        </section>
      </main>

      <footer className="footer-container">
        <p>
          RailRoute &bull; Indian Railways Journey Planner &bull; Offline Timetable Snapshot: Aug 8, 2016
          &bull; DataMeet (CC0 1.0)
        </p>
      </footer>
    </div>
  );
};

export default App;
