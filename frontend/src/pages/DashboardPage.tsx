import type { ReactElement } from "react";
import {
  Baby,
  CalendarClock,
  Clock,
  CloudSun,
  Database,
  Droplets,
  FlaskConical,
  GraduationCap,
  HeartPulse,
  MapPin,
  MessageSquareText,
  RefreshCw,
  ShieldAlert,
  Stethoscope,
  Thermometer,
  UserRound,
  Wind,
  type LucideIcon,
} from "lucide-react";
import { translations, type Language } from "../i18n/translations";
import type {
  AirQualitySnapshot,
  HouseholdProfileSettings,
  LocationResult,
  PageId,
} from "../types";
import {
  AQI_MODERATE_MAX,
  AQI_POOR_MAX,
  AQI_SATISFACTORY_MAX,
  AQI_VERY_POOR_MAX,
  formatTimestampReadable,
} from "../utils/aqi";
import { DataSourcePill } from "../components/common/DataSourcePill";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";
import { StatusBadge } from "../components/common/StatusBadge";
import { ForecastChart } from "../components/dashboard/ForecastChart";
import { PollutantCard } from "../components/dashboard/PollutantCard";
import { SmartAlertsPanel } from "../components/dashboard/SmartAlertsPanel";

/** Number of skeleton lines in the primary dashboard loading placeholder. */
const LOADING_HERO_LINES = 4;

/** Number of skeleton lines in the secondary dashboard loading placeholder. */
const LOADING_GRID_LINES = 5;

/** Decimal precision displayed for geographic latitude and longitude coordinates. */
const COORDINATE_DISPLAY_DECIMALS = 3;

/** Decimal precision displayed for temperature and wind speed metrics. */
const WEATHER_DISPLAY_DECIMALS = 1;

/** Fallback wind speed in km/h when atmospheric wind speed is unavailable. */
const FALLBACK_WIND_SPEED_KMH = 10;

/** Wind speed threshold below which pollutant dispersion is labeled low. */
const LOW_DISPERSION_WIND_KMH = 6;

/** Calendar month numbers (1-indexed) used for seasonal smog context messaging. */
const MONTH_JANUARY = 1;
const MONTH_FEBRUARY = 2;
const MONTH_MAY = 5;
const MONTH_OCTOBER = 10;
const MONTH_NOVEMBER = 11;
const MONTH_DECEMBER = 12;

/**
 * Props accepted by the `DashboardPage` component.
 */
export interface DashboardPageProps {
  location: LocationResult;
  snapshot: AirQualitySnapshot | null;
  loading: boolean;
  error: string | null;
  onToggleDemoFallback: (val: boolean) => void;
  onRefresh: () => void;
  onOpenLocationModal: () => void;
  onNavigate: (page: PageId) => void;
  language?: Language;
  householdProfile?: HouseholdProfileSettings;
}

/**
 * Seasonal air-quality summary shown in the dashboard context banner.
 */
interface SeasonalContext {
  seasonTag: string;
  title: string;
  body: string;
  tip: string;
}

/**
 * School and outdoor activity guidance tier derived from current Indian NAQI.
 */
interface SchoolAdvisory {
  badge: string;
  toneClass: string;
  headline: string;
  points: string[];
}

/**
 * Population-specific vulnerability guidance card shown on the dashboard.
 */
interface VulnerableGuidanceCard {
  icon: LucideIcon;
  title: string;
  status: string;
  guidance: string;
}

/**
 * Builds seasonal Indian pollution context messaging based on the current calendar
 * month and active Indian NAQI reading.
 *
 * @param aqi - Current numeric Indian NAQI value, or `null` if unavailable.
 * @returns Seasonal tag, headline, explanation, and practical household tip.
 */
