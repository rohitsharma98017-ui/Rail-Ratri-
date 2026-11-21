import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { Itinerary, StationSearchResult } from "../types";

interface Props {
  itinerary: Itinerary | null;
  fromStation: StationSearchResult | null;
  toStation: StationSearchResult | null;
}

export const MapView: React.FC<Props> = ({ itinerary, fromStation, toStation }) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      // Center roughly over India
      const map = L.map(mapContainerRef.current).setView([22.5937, 78.9629], 5);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 18,
      }).addTo(map);

      const layerGroup = L.layerGroup().addTo(map);
      mapInstanceRef.current = map;
      layerGroupRef.current = layerGroup;
    }

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const map = mapInstanceRef.current;
    const layerGroup = layerGroupRef.current;
    if (!map || !layerGroup) return;

    layerGroup.clearLayers();

    const points: [number, number][] = [];

    // Helper to create circular custom markers
    const createCircleMarker = (lat: number, lon: number, color: string, label: string) => {
      const marker = L.circleMarker([lat, lon], {
        radius: 8,
        fillColor: color,
        color: "#ffffff",
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9,
      }).bindPopup(`<strong>${label}</strong>`);
      marker.addTo(layerGroup);
      points.push([lat, lon]);
    };

    if (fromStation?.latitude && fromStation?.longitude) {
      createCircleMarker(
        fromStation.latitude,
        fromStation.longitude,
        "#10b981", // Emerald Origin
        `Origin: ${fromStation.name} (${fromStation.code})`
      );
    }

    if (toStation?.latitude && toStation?.longitude) {
      createCircleMarker(
        toStation.latitude,
        toStation.longitude,
        "#ef4444", // Red Destination
        `Destination: ${toStation.name} (${toStation.code})`
      );
    }

    if (itinerary) {
      // Add transfer stations
      itinerary.transfers.forEach((tx) => {
        // If we have coordinates from legs
        const matchedLeg = itinerary.legs.find((l) => l.to_station_code === tx.station_code);
        if (matchedLeg) {
          // If transfer station has coordinates
        }
      });

      // Connect route line if at least 2 points
      if (points.length >= 2) {
        const polyline = L.polyline(points, {
          color: "#2563eb",
          weight: 4,
          opacity: 0.8,
          dashArray: "6, 8",
        }).addTo(layerGroup);
        map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
      }
    } else if (points.length > 0) {
      const bounds = L.latLngBounds(points);
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 8 });
    }
  }, [itinerary, fromStation, toStation]);

  return (
    <div className="map-wrapper">
      <div className="map-header">
        <span className="map-title">Route Visualization Map</span>
        <span className="map-legend">
          <span className="legend-item"><span className="legend-dot dot-origin"></span> Origin</span>
          <span className="legend-item"><span className="legend-dot dot-dest"></span> Destination</span>
        </span>
      </div>
      <div ref={mapContainerRef} className="leaflet-map-element" />
    </div>
  );
};
