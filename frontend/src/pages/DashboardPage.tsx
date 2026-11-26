import {
  CalendarClock,
  Clock,
  Droplets,
  FlaskConical,
  MapPin,
  MessageSquareText,
  RefreshCw,
  Thermometer,
  Wind,
} from "lucide-react";
import type { AirQualitySnapshot, LocationResult, PageId } from "../types";
import { formatTimestampReadable } from "../utils/aqi";
import { DataSourcePill } from "../components/common/DataSourcePill";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";
import { StatusBadge } from "../components/common/StatusBadge";
import { ForecastChart } from "../components/dashboard/ForecastChart";
import { PollutantCard } from "../components/dashboard/PollutantCard";
import { SmartAlertsPanel } from "../components/dashboard/SmartAlertsPanel";

interface DashboardPageProps {
  location: LocationResult;
  snapshot: AirQualitySnapshot | null;
  loading: boolean;
  error: string | null;
  onToggleDemoFallback: (val: boolean) => void;
  onRefresh: () => void;
  onOpenLocationModal: () => void;
  onNavigate: (page: PageId) => void;
}

export function DashboardPage({
  location,
  snapshot,
  loading,
  error,
  onToggleDemoFallback,
  onRefresh,
  onOpenLocationModal,
  onNavigate,
}: DashboardPageProps) {
  if (loading && !snapshot) {
    return (
      <div className="space-y-4">
        <LoadingCard lines={4} />
        <LoadingCard lines={5} />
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

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Smart Air Quality Dashboard</h1>
          <p className="text-sm text-slate-600">
            Real-time pollutant estimates, Indian NAQI categorization, and 24-hour forecast trends.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={onOpenLocationModal} className="btn-secondary">
            <MapPin className="h-4 w-4 text-teal-600" aria-hidden="true" />
            <span>Change City</span>
          </button>
          <button type="button" onClick={onRefresh} disabled={loading} className="btn-primary">
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
            <span>Refresh Data</span>
          </button>
        </div>
      </div>

      {/* Unavailable Provider Banner */}
      {isUnavailable && (
        <div className="card-surface border-amber-300 bg-amber-50 p-5" role="alert">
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
              className="btn-secondary shrink-0 border-amber-300 bg-white text-amber-900"
            >
              <FlaskConical className="h-4 w-4" aria-hidden="true" />
              <span>Load Sample Smog Preview</span>
            </button>
          </div>
        </div>
      )}

      {/* Demo Active Notice */}
      {snapshot.provenance.is_demo_data && (
        <div className="card-surface flex flex-col gap-3 border-amber-300 bg-amber-50/90 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2.5">
            <FlaskConical className="mt-0.5 h-5 w-5 shrink-0 text-amber-800" aria-hidden="true" />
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
      <section className="card-surface p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <MapPin className="h-5 w-5 text-teal-600" aria-hidden="true" />
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                {snapshot.location.name}
                {snapshot.location.state ? `, ${snapshot.location.state}` : ""}
              </h2>
              <p className="text-xs text-slate-500">
                Lat {snapshot.location.latitude.toFixed(3)}, Lon{" "}
                {snapshot.location.longitude.toFixed(3)}
              </p>
            </div>
          </div>
          <DataSourcePill provenance={snapshot.provenance} />
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-5">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Estimated Indian National AQI (NAQI)
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-4">
              <span className="text-6xl font-extrabold tracking-tight text-slate-900">
                {snapshot.indian_aqi ?? "—"}
              </span>
              <div className="space-y-1.5">
                <StatusBadge
                  category={snapshot.category.category}
                  tone={snapshot.category.badge_tone}
                />
                {snapshot.category.dominant_pollutant && (
                  <p className="text-xs font-semibold text-slate-600">
                    Dominant Pollutant: {snapshot.category.dominant_pollutant}
                  </p>
                )}
              </div>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-700">
              {snapshot.category.short_guidance}
            </p>
            <div className="mt-4 flex flex-wrap gap-3 text-xs text-slate-500">
              <span>US AQI: {snapshot.us_aqi ?? "—"}</span>
              <span>•</span>
              <span>European AQI: {snapshot.european_aqi ?? "—"}</span>
            </div>
          </div>

          {/* Weather & Windows */}
          <div className="grid gap-3 sm:grid-cols-3 lg:col-span-7">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                <Thermometer className="h-4 w-4 text-teal-600" aria-hidden="true" />
                <span>Temperature</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold text-slate-900">
                {snapshot.weather.temperature_c !== null
                  ? `${snapshot.weather.temperature_c.toFixed(1)}°C`
                  : "—"}
              </p>
              <p className="mt-1 text-xs text-slate-500">Surface 2m air temp</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                <Droplets className="h-4 w-4 text-teal-600" aria-hidden="true" />
                <span>Humidity</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold text-slate-900">
                {snapshot.weather.humidity_pct !== null
                  ? `${Math.round(snapshot.weather.humidity_pct)}%`
                  : "—"}
              </p>
              <p className="mt-1 text-xs text-slate-500">Relative humidity</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                <Wind className="h-4 w-4 text-teal-600" aria-hidden="true" />
                <span>Wind Speed</span>
              </div>
              <p className="mt-2 text-2xl font-extrabold text-slate-900">
                {snapshot.weather.wind_speed_kmh !== null
                  ? `${snapshot.weather.wind_speed_kmh.toFixed(1)} km/h`
                  : "—"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {(snapshot.weather.wind_speed_kmh ?? 10) < 6
                  ? "Low dispersion"
                  : "Moderate mixing"}
              </p>
            </div>

            <div className="rounded-xl border border-teal-100 bg-teal-50/60 p-4 sm:col-span-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-teal-800">
                    Forecasted Cleaner Window
                  </p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {snapshot.best_outdoor_window || "Midday (12:00 - 16:00)"}
                  </p>
                </div>
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-rose-800">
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
        <div className="mt-5 flex flex-col gap-2 border-t border-slate-100 pt-4 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-1.5">
            <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              Last updated: {formatTimestampReadable(snapshot.provenance.last_updated_iso)} •{" "}
              {snapshot.provenance.freshness_label}
            </span>
          </div>
          <span>Provider: {snapshot.provenance.primary_provider}</span>
        </div>
        <p className="mt-2 text-xs text-slate-500">{snapshot.provenance.limitations_note}</p>

        {snapshot.cpcb_station && (
          <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950">
            <strong>{snapshot.cpcb_station.source_label}:</strong>{" "}
            {snapshot.cpcb_station.station_name} ({snapshot.cpcb_station.city}) —{" "}
            {snapshot.cpcb_station.pollutant_id}: {snapshot.cpcb_station.pollutant_avg ?? "N/A"} (
            {snapshot.cpcb_station.last_update || "recent"})
          </div>
        )}
      </section>

      {/* Pollutants Grid */}
      <section aria-labelledby="pollutants-heading">
        <h2 id="pollutants-heading" className="mb-3 text-lg font-bold text-slate-900">
          Pollutant Breakdown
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
        <section className="card-surface p-5 lg:col-span-7">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-base font-bold text-slate-900">24-Hour Air Quality Forecast</h3>
              <p className="text-xs text-slate-500">
                Hourly estimated Indian AQI and PM2.5 (µg/m³) trajectory for {location.name}.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => onNavigate("routine")}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <CalendarClock className="h-3.5 w-3.5 text-teal-600" aria-hidden="true" />
                <span>Adapt Routine</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate("assistant")}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <MessageSquareText className="h-3.5 w-3.5 text-teal-600" aria-hidden="true" />
                <span>Ask AI</span>
              </button>
            </div>
          </div>
          <ForecastChart hourly={snapshot.hourly_forecast} />
        </section>

        <section className="lg:col-span-5">
          <SmartAlertsPanel alerts={snapshot.alerts} />
        </section>
      </div>
    </div>
  );
}
