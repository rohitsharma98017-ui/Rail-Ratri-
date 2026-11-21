export interface StationSearchResult {
  code: string;
  name: string;
  state: string | null;
  zone: string | null;
  latitude: number | null;
  longitude: number | null;
  label: string;
}

export interface IntermediateStop {
  station_code: string;
  station_name: string;
  arrival_time: string;
  departure_time: string;
  day: number;
}

export interface Leg {
  train_number: string;
  train_name: string;
  from_station_code: string;
  from_station_name: string;
  to_station_code: string;
  to_station_name: string;
  departure_time: string;
  departure_date: string;
  departure_day_offset: number;
  arrival_time: string;
  arrival_date: string;
  arrival_day_offset: number;
  duration_minutes: number;
  duration_formatted: string;
  intermediate_stops_count: number;
  intermediate_stops: IntermediateStop[];
}

export interface TransferInfo {
  station_code: string;
  station_name: string;
  waiting_minutes: number;
  waiting_formatted: string;
}

export interface Itinerary {
  id: string;
  from_station_code: string;
  from_station_name: string;
  to_station_code: string;
  to_station_name: string;
  departure_time: string;
  departure_date: string;
  arrival_time: string;
  arrival_date: string;
  total_duration_minutes: number;
  total_duration_formatted: string;
  transfers_count: number;
  is_direct: boolean;
  legs: Leg[];
  transfers: TransferInfo[];
  is_fastest: boolean;
  is_fewest_transfers: boolean;
}

export interface RouteResponse {
  from_station_code: string;
  from_station_name: string;
  to_station_code: string;
  to_station_name: string;
  requested_date: string;
  requested_time: string;
  algorithm_used: string;
  total_itineraries_found: number;
  itineraries: Itinerary[];
  direct_itineraries_count: number;
  connecting_itineraries_count: number;
  assumptions_and_notices: string[];
  diagnostics: string | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  stations_count: number;
  trains_count: number;
  schedules_count: number;
  multi_day_trains_count: number;
  snapshot_date: string;
  daily_running_assumption: boolean;
}
