import React from "react";
import { Train, Info, AlertTriangle, ShieldCheck } from "lucide-react";

export const Header: React.FC = () => {
  return (
    <header className="header-container">
      <div className="header-top">
        <div className="logo-group">
          <div className="logo-icon">
            <Train size={28} color="#ffffff" />
          </div>
          <div>
            <h1 className="logo-title">RailRoute</h1>
            <p className="logo-subtitle">Time-Aware Indian Railways Journey Planner</p>
          </div>
        </div>

        <div className="badge-group">
          <span className="badge badge-snapshot">
            <ShieldCheck size={14} /> Snapshot: August 8, 2016
          </span>
          <span className="badge badge-assumption">
            <Info size={14} /> Assumption: Daily Service
          </span>
        </div>
      </div>

      <div className="disclaimer-banner">
        <AlertTriangle size={18} className="disclaimer-icon" />
        <div className="disclaimer-text">
          <strong>Verified Timetable Notice:</strong> All itineraries are calculated from actual 
          scheduled train stops in the DataMeet Indian Railways dataset. Because running-day metadata is absent from the historical records, daily operation is assumed. Live tracking, current delays, and seat booking are not supported.
        </div>
      </div>
    </header>
  );
};
