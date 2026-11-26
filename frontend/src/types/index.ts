export type PageId =
  | "landing"
  | "dashboard"
  | "routine"
  | "indoor"
  | "calculator"
  | "assistant"
  | "community"
  | "settings";

export type AqiBadgeTone =
  | "good"
  | "satisfactory"
  | "moderate"
  | "poor"
  | "very_poor"
  | "severe"
  | "neutral";

export interface LocationResult {
  name: string;
  state?: string | null;
  country: string;
  country_code?: string | null;
  latitude: number;
  longitude: number;
  timezone?: string | null;
  population?: number | null;
}

export interface PollutantReadings {
  pm2_5: number | null;
  pm10: number | null;
  no2: number | null;
  o3: number | null;
  co: number | null;
}

export interface WeatherReadings {
  temperature_c: number | null;
  humidity_pct: number | null;
  wind_speed_kmh: number | null;
}

export interface HourlyForecastPoint {
  time: string;
  indian_aqi: number | null;
  us_aqi: number | null;
  pm2_5: number | null;
  pm10: number | null;
  no2: number | null;
  o3: number | null;
  co_mg_m3: number | null;
  temperature_c: number | null;
  humidity_pct: number | null;
  wind_speed_kmh: number | null;
}

export interface AqiCategoryInfo {
  category: string;
  color_hex: string;
  badge_tone: AqiBadgeTone;
  icon_name: string;
  short_guidance: string;
  dominant_pollutant?: string | null;
}

export interface SmartAlert {
  id: string;
  severity: "info" | "advisory" | "warning" | "critical";
  title: string;
  reason: string;
  trigger_metric: string;
  trigger_value?: number | null;
  threshold_value?: number | null;
  suggested_action: string;
  time_window?: string | null;
}

export interface CpcbStationSnapshot {
  station_name: string;
  city: string;
  state?: string | null;
  last_update?: string | null;
  pollutant_id?: string | null;
  pollutant_avg?: number | null;
  source_label: string;
}

export interface DataProvenance {
  source_type: "model_estimate" | "official_cpcb" | "hybrid" | "demo_snapshot" | "unavailable";
  primary_provider: string;
  is_official_observation: boolean;
  is_model_estimate: boolean;
  is_demo_data: boolean;
  freshness_label: string;
  last_updated_iso?: string | null;
  limitations_note: string;
}

export interface AirQualitySnapshot {
  status: "ok" | "unavailable";
  error_message?: string | null;
  location: LocationResult;
  indian_aqi: number | null;
  us_aqi: number | null;
  european_aqi: number | null;
  category: AqiCategoryInfo;
  pollutants: PollutantReadings;
  weather: WeatherReadings;
  hourly_forecast: HourlyForecastPoint[];
  alerts: SmartAlert[];
  cpcb_station?: CpcbStationSnapshot | null;
  provenance: DataProvenance;
  best_outdoor_window?: string | null;
  peak_pollution_window?: string | null;
}

export type UserRole =
  | "working_professional"
  | "student"
  | "homemaker"
  | "outdoor_worker";

export type CommuteMode =
  | "private_car"
  | "two_wheeler"
  | "public_bus"
  | "metro_rail"
  | "carpool"
  | "walk_or_cycle"
  | "work_from_home";

export type ActivityPreference = "outdoor_focused" | "balanced" | "mostly_indoor";

export interface RoutinePreferences {
  role: UserRole;
  commute_mode: CommuteMode;
  commute_duration_minutes: number;
  activity_preference: ActivityPreference;
  household_routine: string;
  sensitive_household_members: boolean;
}

export interface RoutineRecommendationItem {
  time_block: "Morning" | "Afternoon" | "Evening";
  recommended_window: string;
  what_to_do: string;
  why_it_matters: string;
  expected_benefit: string;
  estimated_environmental_impact: string;
  confidence_and_limitations: string;
}

export interface RoutinePlanResponse {
  city_name: string;
  indian_aqi: number | null;
  aqi_category: string;
  data_source_type: string;
  generation_mode: "gemini_ai" | "rule_based_fallback";
  model_name?: string | null;
  summary: string;
  aqi_context_note: string;
  recommendations: RoutineRecommendationItem[];
  disclaimer: string;
}

