import type { HealthResponse, RouteResponse, StationSearchResult } from "../types";

const API_BASE = "/api";

export async function searchStations(query: string): Promise<StationSearchResult[]> {
  try {
    const res = await fetch(`${API_BASE}/stations?q=${encodeURIComponent(query)}`);
    if (!res.ok) {
      throw new Error(`Failed to fetch stations: ${res.statusText}`);
    }
    return await res.json();
  } catch (err) {
    console.error("searchStations error:", err);
    return [];
  }
}

export async function getRoute(params: {
  fromStation: string;
  toStation: string;
  date?: string;
  time?: string;
  minTransfer?: number;
  maxTransfers?: number;
  algorithm?: string;
}): Promise<RouteResponse> {
  const query = new URLSearchParams({
    from_station: params.fromStation,
    to_station: params.toStation,
    date: params.date || "",
    time: params.time || "00:00",
    min_transfer: String(params.minTransfer ?? 15),
    max_transfers: String(params.maxTransfers ?? 2),
    algorithm: params.algorithm || "raptor",
  });

  const res = await fetch(`${API_BASE}/route?${query.toString()}`);
  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `Route search failed with status ${res.status}`);
  }
  return await res.json();
}

export async function getHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) {
    throw new Error("API health check failed");
  }
  return await res.json();
}
