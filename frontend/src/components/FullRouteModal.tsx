import React, { useEffect, useId, useRef, useState } from "react";
import { X, TrainFront, MapPin } from "lucide-react";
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
  const [showAllTrackPoints, setShowAllTrackPoints] = useState<boolean>(false);

  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (!dialog.open) {
      dialog.showModal();
    }

    const handleClose = () => {
      dialog.returnValue = "";
      onClose();
    };
    dialog.addEventListener("close", handleClose);

    // Light-dismiss fallback for browsers without native dialog closedby="any"
    let pressedOutside = false;
    const isOutside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    const handlePointerDown = (e: PointerEvent) => {
      if (!("closedBy" in HTMLDialogElement.prototype)) {
        pressedOutside = isOutside(e);
      }
    };
    const handlePointerUp = (e: PointerEvent) => {
      if (!("closedBy" in HTMLDialogElement.prototype) && pressedOutside && isOutside(e)) {
        dialog.close();
      }
    };

    dialog.addEventListener("pointerdown", handlePointerDown);
    dialog.addEventListener("pointerup", handlePointerUp);

    return () => {
      dialog.removeEventListener("close", handleClose);
      dialog.removeEventListener("pointerdown", handlePointerDown);
      dialog.removeEventListener("pointerup", handlePointerUp);
      if (dialog.open) {
        dialog.close();
      }
    };
  }, [onClose]);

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

  const commercialStops = stops.filter((s, idx) => {
    if (idx === 0 || idx === stops.length - 1) return true;
    return s.departure_mins > s.arrival_mins;
  });

  const displayedStops =
    showAllTrackPoints || commercialStops.length <= 2 ? stops : commercialStops;

  return (
    <dialog
      ref={dialogRef}
      className="vb-dialog"
      aria-labelledby={titleId}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      <div className="vb-dialog-shell">
        <div className="vb-dialog-stripe" aria-hidden="true" />
        <div className="modal-header">
          <div className="modal-title-group">
            <div className="modal-icon-badge">
              <TrainFront size={22} color="#ffffff" />
            </div>
            <div>
              <h1 id={titleId} className="modal-title-heading">
                <span className="modal-tnum">{trainNumber}</span> {trainName}
              </h1>
              <p className="modal-subtitle">
                Scheduled Station-by-Station Timetable ({commercialStops.length} halts &bull; {stops.length} track waypoints)
              </p>
            </div>
          </div>
          <button
            type="button"
            className="modal-close-btn"
            onClick={() => dialogRef.current?.close()}
            aria-label="Close timetable dialog"
          >
            <X size={20} />
          </button>
        </div>

        <div className="modal-toolbar">
          <div className="modal-filter-pills">
            <button
              type="button"
              className={`modal-pill-btn ${!showAllTrackPoints ? "active" : ""}`}
              onClick={() => setShowAllTrackPoints(false)}
            >
              Commercial Halts ({commercialStops.length})
            </button>
            <button
              type="button"
              className={`modal-pill-btn ${showAllTrackPoints ? "active" : ""}`}
              onClick={() => setShowAllTrackPoints(true)}
            >
              All Track Waypoints ({stops.length})
            </button>
          </div>
        </div>

        <div className="modal-body">
          {loading && <div className="modal-loading">Loading official train timetable...</div>}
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
                  {displayedStops.map((s, idx) => {
                    const haltMins = Math.max(0, s.departure_mins - s.arrival_mins);
                    const isOrigin = s.stop_sequence === 0;
                    const isTerminus = s.stop_sequence === stops.length - 1;
                    const haltStr = isOrigin
                      ? "Origin"
                      : isTerminus
                      ? "Terminus"
                      : haltMins > 0
                      ? `${haltMins}m`
                      : "Pass";

                    return (
                      <tr key={`${s.station_code}-${s.stop_sequence}`} className={haltMins === 0 && !isOrigin && !isTerminus ? "row-pass" : ""}>
                        <td className="num-cell">{idx + 1}</td>
                        <td className="st-name-cell">
                          <MapPin size={12} className="inline-pin" /> {s.station_name}
                        </td>
                        <td><span className="code-pill">{s.station_code}</span></td>
                        <td className="mono-cell">{isOrigin ? "Starts" : s.arrival_time}</td>
                        <td className="mono-cell">{isTerminus ? "Ends" : s.departure_time}</td>
                        <td>
                          <span className={`halt-pill ${haltMins === 0 && !isOrigin && !isTerminus ? "pass-pill" : ""}`}>
                            {haltStr}
                          </span>
                        </td>
                        <td className="day-cell">Day {s.day}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </dialog>
  );
};
