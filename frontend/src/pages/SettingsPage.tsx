import { useEffect, useState } from "react";
import { CheckCircle2, MapPin, Server, Sliders, XCircle } from "lucide-react";
import { api } from "../services/api";
import type { HealthStatus, LocationResult, RoutinePreferences } from "../types";

interface SettingsPageProps {
  location: LocationResult;
  onOpenLocationModal: () => void;
  preferences: RoutinePreferences;
  onUpdatePreferences: (prefs: RoutinePreferences) => void;
  useDemoIfUnavailable: boolean;
  onToggleDemoFallback: (val: boolean) => void;
}

export function SettingsPage({
  location,
  onOpenLocationModal,
  preferences,
  onUpdatePreferences,
  useDemoIfUnavailable,
  onToggleDemoFallback,
}: SettingsPageProps) {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getHealth()
      .then(setHealth)
      .catch((err) => setHealthError(err instanceof Error ? err.message : "Backend unreachable"));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Preferences &amp; System Status</h1>
        <p className="text-sm text-slate-600">
          Manage your default Indian city, household preferences, and view active backend
          integrations.
        </p>
      </div>

      {/* Location & Fallback Controls */}
      <section className="card-surface p-6">
        <div className="flex items-center gap-2">
          <Sliders className="h-5 w-5 text-teal-600" aria-hidden="true" />
          <h2 className="text-base font-bold text-slate-900">Location &amp; Data Preferences</h2>
        </div>

        <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              Active City: {location.name}
              {location.state ? `, ${location.state}` : ""}
            </p>
            <p className="text-xs text-slate-500">
              Coordinates: {location.latitude.toFixed(4)}, {location.longitude.toFixed(4)} (saved in
              local browser storage)
            </p>
          </div>
          <button type="button" onClick={onOpenLocationModal} className="btn-secondary">
            <MapPin className="h-4 w-4 text-teal-600" aria-hidden="true" />
            <span>Change City</span>
          </button>
        </div>

        <div className="mt-5 border-t border-slate-100 pt-4">
          <label className="flex cursor-pointer items-start gap-3">
            <input
              type="checkbox"
              checked={useDemoIfUnavailable}
              onChange={(e) => onToggleDemoFallback(e.target.checked)}
              className="mt-1 h-4 w-4 rounded border-slate-300 text-teal-600"
            />
            <div>
              <span className="block text-sm font-semibold text-slate-900">
                Allow Sample Winter Smog Preview when live providers are offline
              </span>
              <span className="block text-xs text-slate-500">
                When disabled (default), HawaSaathi shows an honest Unavailable state if Open-Meteo
                cannot be reached. When enabled, a clearly labeled Demo banner is displayed.
              </span>
            </div>
          </label>
        </div>
      </section>

      {/* Saved Lifestyle Defaults */}
      <section className="card-surface p-6">
        <h2 className="text-base font-bold text-slate-900">Default Lifestyle Profile</h2>
        <p className="text-xs text-slate-500">
          Used automatically by the AI Routine Planner and HawaSaathi Assistant.
        </p>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="set-role" className="block text-xs font-semibold text-slate-700">
              Role
            </label>
            <select
              id="set-role"
              value={preferences.role}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  role: e.target.value as RoutinePreferences["role"],
                })
              }
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
            >
              <option value="working_professional">Working Professional</option>
              <option value="student">Student</option>
              <option value="homemaker">Homemaker</option>
              <option value="outdoor_worker">Outdoor Worker</option>
            </select>
          </div>
          <div>
            <label htmlFor="set-commute" className="block text-xs font-semibold text-slate-700">
              Primary Commute Mode
            </label>
            <select
              id="set-commute"
              value={preferences.commute_mode}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  commute_mode: e.target.value as RoutinePreferences["commute_mode"],
                })
              }
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm"
            >
              <option value="metro_rail">Metro Rail</option>
              <option value="public_bus">City Bus</option>
              <option value="carpool">Carpool</option>
              <option value="two_wheeler">Two-Wheeler</option>
              <option value="private_car">Private Car</option>
              <option value="walk_or_cycle">Walk or Cycle</option>
              <option value="work_from_home">Work From Home</option>
            </select>
          </div>
        </div>
      </section>

      {/* Backend Integration Readiness */}
      <section className="card-surface p-6">
        <div className="flex items-center gap-2">
          <Server className="h-5 w-5 text-teal-600" aria-hidden="true" />
          <h2 className="text-base font-bold text-slate-900">Backend &amp; AI Service Status</h2>
        </div>

        {healthError && (
          <p className="mt-3 text-sm text-rose-700">Backend check failed: {healthError}</p>
        )}

        {health && (
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-xs font-semibold text-slate-500">FastAPI Backend</p>
              <p className="mt-1 flex items-center gap-1.5 text-sm font-bold text-emerald-700">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                <span>Online (v{health.version})</span>
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-xs font-semibold text-slate-500">Gemini AI Key</p>
              <p
                className={`mt-1 flex items-center gap-1.5 text-sm font-bold ${
                  health.gemini_configured ? "text-emerald-700" : "text-amber-700"
                }`}
              >
                {health.gemini_configured ? (
                  <>
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    <span>Configured (Server-side)</span>
                  </>
                ) : (
                  <>
                    <XCircle className="h-4 w-4" aria-hidden="true" />
                    <span>Not set — Fallback active</span>
                  </>
                )}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-xs font-semibold text-slate-500">Official CPCB Feed</p>
              <p
                className={`mt-1 flex items-center gap-1.5 text-sm font-bold ${
                  health.cpcb_configured ? "text-emerald-700" : "text-slate-600"
                }`}
              >
                {health.cpcb_configured ? (
                  <>
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    <span>Configured (data.gov.in)</span>
                  </>
                ) : (
                  <span>Optional key not set (Open-Meteo active)</span>
                )}
              </p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