function getSeasonalContext(aqi: number | null): SeasonalContext {
  const month = new Date().getMonth() + 1;
  if (month === MONTH_OCTOBER || month === MONTH_NOVEMBER) {
    return {
      seasonTag: "Oct–Nov • Post-Monsoon Smog & Harvest Season",
      title: "Crop Burning, Festival Emissions & Cooling Nights",
      body: "During October–November, regional paddy stubble smoke plumes, Diwali/festival firecrackers, and dropping night temperatures slow down pollutant dispersion across Indian cities—especially in the Indo-Gangetic Plain.",
      tip:
        aqi !== null && aqi > AQI_MODERATE_MAX
          ? "With current AQI elevated, schedule essential outdoor errands for warmer midday hours (12:00–16:00) and keep windows shut at dawn and dusk."
          : "Even on milder afternoons, check evening forecast spikes before planning outdoor walks or cross-ventilation.",
    };
  }
  if (month === MONTH_DECEMBER || month === MONTH_JANUARY) {
    return {
      seasonTag: "Dec–Jan • Peak Winter Inversion Window",
      title: "Thermal Inversion Traps Ground-Level Smog",
      body: "Cold winter nights create a shallow atmospheric boundary layer that traps traffic exhaust, road dust, and local biomass/heating smoke close to breathing height until late morning sunlight warms the surface.",
      tip: "Avoid early-morning outdoor jogging before 09:30; midday remains the safest dispersion window.",
    };
  }
  if (month >= MONTH_FEBRUARY && month <= MONTH_MAY) {
    return {
      seasonTag: "Feb–May • Pre-Monsoon Dust & Ozone Season",
      title: "Coarse Dust (PM10) & Afternoon Ozone Awareness",
      body: "Dry winds and construction corridors elevate coarse PM10 dust, while stronger afternoon sunlight can increase ground-level ozone (O3) along busy traffic corridors.",
      tip: "Prefer shaded/indoor exercise during dusty afternoons and wet-mop balconies instead of dry sweeping.",
    };
  }
  return {
    seasonTag: "Jun–Sep • Monsoon Dispersion Season",
    title: "Rain Washout Helps Lower Particulates",
    body: "Monsoon showers and stronger winds generally improve PM2.5/PM10 dispersion, though localized traffic corridors and indoor dampness/smoke still require attention.",
    tip: "Use rain-cleared afternoons for natural cross-ventilation while keeping kitchen exhaust active.",
  };
}

/**
 * Derives school assembly, recess, and outdoor sports guidance aligned with Indian
 * NAQI severity bands.
 *
 * @param aqi - Current numeric Indian NAQI value, or `null` if unavailable.
 * @returns School advisory badge, contrast-safe styling classes, and action checklist.
 */
function getSchoolAdvisory(aqi: number | null): SchoolAdvisory {
  if (aqi === null) {
    return {
      badge: "Data Unavailable",
      toneClass: "border-slate-200 bg-slate-50 text-slate-800",
      headline: "Verify local station readings before outdoor school activities",
      points: [
        "Check visibility and local CPCB Sameer app updates before morning assembly or sports.",
        "Keep asthma reliever inhalers accessible in school medical rooms.",
      ],
    };
  }
  if (aqi <= AQI_SATISFACTORY_MAX) {
    return {
      badge: "Normal Operations (AQI 0–100)",
      toneClass: "border-emerald-200 bg-emerald-50/70 text-emerald-950",
      headline: "Regular outdoor assembly, recess, and sports can proceed",
      points: [
        "Standard outdoor PT and playground breaks are appropriate for most students.",
        "Children with active asthma should continue carrying prescribed inhalers.",
      ],
    };
  }
  if (aqi <= AQI_MODERATE_MAX) {
    return {
      badge: "Moderate Caution (AQI 101–200)",
      toneClass: "border-amber-200 bg-amber-50/80 text-amber-950",
      headline: "Limit prolonged high-exertion outdoor sports for sensitive students",
      points: [
        "Keep morning assemblies concise and schedule heavy running/athletics closer to midday.",
        "Provide indoor rest options for students experiencing coughing, wheezing, or eye irritation.",
      ],
    };
  }
  if (aqi <= AQI_POOR_MAX) {
    return {
      badge: "Poor Air Advisory (AQI 201–300)",
      toneClass: "border-orange-200 bg-orange-50/80 text-orange-950",
      headline: "Shift morning assemblies and vigorous PT indoors",
      points: [
        "Avoid outdoor sports tournaments and prolonged playground exertion.",
        "Encourage well-fitted masks during open-road bus stops or walking commutes.",
      ],
    };
  }
  if (aqi <= AQI_VERY_POOR_MAX) {
    return {
      badge: "Very Poor Alert (AQI 301–400)",
      toneClass: "border-rose-200 bg-rose-50/80 text-rose-950",
      headline: "Suspend outdoor school activities; keep classrooms closed & ventilated safely",
      points: [
        "Cancel all outdoor sports, assemblies, and open-air recess; conduct indoor classroom activities.",
        "Watch for state/district GRAP Stage III directives regarding primary-grade hybrid schedules.",
      ],
    };
  }
  return {
    badge: "Severe Emergency (AQI 401+)",
    toneClass: "border-red-300 bg-red-50 text-red-950",
    headline: "Strict indoor stay & follow district GRAP Stage III/IV school closure orders",
    points: [
      "Zero outdoor exposure for students; switch to online/hybrid schooling where directed by local authorities.",
      "Use N95/KN95 masks for unavoidable transit and run HEPA filtration indoors if available.",
    ],
  };
}

