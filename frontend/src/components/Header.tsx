import React from "react";
import { TrainFront, Info, ShieldCheck, AlertTriangle } from "lucide-react";

export const Header: React.FC = () => {
  return (
    <header className="vb-header">
      <div className="vb-speed-stripe" aria-hidden="true" />
      <div className="vb-header-inner">
        <div className="vb-brand-row">
          <div className="vb-logo-group">
            <div className="vb-logo-badge">
              <TrainFront size={26} color="#ffffff" strokeWidth={2.2} />
            </div>
            <div>
              <div className="vb-title-line">
                <h1 className="vb-logo-title">RailRoute</h1>
                <span className="vb-express-tag">INDIA RAILWAYS PLANNER</span>
              </div>
              <p className="vb-logo-subtitle">
                High-Precision Timetable Search &amp; Ministry of Railways Telescopic Fare Engine
              </p>
            </div>
          </div>

          <div className="vb-status-pills">
            <span className="vb-pill vb-pill-snapshot">
              <ShieldCheck size={14} /> Timetable Snapshot: 08 Aug 2016
            </span>
            <span className="vb-pill vb-pill-assumption">
              <Info size={14} /> Daily Run Assumption
            </span>
          </div>
        </div>

        <div className="vb-notice-bar">
          <AlertTriangle size={16} className="vb-notice-icon" />
          <p className="vb-notice-text">
            <strong>Offline Verified Timetable:</strong> All train schedules, halts, and routes come directly
            from the DataMeet Indian Railways dataset. Operating-day masks are unavailable, so daily operation
            is assumed. For live running status or berth confirmation, use official IRCTC.
          </p>
        </div>
      </div>
    </header>
  );
};
