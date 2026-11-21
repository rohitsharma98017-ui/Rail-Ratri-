import React, { useState } from "react";
import type { Itinerary, Leg, ClassFareInfo } from "../types";
import {
  Train,
  Clock,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Zap,
  Repeat,
  Calendar,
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

  const getTransferBadge = () => {
    if (itinerary.is_direct) {
      return <span className="tag tag-direct">Direct Train</span>;
    }
    if (itinerary.transfers_count === 1) {
      return <span className="tag tag-one-tx">1 Transfer</span>;
    }
    return <span className="tag tag-multi-tx">{itinerary.transfers_count} Transfers</span>;
  };

  // Find fare object matching selected class
  const activeFare: ClassFareInfo | undefined =
    itinerary.fares.find((f) => f.travel_class === selectedClass) || itinerary.fares[0];

  return (
    <div
      className={`itinerary-card ${isSelected ? "card-selected" : ""}`}
      onClick={onSelect}
    >
      <div className="card-header">
        <div className="header-badges">
          {getTransferBadge()}
          {itinerary.is_fastest && (
            <span className="tag tag-fastest">
              <Zap size={13} /> Fastest Route
            </span>
          )}
          {itinerary.is_fewest_transfers && !itinerary.is_direct && (
            <span className="tag tag-fewest">
              <Repeat size={13} /> Fewest Transfers
            </span>
          )}
        </div>
        <div className="header-right-meta">
          <span className="distance-badge">{itinerary.total_distance_formatted}</span>
          <span className="duration-badge">
            <Clock size={15} /> {itinerary.total_duration_formatted}
          </span>
        </div>
      </div>

      <div className="journey-summary">
        <div className="time-station-block">
          <span className="time-display">{itinerary.departure_time}</span>
          <span className="station-code-text">{itinerary.from_station_code}</span>
          <span className="station-name-sub">{itinerary.from_station_name}</span>
          <span className="date-sub">
            <Calendar size={12} /> {itinerary.departure_date}
          </span>
        </div>

        <div className="duration-connector">
          <div className="connector-line">
            <span className="connector-dot start-dot"></span>
            <span className="connector-arrow">
              <ArrowRight size={18} />
            </span>
            <span className="connector-dot end-dot"></span>
          </div>
          <span className="connector-label">
            {itinerary.is_direct ? "Non-stop Service" : `${itinerary.transfers_count} Transfer(s)`}
          </span>
        </div>

        <div className="time-station-block text-right">
          <span className="time-display">{itinerary.arrival_time}</span>
          <span className="station-code-text">{itinerary.to_station_code}</span>
          <span className="station-name-sub">{itinerary.to_station_name}</span>
          <span className="date-sub">
            <Calendar size={12} /> {itinerary.arrival_date}
          </span>
        </div>
      </div>

      {/* Class & Fare Selector */}
      {itinerary.fares.length > 0 && (
        <div className="fare-selector-section" onClick={(e) => e.stopPropagation()}>
          <div className="fare-selector-header">
            <span className="fare-section-title">Available Travel Classes & Fares:</span>
            {activeFare && (
              <button
                type="button"
                className="fare-breakup-toggle"
                onClick={() => setShowFareBreakup(!showFareBreakup)}
              >
                <Receipt size={13} /> {showFareBreakup ? "Hide Breakup" : "View Fare Breakup"}
              </button>
            )}
          </div>

          <div className="class-cards-grid">
            {itinerary.fares.map((f) => {
              const isActive = f.travel_class === selectedClass;
              return (
                <div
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
                      ? `${f.adults_count} Adult${f.adults_count > 1 ? "s" : ""}${
                          f.children_count > 0 ? `, ${f.children_count} Child` : ""
                        }`
                      : "Per Adult"}
                  </span>
                </div>
              );
            })}
          </div>

          {showFareBreakup && activeFare && (
            <div className="fare-breakup-card">
              <div className="breakup-title">
                Fare Breakdown for <strong>{activeFare.class_name} ({activeFare.travel_class})</strong>
                <span className="fare-type-tag">{activeFare.fare_type}</span>
              </div>
              <div className="breakup-grid">
                <div className="breakup-row">
                  <span>Base Distance Fare ({activeFare.distance_km} km):</span>
                  <span>₹{activeFare.breakup.base_fare}</span>
                </div>
                <div className="breakup-row">
                  <span>Reservation Charge:</span>
                  <span>₹{activeFare.breakup.reservation_charge}</span>
                </div>
                {activeFare.breakup.superfast_surcharge > 0 && (
                  <div className="breakup-row">
                    <span>Superfast Surcharge:</span>
                    <span>₹{activeFare.breakup.superfast_surcharge}</span>
                  </div>
                )}
                {activeFare.breakup.tatkal_charge > 0 && (
                  <div className="breakup-row highlight-tatkal">
                    <span>Tatkal Surcharge:</span>
                    <span>₹{activeFare.breakup.tatkal_charge}</span>
                  </div>
                )}
                {activeFare.breakup.gst_amount > 0 && (
                  <div className="breakup-row">
                    <span>Goods & Services Tax (GST 5%):</span>
                    <span>₹{activeFare.breakup.gst_amount}</span>
                  </div>
                )}
                <div className="breakup-row total-row">
                  <span>Total Party Fare ({activeFare.adults_count}A{activeFare.children_count > 0 ? `, ${activeFare.children_count}C` : ""}):</span>
                  <span className="total-amount">₹{activeFare.total_fare.toLocaleString("en-IN")}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Seat Availability & IRCTC Booking Section */}
      <div className="availability-section" onClick={(e) => e.stopPropagation()}>
        <div className="avail-status-block">
          <span className="avail-indicator dot-gray"></span>
          <span className="avail-text">
            {itinerary.availability.message}
          </span>
        </div>
        <a
          href={itinerary.availability.booking_url}
          target="_blank"
          rel="noopener noreferrer"
          className="irctc-book-btn"
        >
          Book on IRCTC <ExternalLink size={13} />
        </a>
      </div>

      {/* Legs Details */}
      <div className="legs-container">
        {itinerary.legs.map((leg: Leg, idx: number) => {
          const isExpanded = !!expandedLegs[idx];
          const tx = idx < itinerary.transfers.length ? itinerary.transfers[idx] : null;

          return (
            <div key={`${leg.train_number}-${idx}`} className="leg-block">
              <div className="leg-main">
                <div className="train-meta">
                  <div className="train-title">
                    <Train size={16} className="train-icon" />
                    <strong>{leg.train_number}</strong>
                    <span className="train-name-text">{leg.train_name}</span>
                    <span className="train-type-pill">{leg.train_type || "Exp"}</span>
                  </div>
                  <div className="leg-timing-summary">
                    {leg.from_station_code} ({leg.departure_time}) &rarr; {leg.to_station_code} ({leg.arrival_time})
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
                    <Route size={14} /> Full Route
                  </button>

                  {leg.intermediate_stops_count > 0 && (
                    <button
                      type="button"
                      className="stops-toggle-btn"
                      onClick={(e) => toggleLegStops(idx, e)}
                    >
                      {isExpanded ? (
                        <>
                          <ChevronUp size={14} /> Hide {leg.intermediate_stops_count} halts
                        </>
                      ) : (
                        <>
                          <ChevronDown size={14} /> {leg.intermediate_stops_count} intermediate halts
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
                        <th>Arrival</th>
                        <th>Departure</th>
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
                  <AlertCircle size={16} className="tx-icon" />
                  <div className="tx-details">
                    <strong>Transfer Station:</strong> Change trains at{" "}
                    <strong>{tx.station_name} ({tx.station_code})</strong>
                    <span className="tx-wait-pill">Buffer / Wait: {tx.waiting_formatted}</span>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {modalTrain && (
        <FullRouteModal
          trainNumber={modalTrain.number}
          trainName={modalTrain.name}
          onClose={() => setModalTrain(null)}
        />
      )}
    </div>
  );
};
