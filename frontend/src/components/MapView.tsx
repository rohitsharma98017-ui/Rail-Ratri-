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
      const map = L.map(mapContainerRef.current).setView([22.5937, 78.9629], 5);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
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

    const allBoundsPoints: [number, number][] = [];

    const addStationMarker = (
      lat: number,
      lon: number,
      color: string,
      radius: number,
      label: string
    ) => {
      const marker = L.circleMarker([lat, lon], {
        radius,
        fillColor: color,
        color: "#ffffff",
        weight: 2.5,
        opacity: 1,
        fillOpacity: 0.95,
      }).bindPopup(`<strong>${label}</strong>`);
      marker.addTo(layerGroup);
      allBoundsPoints.push([lat, lon]);
    };

    if (itinerary && itinerary.legs.length > 0) {
      const legColors = ["#15408e", "#f97316", "#0284c7"];

      itinerary.legs.forEach((leg, idx) => {
        const pathCoords: [number, number][] =
          leg.route_path && leg.route_path.length >= 2
            ? leg.route_path
            : [];

        if (pathCoords.length >= 2) {
          L.polyline(pathCoords, {
            color: legColors[idx % legColors.length],
            weight: 4,
            opacity: 0.88,
          })
            .bindPopup(`<strong>${leg.train_number}</strong> &bull; ${leg.train_name}`)
            .addTo(layerGroup);

          pathCoords.forEach((pt) => allBoundsPoints.push(pt));

          // Origin & destination markers from actual track endpoints
          if (idx === 0) {
            const [lat, lon] = pathCoords[0];
            addStationMarker(lat, lon, "#059669", 8, `Origin: ${leg.from_station_name} (${leg.from_station_code})`);
          }
          if (idx === itinerary.legs.length - 1) {
            const [lat, lon] = pathCoords[pathCoords.length - 1];
            addStationMarker(lat, lon, "#dc2626", 8, `Destination: ${leg.to_station_name} (${leg.to_station_code})`);
          } else {
            const [lat, lon] = pathCoords[pathCoords.length - 1];
            addStationMarker(lat, lon, "#f97316", 7, `Transfer: ${leg.to_station_name} (${leg.to_station_code})`);
          }
        }
      });
    }

    // Fallback markers if no route geometry was drawn yet
    if (allBoundsPoints.length === 0) {
      if (fromStation?.latitude && fromStation?.longitude) {
        addStationMarker(
          fromStation.latitude,
          fromStation.longitude,
          "#059669",
          8,
          `Origin: ${fromStation.name} (${fromStation.code})`
        );
      }
      if (toStation?.latitude && toStation?.longitude) {
        addStationMarker(
          toStation.latitude,
          toStation.longitude,
          "#dc2626",
          8,
          `Destination: ${toStation.name} (${toStation.code})`
        );
      }
    }

    if (allBoundsPoints.length >= 2) {
      const bounds = L.latLngBounds(allBoundsPoints);
      map.fitBounds(bounds, { padding: [45, 45] });
    } else if (allBoundsPoints.length === 1) {
      map.setView(allBoundsPoints[0], 7);
    }
  }, [itinerary, fromStation, toStation]);

  return (
    <div className="map-wrapper">
      <div className="map-header">
        <div>
          <span className="map-title">Railway Corridor Map</span>
          <span className="map-subtitle">Station-to-station scheduled track sequence</span>
        </div>
        <div className="map-legend">
          <span className="legend-item">
            <span className="legend-dot dot-origin" /> Origin
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-transfer" /> Transfer
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-dest" /> Dest
          </span>
        </div>
      </div>
      <div ref={mapContainerRef} className="leaflet-map-element" />
    </div>
  );
};