export interface IndoorAssessmentRequest {
  room_type: "living_room" | "bedroom" | "kitchen" | "home_office" | "kids_room";
  cooking_practice:
    | "lpg_with_exhaust"
    | "lpg_without_exhaust"
    | "induction_electric"
    | "solid_fuel_or_biomass"
    | "minimal_cooking";
  ventilation:
    | "cross_ventilation_windows"
    | "single_window_only"
    | "exhaust_fan_available"
    | "sealed_ac_only"
    | "poor_or_blocked";
  indoor_smoke_source:
    | "none"
    | "incense_dhoop_diya"
    | "mosquito_coils"
    | "tobacco_smoke"
    | "multiple_sources";
  filtration:
    | "none"
    | "hepa_air_purifier"
    | "ac_basic_filter"
    | "diy_box_fan_filter";
  room_size_sqft?: number;
  outdoor_indian_aqi?: number | null;
}

export interface IndoorActionItem {
  id: string;
  title: string;
  priority: "high" | "medium" | "good_habit";
  category: "source_control" | "ventilation" | "filtration" | "dust_hygiene";
  action_step: string;
  why_it_matters: string;
}

export interface IndoorAssessmentResponse {
  risk_tier: string;
  summary: string;
  ventilation_timing_advice: string;
  identified_sources: string[];
  checklist: IndoorActionItem[];
  measurement_disclaimer: string;
}

export type CommuteChoice =
  | "petrol_car_solo"
  | "diesel_car_solo"
  | "two_wheeler_petrol"
  | "auto_rickshaw_cng"
  | "carpool_2_person"
  | "carpool_3_person"
  | "city_bus"
  | "metro_rail"
  | "ev_two_wheeler"
  | "bicycle_or_walk";

export interface ImpactCalculatorRequest {
  round_trip_commute_km: number;
  current_commute: CommuteChoice;
  alternative_commute: CommuteChoice;
  daily_electricity_kwh_saved: number;
  weekly_organic_waste_kg_diverted_from_burning: number;
  active_days_per_week: number;
}

export interface PeriodImpact {
  baseline_kg_co2e: number;
  alternative_kg_co2e: number;
  saved_kg_co2e: number;
}

export interface BreakdownRow {
  category: string;
  daily_baseline_kg: number;
  daily_alternative_kg: number;
  daily_saved_kg: number;
  notes: string;
}

export interface ImpactCalculatorResponse {
  daily: PeriodImpact;
  weekly: PeriodImpact;
  monthly: PeriodImpact;
  annual_projected_saved_kg_co2e: number;
  percent_reduction: number;
  breakdown: BreakdownRow[];
  assumptions: string[];
  emission_factors_used: Record<string, number>;
  environmental_explanation: string;
  city_aqi_disclaimer: string;
}

export interface RecommendationCard {
  title: string;
  action_steps: string[];
  rationale: string;
  confidence: "High" | "Moderate" | "Limited";
}

export interface ChatResponse {
  reply: string;
  cards: RecommendationCard[];
  uncertainty_note: string;
  suggested_follow_ups: string[];
  generation_mode: "gemini_ai" | "rule_based_fallback";
  model_name?: string | null;
  context_city: string;
  context_indian_aqi: number | null;
  context_data_source: string;
}

export interface CommunityChallenge {
  id: string;
  title: string;
  category: string;
  description: string;
  weekly_target: string;
  estimated_co2e_saving_hint: string;
  difficulty: "Easy" | "Moderate" | "High Impact";
}

export interface SampleCommunityMetric {
  label: string;
  value: string;
  is_sample_benchmark: boolean;
  note: string;
}

export interface CommunityOverviewResponse {
  challenges: CommunityChallenge[];
  sample_benchmarks: SampleCommunityMetric[];
  data_transparency_note: string;
  real_aggregate_participants: number;
}

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  gemini_configured: boolean;
  cpcb_configured: boolean;
}

