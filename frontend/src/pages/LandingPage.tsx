import {
  ArrowRight,
  Calculator,
  CalendarClock,
  Home,
  LayoutDashboard,
  MapPin,
  MessageSquareText,
  ShieldCheck,
  Users,
  Wind,
} from "lucide-react";
import type { AirQualitySnapshot, LocationResult, PageId } from "../types";
import { DataSourcePill } from "../components/common/DataSourcePill";
import { StatusBadge } from "../components/common/StatusBadge";

interface LandingPageProps {
  location: LocationResult;
  snapshot: AirQualitySnapshot | null;
  onNavigate: (page: PageId) => void;
  onOpenLocationModal: () => void;
}

const FEATURES: Array<{
  page: PageId;
  title: string;
  desc: string;
  icon: typeof LayoutDashboard;
}> = [
  {
    page: "dashboard",
    title: "Smart Air Quality Dashboard",
    desc: "Live pollutant readings, Indian NAQI category, weather dispersion context, and 24-hour forecasts.",
    icon: LayoutDashboard,
  },
  {
    page: "routine",
    title: "AI Daily Routine Planner",
    desc: "Morning, afternoon, and evening schedules adapted to your commute, household routine, and city smog.",
    icon: CalendarClock,
  },
  {
    page: "indoor",
    title: "Indoor Air Quality Assistant",
    desc: "Source control, cooking exhaust, ventilation timing, and dust-hygiene checklists without fake sensor claims.",
    icon: Home,
  },
  {
    page: "calculator",
    title: "Emission Impact Calculator",
    desc: "Transparent CO2e savings across metro/carpool shifts, household electricity, and waste diversion.",
    icon: Calculator,
  },
  {
    page: "assistant",
    title: "HawaSaathi AI Companion",
    desc: "Context-aware Gemini assistant grounded in your selected city's live air quality and forecasts.",
    icon: MessageSquareText,
  },
  {
    page: "community",
    title: "Community Action Center",
    desc: "Track weekly family clean-air pledges, carpool awareness, and zero-waste-burning goals.",
    icon: Users,
  },
];

export function LandingPage({
  location,
  snapshot,
  onNavigate,
  onOpenLocationModal,
}: LandingPageProps) {
  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="card-surface overflow-hidden p-6 sm:p-10">
        <div className="grid gap-8 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-bold text-teal-800">
              <Wind className="h-3.5 w-3.5" aria-hidden="true" />
              <span>AI-Powered Urban Air Quality Companion for India</span>
            </div>
            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
              Breathe Smarter. Live Healthier.{" "}
              <span className="text-teal-700">Build a Cleaner Tomorrow.</span>
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-600">
              HawaSaathi turns real atmospheric air-quality forecasts into clear, practical daily
              decisions for Indian households—from choosing safer outdoor windows during winter
              smog to improving indoor air hygiene and cutting daily commute emissions.
            </p>

            <div className="mt-6 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => onNavigate("dashboard")}
                className="btn-primary"
              >
                <span>Open Air Dashboard</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate("routine")}
                className="btn-secondary"
              >
                <CalendarClock className="h-4 w-4 text-teal-600" aria-hidden="true" />
                <span>Plan Today&apos;s Routine</span>
              </button>
              <button
                type="button"
                onClick={onOpenLocationModal}
                className="btn-secondary"
              >
                <MapPin className="h-4 w-4 text-slate-500" aria-hidden="true" />
                <span>Change City ({location.name})</span>
              </button>
            </div>
          </div>

          {/* Live Snapshot Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Selected City Snapshot
                </span>
                <span className="text-xs font-semibold text-slate-700">{location.name}</span>
              </div>

              {snapshot && snapshot.status === "ok" ? (
                <div className="mt-4 space-y-4">
                  <div className="flex items-end justify-between gap-4">
                    <div>
                      <p className="text-xs font-medium text-slate-500">Estimated Indian NAQI</p>
                      <p className="text-5xl font-extrabold tracking-tight text-slate-900">
                        {snapshot.indian_aqi ?? "—"}
                      </p>
                    </div>
                    <StatusBadge
                      category={snapshot.category.category}
                      tone={snapshot.category.badge_tone}
                    />
                  </div>
                  <p className="text-sm text-slate-600">{snapshot.category.short_guidance}</p>
                  <div className="grid grid-cols-3 gap-2 border-t border-slate-200 pt-3 text-center">
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">PM2.5</p>
                      <p className="text-sm font-bold text-slate-900">
                        {snapshot.pollutants.pm2_5 ?? "—"} <span className="text-[10px] font-normal">µg/m³</span>
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">Temp</p>
                      <p className="text-sm font-bold text-slate-900">
                        {snapshot.weather.temperature_c ?? "—"}°C
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">Wind</p>
                      <p className="text-sm font-bold text-slate-900">
                        {snapshot.weather.wind_speed_kmh ?? "—"} <span className="text-[10px] font-normal">km/h</span>
                      </p>
                    </div>
                  </div>
                  <DataSourcePill provenance={snapshot.provenance} />
                </div>
              ) : (
                <div className="mt-4 space-y-2 text-sm text-slate-600">
                  <p>Air-quality snapshot is loading or currently offline.</p>
                  <button
                    type="button"
                    onClick={() => onNavigate("dashboard")}
                    className="text-xs font-semibold text-teal-700 underline"
                  >
                    Inspect status in Dashboard
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Complete Journey Modules */}
      <section aria-labelledby="modules-heading">
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 id="modules-heading" className="text-xl font-extrabold text-slate-900">
              End-to-End Clean Air Workflow
            </h2>
            <p className="text-sm text-slate-600">
              Explore every HawaSaathi module built for daily Indian urban conditions.
            </p>
          </div>
          <div className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500">
            <ShieldCheck className="h-4 w-4 text-teal-600" aria-hidden="true" />
            <span>Transparent model vs. official data labels</span>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <button
                key={feat.page}
                type="button"
                onClick={() => onNavigate(feat.page)}
                className="card-surface group flex flex-col justify-between p-5 text-left transition hover:border-teal-300 hover:shadow-card"
              >
                <div>
                  <div className="inline-flex rounded-xl bg-teal-50 p-2.5 text-teal-700 transition group-hover:bg-teal-600 group-hover:text-white">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-slate-900">{feat.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{feat.desc}</p>
                </div>
                <span className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-teal-700">
                  Open module <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
}

