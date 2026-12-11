export interface StationSearchResult {
  code: string;
  name: string;
  state: string | null;
  zone: string | null;
  latitude: number | null;
  longitude: number | null;
  label: string;
}

export interface FareBreakup {
  base_fare: number;
  reservation_charge: number;
  superfast_surcharge: number;
  tatkal_charge: number;
  gst_amount: number;
}

export interface ClassFareInfo {
  travel_class: string;
  class_name: string;
  distance_km: number;
  adult_fare: number;
  child_fare: number;
  total_fare: number;
  adults_count: number;
  children_count: number;
  breakup: FareBreakup;
  fare_type: string;
  is_verified: boolean;
  currency: string;
}

export interface AvailabilityInfo {
  status: string;
  message: string;
  booking_url: string;
  last_updated: string | null;
}

export interface IntermediateStop {
  station_code: string;
  station_name: string;
  arrival_time: string;
  departure_time: string;
  halt_duration_minutes: number;
  halt_duration_formatted: string;
  day: number;
}

export interface Leg {
  train_number: string;
  train_name: string;
  train_type: string | null;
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
  distance_km: number | null;
  distance_formatted: string;
  available_classes: string[];
  fares: ClassFareInfo[];
  availability: AvailabilityInfo;
  intermediate_stops_count: number;
  intermediate_stops: IntermediateStop[];
  route_path?: [number, number][];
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
  total_distance_km: number | null;
  total_distance_formatted: string;
  transfers_count: number;
  is_direct: boolean;
  available_classes: string[];
  fares: ClassFareInfo[];
  primary_fare: number;
  availability: AvailabilityInfo;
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
  requested_class: string;
  requested_quota: string;
  adults_count: number;
  children_count: number;
  algorithm_used: string;
  total_itineraries_found: number;
  page: number;
  page_size: number;
  total_pages: number;
  itineraries: Itinerary[];
  direct_itineraries_count: number;
  connecting_itineraries_count: number;
  all_classes_available: string[];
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
  has_live_fare_api: boolean;
}
