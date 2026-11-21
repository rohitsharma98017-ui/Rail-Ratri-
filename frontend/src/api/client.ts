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
  travelClass?: string;
  quota?: string;
  adults?: number;
  children?: number;
  minTransfer?: number;
  maxTransfers?: number;
  sortBy?: string;
  depWindow?: string;
  page?: number;
  pageSize?: number;
  algorithm?: string;
}): Promise<RouteResponse> {
  const query = new URLSearchParams({
    from_station: params.fromStation,
    to_station: params.toStation,
    date: params.date || "",
    time: params.time || "00:00",
    travel_class: params.travelClass || "ALL",
    quota: params.quota || "GN",
    adults: String(params.adults ?? 1),
    children: String(params.children ?? 0),
    min_transfer: String(params.minTransfer ?? 15),
    max_transfers: String(params.maxTransfers ?? 2),
    sort_by: params.sortBy || "departure",
    dep_window: params.depWindow || "all",
    page: String(params.page ?? 1),
    page_size: String(params.pageSize ?? 20),
    algorithm: params.algorithm || "raptor",
  });

  const res = await fetch(`${API_BASE}/route?${query.toString()}`);
  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `Route search failed with status ${res.status}`);
  }
  return await res.json();
}

export async function getTrainSchedule(trainNumber: string): Promise<any> {
  const res = await fetch(`${API_BASE}/trains/${encodeURIComponent(trainNumber)}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch schedule for train ${trainNumber}`);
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
