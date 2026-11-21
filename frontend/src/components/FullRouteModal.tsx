import React, { useEffect, useState } from "react";
import { X, Train, MapPin } from "lucide-react";
import { getTrainSchedule } from "../api/client";

interface Props {
  trainNumber: string;
  trainName: string;
  onClose: () => void;
}

export const FullRouteModal: React.FC<Props> = ({ trainNumber, trainName, onClose }) => {
  const [stops, setStops] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchRoute() {
      try {
        setLoading(true);
        const data = await getTrainSchedule(trainNumber);
        setStops(data.stops || []);
      } catch (err: any) {
        setError(err.message || "Failed to load complete train route.");
      } finally {
        setLoading(false);
      }
    }
    fetchRoute();
  }, [trainNumber]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title-group">
            <Train size={24} className="modal-icon" />
            <div>
              <h3>{trainNumber} — {trainName}</h3>
              <p className="modal-subtitle">Complete Official Stop-by-Stop Route Timetable</p>
            </div>
          </div>
          <button type="button" className="modal-close-btn" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          {loading && <div className="modal-loading">Loading full route schedule...</div>}
          {error && <div className="modal-error">{error}</div>}
          {!loading && !error && (
            <div className="table-responsive">
              <table className="route-schedule-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Station Name</th>
                    <th>Code</th>
                    <th>Arrival</th>
                    <th>Departure</th>
                    <th>Halt</th>
                    <th>Day</th>
                  </tr>
                </thead>
                <tbody>
                  {stops.map((s, idx) => {
                    const haltMins = Math.max(0, s.departure_mins - s.arrival_mins);
                    const isOrigin = idx === 0;
                    const isTerminus = idx === stops.length - 1;
                    const haltStr = isOrigin
                      ? "Origin"
                      : isTerminus
                      ? "Terminus"
                      : haltMins > 0
                      ? `${haltMins}m`
                      : "Pass";

                    return (
                      <tr key={`${s.station_code}-${idx}`}>
                        <td>{idx + 1}</td>
                        <td className="st-name-cell">
                          <MapPin size={12} className="inline-pin" /> {s.station_name}
                        </td>
                        <td><span className="code-pill">{s.station_code}</span></td>
                        <td>{s.arrival_time}</td>
                        <td>{s.departure_time}</td>
                        <td><span className="halt-pill">{haltStr}</span></td>
                        <td>Day {s.day}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
