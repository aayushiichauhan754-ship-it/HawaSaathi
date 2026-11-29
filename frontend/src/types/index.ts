/**
 * Identifiers for top-level application pages rendered within the AppShell.
 */
export type PageId =
  | "landing"
  | "dashboard"
  | "routine"
  | "indoor"
  | "calculator"
  | "assistant"
  | "community"
  | "settings";

/**
 * Semantic tone keys mapped to Indian National AQI (NAQI) severity categories.
 */
export type AqiBadgeTone =
  | "good"
  | "satisfactory"
  | "moderate"
  | "poor"
  | "very_poor"
  | "severe"
  | "neutral";

/**
 * Geographic location metadata for an Indian city or user-selected coordinates.
 */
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

/**
 * Measured or estimated ambient pollutant concentrations.
 */
export interface PollutantReadings {
  pm2_5: number | null;
  pm10: number | null;
  no2: number | null;
  o3: number | null;
  co: number | null;
}

/**
 * Local meteorological conditions influencing pollutant dispersion.
 */
export interface WeatherReadings {
  temperature_c: number | null;
  humidity_pct: number | null;
  wind_speed_kmh: number | null;
}

/**
 * Single hourly forecast entry for air quality and meteorological parameters.
 */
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

/**
 * Categorized Indian NAQI metadata including display color, guidance, and driver.
 */
export interface AqiCategoryInfo {
  category: string;
  color_hex: string;
  badge_tone: AqiBadgeTone;
  icon_name: string;
  short_guidance: string;
  dominant_pollutant?: string | null;
}

/**
 * Rule-based threshold alert triggered by current or forecasted pollution levels.
 */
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

/**
 * Snapshot from an official CPCB ground monitoring station when available.
 */
export interface CpcbStationSnapshot {
  station_name: string;
  city: string;
  state?: string | null;
  last_update?: string | null;
  pollutant_id?: string | null;
  pollutant_avg?: number | null;
  source_label: string;
}

/**
 * Transparency metadata explaining the origin and freshness of air-quality data.
 */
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

/**
 * Complete air-quality and weather response returned for a selected location.
 */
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

/**
 * Primary daily occupational or household role used to tailor routine guidance.
 */
export type UserRole =
  | "working_professional"
  | "student"
  | "homemaker"
  | "outdoor_worker";

/**
 * Primary commuting mode used in routine planning.
 */
export type CommuteMode =
  | "private_car"
  | "two_wheeler"
  | "public_bus"
  | "metro_rail"
  | "carpool"
  | "walk_or_cycle"
  | "work_from_home";

/**
 * User preference balance between outdoor and indoor daily activities.
 */
export type ActivityPreference = "outdoor_focused" | "balanced" | "mostly_indoor";

/**
 * Persisted user profile driving personalized routine and assistant responses.
 */
export interface RoutinePreferences {
  role: UserRole;
  commute_mode: CommuteMode;
  commute_duration_minutes: number;
  activity_preference: ActivityPreference;
  household_routine: string;
  sensitive_household_members: boolean;
}

/**
 * Household demographic group used for tailored vulnerability advisories.
 */
export type FamilyGroupKey = "child" | "elderly" | "pregnant" | "outdoor_commuter";

/**
 * Respiratory or cardiovascular sensitivity categories configured in household settings.
 */
export type HealthConditionId =
  | "asthma"
  | "heart_disease"
  | "copd_bronchitis"
  | "allergic_rhinitis"
  | "none";

/**
 * In-app threshold and seasonal advisory notification preferences.
 */
export interface NotificationPreferences {
  aqiAlertThreshold: 100 | 200 | 300 | 400;
  morningCommuteAdvisory: boolean;
  schoolOutdoorAlerts: boolean;
  seasonalSmogWarnings: boolean;
  inAppSoundBanner: boolean;
}

/**
 * Locally persisted household member, health sensitivity, and alert profile.
 */
export interface HouseholdProfileSettings {
  familyGroups: FamilyGroupKey[];
  childrenCount: number;
  elderlyCount: number;
  healthConditions: HealthConditionId[];
  notifications: NotificationPreferences;
}

/**
 * Actionable recommendation block for a specific part of the day.
 */
export interface RoutineRecommendationItem {
  time_block: "Morning" | "Afternoon" | "Evening";
  recommended_window: string;
  what_to_do: string;
  why_it_matters: string;
  expected_benefit: string;
  estimated_environmental_impact: string;
  confidence_and_limitations: string;
}

/**
 * Personalized daily routine plan generated by AI or rule-based fallback.
 */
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

/**
 * Input configuration for evaluating household indoor air quality drivers.
 */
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

/**
 * Individual room improvement action item in the indoor air checklist.
 */
export interface IndoorActionItem {
  id: string;
  title: string;
  priority: "high" | "medium" | "good_habit";
  category: "source_control" | "ventilation" | "filtration" | "dust_hygiene";
  action_step: string;
  why_it_matters: string;
}

/**
 * Qualitative indoor air assessment result and actionable checklist.
 */
export interface IndoorAssessmentResponse {
  risk_tier: string;
  summary: string;
  ventilation_timing_advice: string;
  identified_sources: string[];
  checklist: IndoorActionItem[];
  measurement_disclaimer: string;
}

/**
 * Supported transport modes for emission impact comparison.
 */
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

/**
 * Request payload for calculating household CO2e emission savings.
 */
export interface ImpactCalculatorRequest {
  round_trip_commute_km: number;
  current_commute: CommuteChoice;
  alternative_commute: CommuteChoice;
  daily_electricity_kwh_saved: number;
  weekly_organic_waste_kg_diverted_from_burning: number;
  active_days_per_week: number;
}

/**
 * Baseline, alternative, and saved CO2e emissions over a specific time period.
 */
export interface PeriodImpact {
  baseline_kg_co2e: number;
  alternative_kg_co2e: number;
  saved_kg_co2e: number;
}

/**
 * Per-category daily emission savings breakdown entry.
 */
export interface BreakdownRow {
  category: string;
  daily_baseline_kg: number;
  daily_alternative_kg: number;
  daily_saved_kg: number;
  notes: string;
}

/**
 * Full emission impact analysis across daily, weekly, monthly, and annual horizons.
 */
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

/**
 * Structured recommendation card returned by the AI chat companion.
 */
export interface RecommendationCard {
  title: string;
  action_steps: string[];
  rationale: string;
  confidence: "High" | "Moderate" | "Limited";
}

/**
 * Conversational response payload from the HawaSaathi AI assistant.
 */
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

/**
 * Weekly sustainability pledge presented in the Community Action Center.
 */
export interface CommunityChallenge {
  id: string;
  title: string;
  category: string;
  description: string;
  weekly_target: string;
  estimated_co2e_saving_hint: string;
  difficulty: "Easy" | "Moderate" | "High Impact";
}

/**
 * Illustrative neighborhood metric displayed alongside transparency notes.
 */
export interface SampleCommunityMetric {
  label: string;
  value: string;
  is_sample_benchmark: boolean;
  note: string;
}

/**
 * Community Action Center overview payload containing challenges and benchmarks.
 */
export interface CommunityOverviewResponse {
  challenges: CommunityChallenge[];
  sample_benchmarks: SampleCommunityMetric[];
  data_transparency_note: string;
  real_aggregate_participants: number;
}

/**
 * Backend service health and external integration readiness status.
 */
export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  gemini_configured: boolean;
  cpcb_configured: boolean;
}