/**
 * Generates tailored exposure-reduction cards for children, senior citizens, and
 * households managing respiratory or cardiac sensitivities.
 *
 * @param aqi - Current numeric Indian NAQI value, or `null` if unavailable.
 * @returns Ordered list of vulnerable-group advisory cards.
 */
function getVulnerableGuidance(aqi: number | null): VulnerableGuidanceCard[] {
  const highRisk = aqi !== null && aqi > AQI_MODERATE_MAX;
  const severeRisk = aqi !== null && aqi > AQI_POOR_MAX;
  return [
    {
      icon: Baby,
      title: "Children & Infants",
      status: severeRisk ? "Stay Indoors" : highRisk ? "Limit Outdoor Play" : "Standard Precaution",
      guidance: severeRisk
        ? "Avoid parks and outdoor play completely; keep play indoors, use wet mopping to reduce settled dust, and monitor for cough or throat irritation."
        : highRisk
          ? "Shift evening park play indoors; avoid early-morning bus-stop waits without a well-fitted mask when possible."
          : "Prefer green/park areas away from main roads and keep hydration steady.",
    },
    {
      icon: UserRound,
      title: "Senior Citizens (60+)",
      status: severeRisk ? "High Caution" : highRisk ? "Skip Dawn Walks" : "Midday Walks Best",
      guidance: severeRisk
        ? "Avoid morning and evening outdoor walks; do gentle indoor stretching and keep blood-pressure/cardiac medications on schedule."
        : highRisk
          ? "Replace 06:00–08:30 dawn walks with indoor walking or brief 13:00–16:00 afternoon strolls."
          : "Avoid heavy roadside traffic during morning walks and monitor breathlessness.",
    },
    {
      icon: HeartPulse,
      title: "Asthma, COPD & Heart Patients",
      status: severeRisk ? "Critical Precaution" : highRisk ? "Carry Reliever" : "Monitor Symptoms",
      guidance: severeRisk
        ? "Stay indoors with windows sealed during peak smog, avoid incense/agarbatti or frying smoke, and consult your doctor immediately if breathing tightens."
        : highRisk
          ? "Keep prescribed rescue inhalers handy, avoid outdoor exertion, and wear a well-fitted N95/KN95 mask in traffic."
          : "Avoid sudden exposure to vehicular fumes, mosquito coils, or biomass smoke.",
    },
  ];
}

/**
 * Renders the Smart Air Quality Dashboard displaying Indian NAQI, seasonal context,
 * vulnerable-group & school advisories, pollutant cards, 24-hour forecast charts,
 * smart threshold alerts, and CPCB/medical notes.
 *
 * @param props - Active city, live snapshot, loading/error states, handlers, language, and household profile.
 * @returns The rendered dashboard element, loading placeholder, error state, or `null`.
 */
