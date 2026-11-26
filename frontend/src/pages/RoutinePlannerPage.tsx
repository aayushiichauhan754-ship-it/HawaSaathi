import { useState } from "react";
import {
  Bot,
  CalendarClock,
  Clock,
  Cpu,
  Info,
  Sparkles,
  Sunrise,
  Sun,
  Moon,
} from "lucide-react";
import { api } from "../services/api";
import type {
  AirQualitySnapshot,
  LocationResult,
  RoutinePlanResponse,
  RoutinePreferences,
} from "../types";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";
import { StatusBadge } from "../components/common/StatusBadge";

interface RoutinePlannerPageProps {
  location: LocationResult;
  snapshot: AirQualitySnapshot | null;
  preferences: RoutinePreferences;
  onUpdatePreferences: (prefs: RoutinePreferences) => void;
  useDemoIfUnavailable: boolean;
}

function getBlockIcon(block: "Morning" | "Afternoon" | "Evening") {
  if (block === "Morning") return Sunrise;
  if (block === "Afternoon") return Sun;
  return Moon;
}

export function RoutinePlannerPage({
  location,
  snapshot,
  preferences,
  onUpdatePreferences,
  useDemoIfUnavailable,
}: RoutinePlannerPageProps) {
  const [plan, setPlan] = useState<RoutinePlanResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.planRoutine({
        latitude: location.latitude,
        longitude: location.longitude,
        city_name: location.name,
        preferences,
        use_demo_if_unavailable: useDemoIfUnavailable,
      });
      setPlan(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to generate routine plan.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            AI Personalized Daily Routine Planner
          </h1>
          <p className="text-sm text-slate-600">
            Adapts your Morning, Afternoon, and Evening schedule to {location.name}&apos;s live
            air-quality forecast and your commuting habits.
          </p>
        </div>
        {snapshot && snapshot.indian_aqi !== null && (
          <StatusBadge
            category={`${location.name}: AQI ${snapshot.indian_aqi} (${snapshot.category.category})`}
            tone={snapshot.category.badge_tone}
          />
        )}
      </div>

      {/* Preferences Form */}
      <form onSubmit={handleGenerate} className="card-surface p-6">
        <h2 className="text-base font-bold text-slate-900">Your Daily Lifestyle Profile</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label htmlFor="pref-role" className="block text-xs font-semibold text-slate-700">
              Primary Daily Role
            </label>
            <select
              id="pref-role"
              value={preferences.role}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  role: e.target.value as RoutinePreferences["role"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            >
              <option value="working_professional">Working Professional</option>
              <option value="student">Student</option>
              <option value="homemaker">Homemaker</option>
              <option value="outdoor_worker">Outdoor Worker</option>
            </select>
          </div>

          <div>
            <label htmlFor="pref-commute" className="block text-xs font-semibold text-slate-700">
              Preferred Commuting Method
            </label>
            <select
              id="pref-commute"
              value={preferences.commute_mode}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  commute_mode: e.target.value as RoutinePreferences["commute_mode"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            >
              <option value="metro_rail">Metro Rail</option>
              <option value="public_bus">City Bus</option>
              <option value="carpool">Carpool</option>
              <option value="two_wheeler">Two-Wheeler</option>
              <option value="private_car">Private Car</option>
              <option value="walk_or_cycle">Walk or Cycle</option>
              <option value="work_from_home">Work / Study From Home</option>
            </select>
          </div>

          <div>
            <label htmlFor="pref-duration" className="block text-xs font-semibold text-slate-700">
              Daily Commute Duration (minutes)
            </label>
            <input
              id="pref-duration"
              type="number"
              min={0}
              max={360}
              value={preferences.commute_duration_minutes}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  commute_duration_minutes: Math.max(0, Math.min(360, Number(e.target.value) || 0)),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            />
          </div>

          <div>
            <label htmlFor="pref-activity" className="block text-xs font-semibold text-slate-700">
              Activity Preference
            </label>
            <select
              id="pref-activity"
              value={preferences.activity_preference}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  activity_preference: e.target.value as RoutinePreferences["activity_preference"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            >
              <option value="outdoor_focused">Prefer Outdoor Exercise / Errands</option>
              <option value="balanced">Balanced Indoor & Outdoor</option>
              <option value="mostly_indoor">Mostly Indoor</option>
            </select>
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="pref-household" className="block text-xs font-semibold text-slate-700">
              General Household Routine
            </label>
            <input
              id="pref-household"
              type="text"
              maxLength={300}
              value={preferences.household_routine}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  household_routine: e.target.value,
                })
              }
              placeholder="e.g., Morning breakfast cooking, school drop-off, evening park walk"
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-col gap-4 border-t border-slate-100 pt-4 sm:flex-row sm:items-center sm:justify-between">
          <label className="inline-flex cursor-pointer items-center gap-2.5 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={preferences.sensitive_household_members}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  sensitive_household_members: e.target.checked,
                })
              }
              className="h-4 w-4 rounded border-slate-300 text-teal-600"
            />
            <span>Household includes children, elders, or pollution-sensitive members</span>
          </label>

          <button type="submit" disabled={loading} className="btn-primary">
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            <span>{loading ? "Generating Adaptive Plan..." : "Generate Personalized Plan"}</span>
          </button>
        </div>
      </form>

      {loading && <LoadingCard lines={5} />}
      {error && <ErrorState message={error} />}

      {plan && !loading && (
        <div className="space-y-4">
          {/* Plan Summary */}
          <div className="card-surface border-teal-200 bg-teal-50/40 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <CalendarClock className="h-5 w-5 text-teal-700" aria-hidden="true" />
                <h2 className="text-lg font-bold text-slate-900">
                  Your Adaptive Plan for {plan.city_name}
                </h2>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-700 ring-1 ring-slate-200">
                {plan.generation_mode === "gemini_ai" ? (
                  <>
                    <Bot className="h-3.5 w-3.5 text-teal-600" aria-hidden="true" />
                    <span>Gemini AI ({plan.model_name})</span>
                  </>
                ) : (
                  <>
                    <Cpu className="h-3.5 w-3.5 text-amber-600" aria-hidden="true" />
                    <span>Rule-Based Adaptive Engine (Gemini key not active)</span>
                  </>
                )}
              </span>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-slate-800">{plan.summary}</p>
            <p className="mt-2 text-xs text-slate-600">{plan.aqi_context_note}</p>
          </div>

          {/* Time Blocks */}
          <div className="grid gap-4 lg:grid-cols-3">
            {plan.recommendations.map((rec, idx) => {
              const BlockIcon = getBlockIcon(rec.time_block);
              return (
                <article key={`${rec.time_block}-${idx}`} className="card-surface flex flex-col p-5">
                  <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div className="flex items-center gap-2">
                      <div className="rounded-lg bg-teal-50 p-2 text-teal-700">
                        <BlockIcon className="h-4 w-4" aria-hidden="true" />
                      </div>
                      <h3 className="text-base font-bold text-slate-900">{rec.time_block}</h3>
                    </div>
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600">
                      <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                      {rec.recommended_window}
                    </span>
                  </div>

                  <div className="mt-4 space-y-3 text-sm">
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-teal-800">
                        What To Do
                      </p>
                      <p className="mt-1 text-slate-800">{rec.what_to_do}</p>
                    </div>
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Why It Matters
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-600">
                        {rec.why_it_matters}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Expected Benefit
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-600">
                        {rec.expected_benefit}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                        Estimated Environmental Impact
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-600">
                        {rec.estimated_environmental_impact}
                      </p>
                    </div>
                  </div>

                  <div className="mt-auto border-t border-slate-100 pt-3 text-[11px] text-slate-500">
                    <strong>Confidence &amp; Limitations:</strong> {rec.confidence_and_limitations}
                  </div>
                </article>
              );
            })}
          </div>

          <div className="flex items-start gap-2 rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
            <span>{plan.disclaimer}</span>
          </div>
        </div>
      )}
    </div>
  );
}

