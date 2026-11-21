import React, { useState } from "react";
import type { Itinerary, Leg } from "../types";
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
} from "lucide-react";

interface Props {
  itinerary: Itinerary;
  isSelected: boolean;
  onSelect: () => void;
}

export const ItineraryCard: React.FC<Props> = ({ itinerary, isSelected, onSelect }) => {
  const [expandedLegs, setExpandedLegs] = useState<Record<number, boolean>>({});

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
        <div className="duration-badge">
          <Clock size={15} /> {itinerary.total_duration_formatted}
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
                  </div>
                  <div className="leg-timing-summary">
                    {leg.from_station_code} ({leg.departure_time}) &rarr; {leg.to_station_code} ({leg.arrival_time})
                    <span className="leg-duration-pill">{leg.duration_formatted}</span>
                  </div>
                </div>

                {leg.intermediate_stops_count > 0 && (
                  <button
                    type="button"
                    className="stops-toggle-btn"
                    onClick={(e) => toggleLegStops(idx, e)}
                  >
                    {isExpanded ? (
                      <>
                        <ChevronUp size={14} /> Hide {leg.intermediate_stops_count} stops
                      </>
                    ) : (
                      <>
                        <ChevronDown size={14} /> View {leg.intermediate_stops_count} intermediate stops
                      </>
                    )}
                  </button>
                )}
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
                    <strong>Transfer Connection:</strong> Change trains at{" "}
                    <strong>{tx.station_name} ({tx.station_code})</strong>
                    <span className="tx-wait-pill">Buffer / Wait: {tx.waiting_formatted}</span>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
