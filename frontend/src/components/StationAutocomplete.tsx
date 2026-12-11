import React, { useState, useEffect, useRef } from "react";
import { MapPin, Search, Check, X } from "lucide-react";
import type { StationSearchResult } from "../types";
import { searchStations } from "../api/client";

interface Props {
  label: string;
  placeholder: string;
  selectedStation: StationSearchResult | null;
  onSelectStation: (station: StationSearchResult | null) => void;
}

export const StationAutocomplete: React.FC<Props> = ({
  label,
  placeholder,
  selectedStation,
  onSelectStation,
}) => {
  const [query, setQuery] = useState(
    selectedStation ? `${selectedStation.name} (${selectedStation.code})` : ""
  );
  const [suggestions, setSuggestions] = useState<StationSearchResult[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [highlightIdx, setHighlightIdx] = useState(0);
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
      setHighlightIdx(0);
      setIsLoading(false);
    }, 160);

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

  const handleClear = () => {
    setQuery("");
    onSelectStation(null);
    setIsOpen(true);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!isOpen || suggestions.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setHighlightIdx((prev) => (prev + 1) % suggestions.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlightIdx((prev) => (prev - 1 + suggestions.length) % suggestions.length);
    } else if (e.key === "Enter" && isOpen) {
      e.preventDefault();
      handleSelect(suggestions[highlightIdx]);
    } else if (e.key === "Escape") {
      setIsOpen(false);
    }
  };

  return (
    <div className="autocomplete-container" ref={containerRef}>
      <label className="input-label">
        <MapPin size={14} className="label-icon-accent" /> {label}
      </label>
      <div className="input-wrapper">
        <input
          type="text"
          className="search-input station-input"
          value={query}
          onChange={handleInputChange}
          onFocus={() => setIsOpen(true)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          autoComplete="off"
        />
        {query ? (
          <button
            type="button"
            className="input-clear-btn"
            onClick={handleClear}
            aria-label={`Clear ${label}`}
          >
            <X size={15} />
          </button>
        ) : (
          <Search size={16} className="search-icon" />
        )}
      </div>

      {isOpen && (
        <div className="dropdown-menu" role="listbox">
          {isLoading ? (
            <div className="dropdown-loading">Searching railway stations...</div>
          ) : suggestions.length === 0 ? (
            <div className="dropdown-empty">No matching railway station found</div>
          ) : (
            suggestions.map((st, idx) => {
              const isSelected = selectedStation?.code === st.code;
              const isHighlighted = idx === highlightIdx;
              return (
                <div
                  key={st.code}
                  role="option"
                  aria-selected={isSelected}
                  className={`dropdown-item ${isSelected ? "selected" : ""} ${
                    isHighlighted ? "highlighted" : ""
                  }`}
                  onClick={() => handleSelect(st)}
                >
                  <div className="item-main">
                    <span className="station-name">{st.name}</span>
                    <span className="station-code-badge">{st.code}</span>
                  </div>
                  {(st.state || st.zone) && (
                    <div className="station-meta">
                      {st.state || "India"} {st.zone ? `• ${st.zone} Zone` : ""}
                    </div>
                  )}
                  {isSelected && <Check size={15} className="item-check" />}
                </div>
              );
            })
          )}
        </div>
      )}
    </div>
  );
};
