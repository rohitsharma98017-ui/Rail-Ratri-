import React, { useState, useEffect, useRef } from "react";
import { MapPin, Search, Check } from "lucide-react";
import type { StationSearchResult } from "../types";
import { searchStations } from "../api/client";

interface Props {
  label: string;
  placeholder: string;
  selectedStation: StationSearchResult | null;
  onSelectStation: (station: StationSearchResult | null) => void;
  defaultCode?: string;
}

export const StationAutocomplete: React.FC<Props> = ({
  label,
  placeholder,
  selectedStation,
  onSelectStation,
}) => {
  const [query, setQuery] = useState(selectedStation ? selectedStation.label : "");
  const [suggestions, setSuggestions] = useState<StationSearchResult[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (selectedStation) {
      setQuery(`${selectedStation.name} (${selectedStation.code})`);
    } else {
      setQuery("");
    }
  }, [selectedStation]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    if (!isOpen) return;

    const timer = setTimeout(async () => {
      setIsLoading(true);
      const results = await searchStations(query);
      setSuggestions(results);
      setIsLoading(false);
    }, 200);

    return () => clearTimeout(timer);
  }, [query, isOpen]);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setQuery(val);
    setIsOpen(true);
    if (!val.trim()) {
      onSelectStation(null);
    }
  };

  const handleSelect = (st: StationSearchResult) => {
    onSelectStation(st);
    setQuery(`${st.name} (${st.code})`);
    setIsOpen(false);
  };

  return (
    <div className="autocomplete-container" ref={containerRef}>
      <label className="input-label">
        <MapPin size={16} className="inline-icon" /> {label}
      </label>
      <div className="input-wrapper">
        <input
          type="text"
          className="search-input"
          value={query}
          onChange={handleInputChange}
          onFocus={() => setIsOpen(true)}
          placeholder={placeholder}
        />
        <Search size={18} className="search-icon" />
      </div>

      {isOpen && (
        <div className="dropdown-menu">
          {isLoading ? (
            <div className="dropdown-loading">Searching stations...</div>
          ) : suggestions.length === 0 ? (
            <div className="dropdown-empty">No matching railway station found</div>
          ) : (
            suggestions.map((st) => {
              const isSelected = selectedStation?.code === st.code;
              return (
                <div
                  key={st.code}
                  className={`dropdown-item ${isSelected ? "selected" : ""}`}
                  onClick={() => handleSelect(st)}
                >
                  <div className="item-main">
                    <span className="station-name">{st.name}</span>
                    <span className="station-code-badge">{st.code}</span>
                  </div>
                  {st.state && <div className="station-meta">{st.state} {st.zone ? `• ${st.zone}` : ""}</div>}
                  {isSelected && <Check size={16} className="item-check" />}
                </div>
              );
            })
          )}
        </div>
      )}
    </div>
  );
};