export function DashboardPage({
  location,
  snapshot,
  loading,
  error,
  onToggleDemoFallback,
  onRefresh,
  onOpenLocationModal,
  onNavigate,
  language = "en",
  householdProfile,
}: DashboardPageProps): ReactElement | null {
  const t = translations[language];

  if (loading && !snapshot) {
    return (
      <div className="space-y-4">
        <LoadingCard lines={LOADING_HERO_LINES} />
        <LoadingCard lines={LOADING_GRID_LINES} />
      </div>
    );
  }

  if (error) {
    return (
      <ErrorState
        title="Could not connect to HawaSaathi backend"
        message={error}
        onRetry={onRefresh}
      />
    );
  }

  if (!snapshot) return null;

  const isUnavailable = snapshot.status === "unavailable";
  const seasonal = getSeasonalContext(snapshot.indian_aqi);
  const schoolAdvisory = getSchoolAdvisory(snapshot.indian_aqi);
  const vulnerableCards = getVulnerableGuidance(snapshot.indian_aqi);

  const hasConfiguredVulnerable =
    householdProfile &&
    (householdProfile.familyGroups.includes("child") ||
      householdProfile.familyGroups.includes("elderly") ||
      householdProfile.healthConditions.some((c) => c !== "none"));

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">{t.dashboard.title}</h1>
          <p className="text-sm text-slate-600">{t.dashboard.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={onOpenLocationModal} className="btn-secondary">
            <MapPin className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>{t.common.changeCity}</span>
          </button>
          <button type="button" onClick={onRefresh} disabled={loading} className="btn-primary">
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
            <span>{t.common.refreshData}</span>
          </button>
        </div>
      </div>

      {/* Seasonal Context Banner */}
      <section
        role="region"
        aria-labelledby="seasonal-context-heading"
        className="card-surface border-teal-200 bg-gradient-to-r from-teal-50/80 via-white to-sky-50/70 p-4 sm:p-5"
      >
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-teal-100 p-2.5 text-teal-900">
            <CloudSun className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-teal-900">
                {t.dashboard.seasonalBannerTitle}
              </span>
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-700 ring-1 ring-teal-200">
                {seasonal.seasonTag}
              </span>
            </div>
            <h2 id="seasonal-context-heading" className="mt-1 text-sm font-bold text-slate-900">
              {seasonal.title}
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-slate-700">{seasonal.body}</p>
            <p className="mt-1.5 text-xs font-semibold text-teal-900">Action Tip: {seasonal.tip}</p>
          </div>
        </div>
      </section>

      {/* Unavailable Provider Banner */}
      {isUnavailable && (
        <div
          className="card-surface border-amber-300 bg-amber-50 p-5"
          role="alert"
          aria-live="assertive"
        >
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-base font-bold text-amber-950">
                Live Air-Quality Data Unavailable
              </h2>
              <p className="mt-1 text-sm text-amber-900">{snapshot.error_message}</p>
            </div>
            <button
              type="button"
              onClick={() => onToggleDemoFallback(true)}
              className="btn-secondary shrink-0 border-amber-300 bg-white text-amber-950"
            >
              <FlaskConical className="h-4 w-4" aria-hidden="true" />
              <span>Load Sample Smog Preview</span>
            </button>
          </div>
        </div>
      )}

      {/* Demo Active Notice */}
      {snapshot.provenance.is_demo_data && (
        <div
          role="status"
          aria-live="polite"
          className="card-surface flex flex-col gap-3 border-amber-300 bg-amber-50/90 p-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <FlaskConical className="mt-0.5 h-5 w-5 shrink-0 text-amber-900" aria-hidden="true" />
            <div>
              <p className="text-sm font-bold text-amber-950">
                Viewing Sample Winter Smog Data (Offline Demonstration Mode)
              </p>
              <p className="text-xs text-amber-900">{snapshot.provenance.limitations_note}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onToggleDemoFallback(false)}
            className="btn-secondary shrink-0 text-xs"
          >
            Return to Live Feed
          </button>
        </div>
      )}

      {/* Main AQI & Weather Hero Card */}
      <section
        role="region"
        aria-labelledby="dashboard-location-heading"
        aria-live="polite"
        className="card-surface p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <MapPin className="h-5 w-5 text-teal-700" aria-hidden="true" />
            <div>
              <h2 id="dashboard-location-heading" className="text-lg font-bold text-slate-900">
                {snapshot.location.name}
                {snapshot.location.state ? `, ${snapshot.location.state}` : ""}
              </h2>
              <p className="text-xs text-slate-600">
                Lat {snapshot.location.latitude.toFixed(COORDINATE_DISPLAY_DECIMALS)}, Lon{" "}
                {snapshot.location.longitude.toFixed(COORDINATE_DISPLAY_DECIMALS)}
              </p>
            </div>
          </div>
          <DataSourcePill provenance={snapshot.provenance} />
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-5">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
              Estimated Indian National AQI (NAQI)
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-4">
              <span className="text-6xl font-extrabold tracking-tight text-slate-900">
                {snapshot.indian_aqi !== null ? (
                  snapshot.indian_aqi
                ) : (
                  <>
                    <span aria-hidden="true">—</span>
                    <span className="sr-only">Unavailable</span>
                  </>
                )}
              </span>
              <div className="space-y-1.5">
                <StatusBadge
                  category={snapshot.category.category}
                  tone={snapshot.category.badge_tone}
                />
                {snapshot.category.dominant_pollutant && (
                  <p className="text-xs font-semibold text-slate-700">
                    Dominant Pollutant: {snapshot.category.dominant_pollutant}
                  </p>
                )}
              </div>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-700">
              {snapshot.category.short_guidance}
            </p>
            <div className="mt-4 flex flex-wrap gap-3 text-xs text-slate-600">
              <span>
                US AQI:{" "}
                {snapshot.us_aqi !== null ? (
                  snapshot.us_aqi
                ) : (
                  <>
                    <span aria-hidden="true">—</span>
                    <span className="sr-only">Unavailable</span>
                  </>
                )}
              </span>
              <span aria-hidden="true">•</span>
              <span>
                European AQI:{" "}
                {snapshot.european_aqi !== null ? (
                  snapshot.european_aqi
                ) : (
                  <>
                    <span aria-hidden="true">—</span>
                    <span className="sr-only">Unavailable</span>
                  </>
                )}
              </span>
            </div>
          </div>

          {/* Weather & Windows */}
          <div className="grid gap-3 sm:grid-cols-3 lg:col-span-7">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-600">
                <Thermometer className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>Temperature</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold text-slate-900">
                {snapshot.weather.temperature_c !== null ? (
                  `${snapshot.weather.temperature_c.toFixed(WEATHER_DISPLAY_DECIMALS)}°C`
                ) : (
                  <>
                    <span aria-hidden="true">—</span>
                    <span className="sr-only">Not available</span>
                  </>
                )}
              </p>
              <p className="mt-1 text-xs text-slate-600">Surface 2m air temp</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-600">
                <Droplets className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>Humidity</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold text-slate-900">
                {snapshot.weather.humidity_pct !== null ? (
                  `${Math.round(snapshot.weather.humidity_pct)}%`
                ) : (
                  <>
                    <span aria-hidden="true">—</span>
                    <span className="sr-only">Not available</span>
                  </>
                )}
              </p>
              <p className="mt-1 text-xs text-slate-600">Relative humidity</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-600">
                <Wind className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>Wind Speed</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold text-slate-900">
                {snapshot.weather.wind_speed_kmh !== null ? (
                  `${snapshot.weather.wind_speed_kmh.toFixed(WEATHER_DISPLAY_DECIMALS)} km/h`
                ) : (
                  <>
                    <span aria-hidden="true">—</span>
                    <span className="sr-only">Not available</span>
                  </>
                )}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {(snapshot.weather.wind_speed_kmh ?? FALLBACK_WIND_SPEED_KMH) <
                LOW_DISPERSION_WIND_KMH
                  ? "Low dispersion"
                  : "Moderate mixing"}
              </p>
            </div>

            <div className="rounded-xl border border-teal-100 bg-teal-50/60 p-4 sm:col-span-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-teal-900">
                    Forecasted Cleaner Window
                  </p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {snapshot.best_outdoor_window || "Midday (12:00 - 16:00)"}
                  </p>
                </div>
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-rose-900">
                    Forecasted Peak Smog Window
                  </p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {snapshot.peak_pollution_window || "Early morning / late evening"}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Provenance Footer */}
        <div className="mt-5 flex flex-col gap-2 border-t border-slate-100 pt-4 text-xs text-slate-600 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-1.5">
            <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              Last updated: {formatTimestampReadable(snapshot.provenance.last_updated_iso)} •{" "}
              {snapshot.provenance.freshness_label}
            </span>
          </div>
          <span>Provider: {snapshot.provenance.primary_provider}</span>
        </div>
        <p className="mt-2 text-xs text-slate-600">{snapshot.provenance.limitations_note}</p>

        {snapshot.cpcb_station && (
          <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950">
            <strong>{snapshot.cpcb_station.source_label}:</strong>{" "}
            {snapshot.cpcb_station.station_name} ({snapshot.cpcb_station.city}) —{" "}
            {snapshot.cpcb_station.pollutant_id}: {snapshot.cpcb_station.pollutant_avg ?? "N/A"} (
            {snapshot.cpcb_station.last_update || "recent"})
          </div>
        )}
      </section>

      {/* Vulnerable Groups Health Advisory + School Advisory */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section
          role="region"
          aria-labelledby="vulnerable-advisory-heading"
          className="card-surface p-5 lg:col-span-7"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <HeartPulse className="h-5 w-5 text-rose-700" aria-hidden="true" />
              <h2 id="vulnerable-advisory-heading" className="text-base font-bold text-slate-900">
                {t.dashboard.vulnerableTitle}
              </h2>
            </div>
            {hasConfiguredVulnerable && (
              <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-bold text-rose-900">
                Active Household Sensitivity Profile
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-slate-600">
            Tailored exposure-reduction guidance based on {location.name}&apos;s current NAQI (
            {snapshot.indian_aqi ?? "N/A"}).
          </p>

          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {vulnerableCards.map((card) => {
              const Icon = card.icon;
              return (
                <div
                  key={card.title}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
                >
                  <div className="flex items-center gap-2">
                    <Icon className="h-4 w-4 text-teal-800" aria-hidden="true" />
                    <h3 className="text-xs font-bold text-slate-900">{card.title}</h3>
                  </div>
                  <span className="mt-1.5 inline-block rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-slate-800 ring-1 ring-slate-200">
                    {card.status}
                  </span>
                  <p className="mt-2 text-xs leading-relaxed text-slate-600">{card.guidance}</p>
                </div>
              );
            })}
          </div>
        </section>

        <section
          role="region"
          aria-labelledby="school-advisory-heading"
          className={`card-surface border p-5 lg:col-span-5 ${schoolAdvisory.toneClass}`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <GraduationCap className="h-5 w-5" aria-hidden="true" />
              <h2 id="school-advisory-heading" className="text-base font-bold">
                {t.dashboard.schoolAdvisoryTitle}
              </h2>
            </div>
            <span className="rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
              {schoolAdvisory.badge}
            </span>
          </div>
          <p className="mt-3 text-sm font-bold">{schoolAdvisory.headline}</p>
          <ul className="mt-2.5 list-disc space-y-1.5 pl-4 text-xs leading-relaxed">
            {schoolAdvisory.points.map((pt, i) => (
              <li key={i}>{pt}</li>
            ))}
          </ul>
          <p className="mt-3 border-t border-current/15 pt-2 text-[11px]">
            Always follow official state/municipal GRAP notifications and school circulars for
            closures or timing changes.
          </p>
        </section>
      </div>

      {/* Pollutants Grid */}
      <section role="region" aria-labelledby="pollutants-heading">
        <h2 id="pollutants-heading" className="mb-3 text-lg font-bold text-slate-900">
          {t.dashboard.pollutantsHeading}
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <PollutantCard
            name="Fine Particulates"
            formula="PM2.5"
            value={snapshot.pollutants.pm2_5}
            unit="µg/m³"
            referenceNote="India 24h NAAQS: 60 µg/m³"
            isDominant={snapshot.category.dominant_pollutant === "PM2.5"}
          />
          <PollutantCard
            name="Coarse Particulates"
            formula="PM10"
            value={snapshot.pollutants.pm10}
            unit="µg/m³"
            referenceNote="India 24h NAAQS: 100 µg/m³"
            isDominant={snapshot.category.dominant_pollutant === "PM10"}
          />
          <PollutantCard
            name="Nitrogen Dioxide"
            formula="NO2"
            value={snapshot.pollutants.no2}
            unit="µg/m³"
            referenceNote="Traffic & combustion indicator"
            isDominant={snapshot.category.dominant_pollutant === "NO2"}
          />
          <PollutantCard
            name="Ground Ozone"
            formula="O3"
            value={snapshot.pollutants.o3}
            unit="µg/m³"
            referenceNote="Often peaks on sunny afternoons"
            isDominant={snapshot.category.dominant_pollutant === "O3"}
          />
          <PollutantCard
            name="Carbon Monoxide"
            formula="CO"
            value={snapshot.pollutants.co}
            unit="mg/m³"
            referenceNote="Incomplete combustion gas"
            isDominant={snapshot.category.dominant_pollutant === "CO"}
          />
        </div>
      </section>

      {/* Forecast Chart + Smart Alerts */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section
          role="region"
          aria-labelledby="forecast-heading"
          className="card-surface p-5 lg:col-span-7"
        >
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 id="forecast-heading" className="text-base font-bold text-slate-900">
                {t.dashboard.forecastHeading}
              </h2>
              <p className="text-xs text-slate-600">
                Hourly estimated Indian AQI and PM2.5 (µg/m³) trajectory for {location.name}.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => onNavigate("routine")}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <CalendarClock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                <span>{t.dashboard.adaptRoutine}</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate("assistant")}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <MessageSquareText className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                <span>{t.dashboard.askAi}</span>
              </button>
            </div>
          </div>
          <ForecastChart hourly={snapshot.hourly_forecast} />
        </section>

        <section
          role="region"
          aria-label="Smart threshold alerts panel"
          className="lg:col-span-5"
        >
          <SmartAlertsPanel alerts={snapshot.alerts} />
        </section>
      </div>

      {/* CPCB Data Source Messaging Note + Medical Disclaimer */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section
          role="region"
          aria-labelledby="cpcb-note-heading"
          className="card-surface border-sky-200 bg-sky-50/50 p-5"
        >
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-sky-100 p-2 text-sky-900">
              <Database className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <h2 id="cpcb-note-heading" className="text-sm font-bold text-slate-900">
                {t.dashboard.cpcbNoteTitle}
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-slate-700">
                HawaSaathi classifies air quality using India&apos;s Central Pollution Control
                Board (CPCB) 6-band National Air Quality Index (NAQI: Good 0–50 to Severe 401–500).
                Official CPCB bulletins use 24-hour rolling averages for PM2.5/PM10/NO2 and 8-hour
                averages for O3/CO; here, CPCB breakpoints are applied to live hourly atmospheric
                estimates (and optional <code className="font-mono">data.gov.in</code> CPCB ground
                station snapshots when configured) so households can spot rapid morning/evening
                spikes early.
              </p>
            </div>
          </div>
        </section>

        <section
          role="region"
          aria-labelledby="medical-disclaimer-heading"
          className="card-surface border-slate-200 bg-slate-50 p-5"
        >
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-slate-200 p-2 text-slate-800">
              <Stethoscope className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <h2 id="medical-disclaimer-heading" className="text-sm font-bold text-slate-900">
                {t.dashboard.medicalDisclaimerTitle}
              </h2>
              <p className="mt-1 flex items-start gap-1.5 text-xs leading-relaxed text-slate-600">
                <ShieldAlert
                  className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700"
                  aria-hidden="true"
                />
                <span>
                  HawaSaathi provides informational environmental intelligence and preventive daily
                  guidance only. It does not offer medical diagnoses, prescriptions, or emergency
                  care. Individuals with asthma, COPD, heart disease, or acute respiratory distress
                  should consult a qualified physician and follow their prescribed treatment plan.
                </span>
              </p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
