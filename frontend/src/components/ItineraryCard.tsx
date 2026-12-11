import React, { useState } from "react";
import type { Itinerary, Leg, ClassFareInfo } from "../types";
import {
  TrainFront,
  Clock,
  ChevronDown,
  ChevronUp,
  Zap,
  Repeat,
  AlertCircle,
  ExternalLink,
  Receipt,
  Route,
} from "lucide-react";
import { FullRouteModal } from "./FullRouteModal";

interface Props {
  itinerary: Itinerary;
  isSelected: boolean;
  onSelect: () => void;
}

function getDayOffsetLabel(depDateStr: string, arrDateStr: string): string | null {
  const dep = new Date(`${depDateStr}T00:00:00`);
  const arr = new Date(`${arrDateStr}T00:00:00`);
  const diffDays = Math.round((arr.getTime() - dep.getTime()) / (1000 * 60 * 60 * 24));
  return diffDays > 0 ? `+${diffDays}d` : null;
}

export const ItineraryCard: React.FC<Props> = ({ itinerary, isSelected, onSelect }) => {
  const [expandedLegs, setExpandedLegs] = useState<Record<number, boolean>>({});
  const [selectedClass, setSelectedClass] = useState<string>(
    itinerary.fares.length > 0 ? itinerary.fares[0].travel_class : ""
  );
  const [showFareBreakup, setShowFareBreakup] = useState<boolean>(false);
  const [modalTrain, setModalTrain] = useState<{ number: string; name: string } | null>(null);

  const toggleLegStops = (idx: number, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedLegs((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const primaryLeg = itinerary.legs[0];
  const dayOffsetBadge = getDayOffsetLabel(itinerary.departure_date, itinerary.arrival_date);

  const activeFare: ClassFareInfo | undefined =
    itinerary.fares.find((f) => f.travel_class === selectedClass) || itinerary.fares[0];

  return (
    <article
      className={`vb-train-card ${isSelected ? "card-selected" : ""}`}
      onClick={onSelect}
    >
      {/* Top Aerodynamic Train Identity Strip */}
      <div className="vb-card-topbar">
        <div className="vb-train-identity">
          {itinerary.is_direct && primaryLeg ? (
            <>
              <span className="vb-train-num-badge">{primaryLeg.train_number}</span>
              <h3 className="vb-train-name">{primaryLeg.train_name}</h3>
              <span className="vb-train-type-chip">{primaryLeg.train_type || "Express"}</span>
            </>
          ) : (
            <>
              <span className="vb-tx-badge">
                <Repeat size={13} /> {itinerary.transfers_count} Transfer
                {itinerary.transfers_count > 1 ? "s" : ""}
              </span>
              <h3 className="vb-train-name">
                {itinerary.legs.map((l) => l.train_number).join(" → ")} Connecting Journey
              </h3>
            </>
          )}
        </div>

        <div className="vb-topbar-badges">
          {itinerary.is_fastest && (
            <span className="vb-badge vb-badge-fastest">
              <Zap size={12} /> Fastest
            </span>
          )}
          {itinerary.is_direct ? (
            <span className="vb-badge vb-badge-direct">Direct Train</span>
          ) : (
            <span className="vb-badge vb-badge-connecting">
              Via {itinerary.transfers.map((t) => t.station_code).join(", ")}
            </span>
          )}
          {itinerary.is_direct && primaryLeg && (
            <button
              type="button"
              className="vb-route-link-btn"
              onClick={(e) => {
                e.stopPropagation();
                setModalTrain({ number: primaryLeg.train_number, name: primaryLeg.train_name });
              }}
            >
              <Route size={13} /> View Schedule
            </button>
          )}
        </div>
      </div>

      {/* Main High-Contrast Journey Timeline */}
      <div className="vb-timeline-grid">
        <div className="vb-station-col">
          <div className="vb-time-big">{itinerary.departure_time}</div>
          <div className="vb-station-line">
            <span className="vb-st-code">{itinerary.from_station_code}</span>
            <span className="vb-st-name">{itinerary.from_station_name}</span>
          </div>
          <div className="vb-date-pill">{itinerary.departure_date}</div>
        </div>

        <div className="vb-corridor-col">
          <div className="vb-duration-pill">
            <Clock size={13} /> {itinerary.total_duration_formatted}
          </div>
          <div className="vb-rail-track" aria-hidden="true">
            <span className="vb-track-node start" />
            <span className="vb-track-rail" />
            {itinerary.transfers.map((tx) => (
              <span key={tx.station_code} className="vb-track-tx-node" title={`Transfer at ${tx.station_name}`} />
            ))}
            <span className="vb-track-rail" />
            <span className="vb-track-node end" />
          </div>
          <div className="vb-corridor-meta">
            {itinerary.total_distance_formatted !== "Distance unavailable" && (
              <span>{itinerary.total_distance_formatted}</span>
            )}
            <span>&bull;</span>
            <span>
              {itinerary.is_direct
                ? `${primaryLeg?.intermediate_stops_count ?? 0} halts`
                : `${itinerary.transfers_count} change`}
            </span>
          </div>
        </div>

        <div className="vb-station-col align-end">
          <div className="vb-time-row-end">
            <span className="vb-time-big">{itinerary.arrival_time}</span>
            {dayOffsetBadge && <span className="vb-day-offset">{dayOffsetBadge}</span>}
          </div>
          <div className="vb-station-line align-end">
            <span className="vb-st-name">{itinerary.to_station_name}</span>
            <span className="vb-st-code">{itinerary.to_station_code}</span>
          </div>
          <div className="vb-date-pill">{itinerary.arrival_date}</div>
        </div>
      </div>

      {/* Connecting Legs Breakdown (only rendered when multi-leg OR expanded) */}
      {!itinerary.is_direct ? (
        <div className="legs-container">
          {itinerary.legs.map((leg: Leg, idx: number) => {
            const isExpanded = !!expandedLegs[idx];
            const tx = idx < itinerary.transfers.length ? itinerary.transfers[idx] : null;
            return (
              <div key={`${leg.train_number}-${idx}`} className="leg-block">
                <div className="leg-main">
                  <div className="train-meta">
                    <div className="train-title">
                      <TrainFront size={15} className="train-icon" />
                      <strong>{leg.train_number}</strong>
                      <span className="train-name-text">{leg.train_name}</span>
                      <span className="train-type-pill">{leg.train_type || "Exp"}</span>
                    </div>
                    <div className="leg-timing-summary">
                      <span>{leg.from_station_code} ({leg.departure_time})</span>
                      <span>&rarr;</span>
                      <span>{leg.to_station_code} ({leg.arrival_time})</span>
                      <span className="leg-duration-pill">{leg.duration_formatted}</span>
                      {leg.distance_formatted !== "Distance unavailable" && (
                        <span className="leg-distance-pill">{leg.distance_formatted}</span>
                      )}
                    </div>
                  </div>
                  <div className="leg-actions">
                    <button
                      type="button"
                      className="view-route-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        setModalTrain({ number: leg.train_number, name: leg.train_name });
                      }}
                    >
                      <Route size={13} /> Full Route
                    </button>
                    {leg.intermediate_stops_count > 0 && (
                      <button
                        type="button"
                        className="stops-toggle-btn"
                        onClick={(e) => toggleLegStops(idx, e)}
                      >
                        {isExpanded ? (
                          <>
                            <ChevronUp size={13} /> Hide halts
                          </>
                        ) : (
                          <>
                            <ChevronDown size={13} /> {leg.intermediate_stops_count} halts
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </div>

                {isExpanded && leg.intermediate_stops.length > 0 && (
                  <div className="stops-accordion">
                    <table className="stops-table">
                      <thead>
                        <tr>
                          <th>Station</th>
                          <th>Code</th>
                          <th>Arr</th>
                          <th>Dep</th>
                          <th>Halt</th>
                          <th>Day</th>
                        </tr>
                      </thead>
                      <tbody>
                        {leg.intermediate_stops.map((stop, sIdx) => (
                          <tr key={`${stop.station_code}-${sIdx}`}>
                            <td>{stop.station_name}</td>
                            <td><code>{stop.station_code}</code></td>
                            <td>{stop.arrival_time}</td>
                            <td>{stop.departure_time}</td>
                            <td>{stop.halt_duration_formatted}</td>
                            <td>Day {stop.day}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {tx && (
                  <div className="transfer-banner">
                    <AlertCircle size={15} className="tx-icon" />
                    <div className="tx-details">
                      Transfer at <strong>{tx.station_name} ({tx.station_code})</strong>
                      <span className="tx-wait-pill">Layover: {tx.waiting_formatted}</span>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      ) : (
        primaryLeg &&
        primaryLeg.intermediate_stops_count > 0 && (
          <div className="vb-direct-halts-row" onClick={(e) => e.stopPropagation()}>
            <button
              type="button"
              className="stops-toggle-btn"
              onClick={(e) => toggleLegStops(0, e)}
            >
              {expandedLegs[0] ? (
                <>
                  <ChevronUp size={14} /> Hide {primaryLeg.intermediate_stops_count} intermediate halts
                </>
              ) : (
                <>
                  <ChevronDown size={14} /> Show {primaryLeg.intermediate_stops_count} intermediate halts
                </>
              )}
            </button>
            {expandedLegs[0] && (
              <div className="stops-accordion">
                <table className="stops-table">
                  <thead>
                    <tr>
                      <th>Station</th>
                      <th>Code</th>
                      <th>Arrival</th>
                      <th>Departure</th>
                      <th>Halt</th>
                      <th>Day</th>
                    </tr>
                  </thead>
                  <tbody>
                    {primaryLeg.intermediate_stops.map((stop, sIdx) => (
                      <tr key={`${stop.station_code}-${sIdx}`}>
                        <td>{stop.station_name}</td>
                        <td><code>{stop.station_code}</code></td>
                        <td>{stop.arrival_time}</td>
                        <td>{stop.departure_time}</td>
                        <td>{stop.halt_duration_formatted}</td>
                        <td>Day {stop.day}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )
      )}

      {/* Vande Bharat Class & Telescopic Fare Selector */}
      {itinerary.fares.length > 0 && (
        <div className="fare-selector-section" onClick={(e) => e.stopPropagation()}>
          <div className="fare-selector-header">
            <span className="fare-section-title">Classes &amp; Estimated Fares</span>
            {activeFare && (
              <button
                type="button"
                className="fare-breakup-toggle"
                onClick={() => setShowFareBreakup(!showFareBreakup)}
              >
                <Receipt size={13} /> {showFareBreakup ? "Hide Fare Breakup" : "Fare Breakup"}
              </button>
            )}
          </div>

          <div className="class-cards-grid">
            {itinerary.fares.map((f) => {
              const isActive = f.travel_class === selectedClass;
              return (
                <button
                  type="button"
                  key={f.travel_class}
                  className={`class-fare-card ${isActive ? "active" : ""}`}
                  onClick={() => setSelectedClass(f.travel_class)}
                >
                  <div className="class-card-top">
                    <span className="class-code-tag">{f.travel_class}</span>
                    <span className="class-fare-amount">₹{f.total_fare.toLocaleString("en-IN")}</span>
                  </div>
                  <span className="class-full-name">{f.class_name}</span>
                  <span className="class-fare-note">
                    {f.adults_count > 1 || f.children_count > 0
                      ? `${f.adults_count}A${f.children_count > 0 ? `+${f.children_count}C` : ""} Total`
                      : "Per Adult"}
                  </span>
                </button>
              );
            })}
          </div>

          {showFareBreakup && activeFare && (
            <div className="fare-breakup-card">
              <div className="breakup-title">
                <span>
                  {activeFare.class_name} ({activeFare.travel_class})
                </span>
                <span className="fare-type-tag">{activeFare.fare_type}</span>
              </div>
              <div className="breakup-grid">
                <div className="breakup-row">
                  <span>Base Telescopic Fare ({activeFare.distance_km} km)</span>
                  <span>₹{activeFare.breakup.base_fare}</span>
                </div>
                <div className="breakup-row">
                  <span>Reservation Charge</span>
                  <span>₹{activeFare.breakup.reservation_charge}</span>
                </div>
                {activeFare.breakup.superfast_surcharge > 0 && (
                  <div className="breakup-row">
                    <span>Superfast Surcharge</span>
                    <span>₹{activeFare.breakup.superfast_surcharge}</span>
                  </div>
                )}
                {activeFare.breakup.tatkal_charge > 0 && (
                  <div className="breakup-row highlight-tatkal">
                    <span>Tatkal Surcharge</span>
                    <span>₹{activeFare.breakup.tatkal_charge}</span>
                  </div>
                )}
                {activeFare.breakup.gst_amount > 0 && (
                  <div className="breakup-row">
                    <span>GST (5% AC)</span>
                    <span>₹{activeFare.breakup.gst_amount}</span>
                  </div>
                )}
                <div className="breakup-row total-row">
                  <span>
                    Total Party Fare ({activeFare.adults_count}A
                    {activeFare.children_count > 0 ? `, ${activeFare.children_count}C` : ""})
                  </span>
                  <span className="total-amount">₹{activeFare.total_fare.toLocaleString("en-IN")}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Availability & IRCTC Booking Bar */}
      <div className="availability-section" onClick={(e) => e.stopPropagation()}>
        <div className="avail-status-block">
          <span className="avail-indicator dot-gray" />
          <span className="avail-text">{itinerary.availability.message}</span>
        </div>
        <a
          href={itinerary.availability.booking_url}
          target="_blank"
          rel="noopener noreferrer"
          className="irctc-book-btn"
        >
          Check &amp; Book on IRCTC <ExternalLink size={13} />
        </a>
      </div>

      {modalTrain && (
        <FullRouteModal
          trainNumber={modalTrain.number}
          trainName={modalTrain.name}
          onClose={() => setModalTrain(null)}
        />
      )}
    </article>
  );
};
