import { useEffect, useState } from "react";
import { CheckSquare, Home, Info, ShieldAlert, Square } from "lucide-react";
import { api } from "../services/api";
import type {
  AirQualitySnapshot,
  IndoorAssessmentRequest,
  IndoorAssessmentResponse,
} from "../types";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";
import { useLocalStorage } from "../hooks/useLocalStorage";

interface IndoorAssistantPageProps {
  snapshot: AirQualitySnapshot | null;
}

export function IndoorAssistantPage({ snapshot }: IndoorAssistantPageProps) {
  const [form, setForm] = useState<IndoorAssessmentRequest>({
    room_type: "living_room",
    cooking_practice: "lpg_with_exhaust",
    ventilation: "cross_ventilation_windows",
    indoor_smoke_source: "none",
    filtration: "none",
    room_size_sqft: 180,
    outdoor_indian_aqi: snapshot?.indian_aqi ?? null,
  });

  const [assessment, setAssessment] = useState<IndoorAssessmentResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [completedIds, setCompletedIds] = useLocalStorage<string[]>(
    "hawasaathi_indoor_checklist",
    []
  );

  useEffect(() => {
    setForm((prev) => ({
      ...prev,
      outdoor_indian_aqi: snapshot?.indian_aqi ?? null,
    }));
  }, [snapshot?.indian_aqi]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .assessIndoor(form)
      .then(setAssessment)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to assess indoor profile"))
      .finally(() => setLoading(false));
  }, [form]);

  const toggleChecklist = (id: string) => {
    setCompletedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">
          Indoor Air Quality Intelligence
        </h1>
        <p className="text-sm text-slate-600">
          Identify likely household pollution drivers and build a practical room-by-room action
          checklist calibrated to outdoor air quality.
        </p>
      </div>

      {/* Room Profile Selector */}
      <section className="card-surface p-6">
        <h2 className="text-base font-bold text-slate-900">Configure Your Room &amp; Habits</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label htmlFor="indoor-room" className="block text-xs font-semibold text-slate-700">
              Room Type
            </label>
            <select
              id="indoor-room"
              value={form.room_type}
              onChange={(e) =>
                setForm({ ...form, room_type: e.target.value as IndoorAssessmentRequest["room_type"] })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              <option value="living_room">Living Room</option>
              <option value="bedroom">Bedroom</option>
              <option value="kitchen">Kitchen</option>
              <option value="home_office">Home Office / Study</option>
              <option value="kids_room">Kids&apos; Room</option>
            </select>
          </div>

          <div>
            <label htmlFor="indoor-cooking" className="block text-xs font-semibold text-slate-700">
              Cooking Practice
            </label>
            <select
              id="indoor-cooking"
              value={form.cooking_practice}
              onChange={(e) =>
                setForm({
                  ...form,
                  cooking_practice: e.target.value as IndoorAssessmentRequest["cooking_practice"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              <option value="lpg_with_exhaust">LPG Stove with Chimney / Exhaust</option>
              <option value="lpg_without_exhaust">LPG Stove without Exhaust</option>
              <option value="induction_electric">Induction / Electric Cooking</option>
              <option value="solid_fuel_or_biomass">Solid Fuel / Biomass</option>
              <option value="minimal_cooking">Minimal Cooking</option>
            </select>
          </div>

          <div>
            <label htmlFor="indoor-vent" className="block text-xs font-semibold text-slate-700">
              Ventilation Availability
            </label>
            <select
              id="indoor-vent"
              value={form.ventilation}
              onChange={(e) =>
                setForm({
                  ...form,
                  ventilation: e.target.value as IndoorAssessmentRequest["ventilation"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              <option value="cross_ventilation_windows">Cross-Ventilation Windows</option>
              <option value="single_window_only">Single Window Only</option>
              <option value="exhaust_fan_available">Exhaust Fan Available</option>
              <option value="sealed_ac_only">Sealed AC Room</option>
              <option value="poor_or_blocked">Poor / Blocked Airflow</option>
            </select>
          </div>

          <div>
            <label htmlFor="indoor-smoke" className="block text-xs font-semibold text-slate-700">
              Indoor Smoke Sources
            </label>
            <select
              id="indoor-smoke"
              value={form.indoor_smoke_source}
              onChange={(e) =>
                setForm({
                  ...form,
                  indoor_smoke_source: e.target.value as IndoorAssessmentRequest["indoor_smoke_source"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              <option value="none">None</option>
              <option value="incense_dhoop_diya">Agarbatti / Dhoop / Diya</option>
              <option value="mosquito_coils">Mosquito Coils</option>
              <option value="tobacco_smoke">Tobacco Smoke</option>
              <option value="multiple_sources">Multiple Smoke Sources</option>
            </select>
          </div>

          <div>
            <label htmlFor="indoor-filter" className="block text-xs font-semibold text-slate-700">
              Air Filtration
            </label>
            <select
              id="indoor-filter"
              value={form.filtration}
              onChange={(e) =>
                setForm({
                  ...form,
                  filtration: e.target.value as IndoorAssessmentRequest["filtration"],
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              <option value="none">No Purifier</option>
              <option value="hepa_air_purifier">True-HEPA Air Purifier</option>
              <option value="ac_basic_filter">AC Standard Dust Mesh</option>
              <option value="diy_box_fan_filter">DIY Box-Fan HEPA Filter</option>
            </select>
          </div>

          <div>
            <label htmlFor="indoor-size" className="block text-xs font-semibold text-slate-700">
              Approx. Room Size (sq ft, optional)
            </label>
            <input
              id="indoor-size"
              type="number"
              min={40}
              max={3000}
              value={form.room_size_sqft ?? 180}
              onChange={(e) =>
                setForm({
                  ...form,
                  room_size_sqft: Math.max(40, Math.min(3000, Number(e.target.value) || 180)),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            />
          </div>
        </div>
      </section>

      {loading && <LoadingCard lines={4} />}
      {error && <ErrorState message={error} />}

      {assessment && !loading && (
        <div className="space-y-6">
          {/* Risk Tier & Ventilation Timing */}
          <div className="grid gap-4 lg:grid-cols-12">
            <div className="card-surface p-5 lg:col-span-5">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                <Home className="h-4 w-4 text-teal-600" aria-hidden="true" />
                <span>Qualitative Assessment</span>
              </div>
              <p className="mt-2 text-xl font-extrabold text-slate-900">{assessment.risk_tier}</p>
              <p className="mt-2 text-sm text-slate-600">{assessment.summary}</p>
              <div className="mt-4">
                <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Identified Indoor Drivers
                </p>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-700">
                  {assessment.identified_sources.map((src, i) => (
                    <li key={i}>{src}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="card-surface border-teal-200 bg-teal-50/50 p-5 lg:col-span-7">
              <h3 className="text-base font-bold text-slate-900">
                Outdoor-Aware Ventilation Guidance
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-700">
                {assessment.ventilation_timing_advice}
              </p>
              <div className="mt-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{assessment.measurement_disclaimer}</span>
              </div>
            </div>
          </div>

          {/* Interactive Checklist */}
          <section className="card-surface p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Interactive Room Improvement Checklist
                </h3>
                <p className="text-xs text-slate-500">
                  Tick completed improvements—your progress is saved locally in your browser.
                </p>
              </div>
              <span className="rounded-full bg-teal-50 px-3 py-1 text-xs font-bold text-teal-800">
                {assessment.checklist.filter((item) => completedIds.includes(item.id)).length} /{" "}
                {assessment.checklist.length} Completed
              </span>
            </div>

            <div className="mt-4 space-y-3">
              {assessment.checklist.map((item) => {
                const done = completedIds.includes(item.id);
                return (
                  <div
                    key={item.id}
                    className={`rounded-xl border p-4 transition ${
                      done ? "border-teal-200 bg-teal-50/40" : "border-slate-200 bg-white"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => toggleChecklist(item.id)}
                      className="flex w-full items-start gap-3 text-left"
                      aria-pressed={done}
                    >
                      {done ? (
                        <CheckSquare className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" aria-hidden="true" />
                      ) : (
                        <Square className="mt-0.5 h-5 w-5 shrink-0 text-slate-400" aria-hidden="true" />
                      )}
                      <div className="flex-1">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span
                            className={`text-sm font-bold ${
                              done ? "text-teal-900 line-through" : "text-slate-900"
                            }`}
                          >
                            {item.title}
                          </span>
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-slate-600">
                            {item.priority.replace("_", " ")}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-slate-700">{item.action_step}</p>
                        <p className="mt-1.5 flex items-start gap-1.5 text-[11px] text-slate-500">
                          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                          <span>
                            <strong>Why it matters:</strong> {item.why_it_matters}
                          </span>
                        </p>
                      </div>
                    </button>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

