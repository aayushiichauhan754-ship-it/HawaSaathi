import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Calculator, Info, Leaf } from "lucide-react";
import { api } from "../services/api";
import type {
  CommuteChoice,
  ImpactCalculatorRequest,
  ImpactCalculatorResponse,
} from "../types";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";

const COMMUTE_OPTIONS: Array<{ value: CommuteChoice; label: string }> = [
  { value: "petrol_car_solo", label: "Private Petrol Car (Solo)" },
  { value: "diesel_car_solo", label: "Private Diesel Car (Solo)" },
  { value: "two_wheeler_petrol", label: "Petrol Two-Wheeler" },
  { value: "auto_rickshaw_cng", label: "CNG Auto-Rickshaw" },
  { value: "carpool_2_person", label: "Carpool (2 Persons)" },
  { value: "carpool_3_person", label: "Carpool (3 Persons)" },
  { value: "city_bus", label: "City Bus" },
  { value: "metro_rail", label: "Urban Metro Rail" },
  { value: "ev_two_wheeler", label: "Electric Two-Wheeler" },
  { value: "bicycle_or_walk", label: "Bicycle or Walk" },
];

export function ImpactCalculatorPage() {
  const [form, setForm] = useState<ImpactCalculatorRequest>({
    round_trip_commute_km: 20,
    current_commute: "petrol_car_solo",
    alternative_commute: "metro_rail",
    daily_electricity_kwh_saved: 2.0,
    weekly_organic_waste_kg_diverted_from_burning: 4.0,
    active_days_per_week: 5,
  });

  const [result, setResult] = useState<ImpactCalculatorResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .calculateImpact(form)
      .then(setResult)
      .catch((err) => setError(err instanceof Error ? err.message : "Calculation failed"))
      .finally(() => setLoading(false));
  }, [form]);

  const chartData = result
    ? [
        {
          period: "Daily",
          Baseline: result.daily.baseline_kg_co2e,
          Sustainable: result.daily.alternative_kg_co2e,
        },
        {
          period: "Weekly",
          Baseline: result.weekly.baseline_kg_co2e,
          Sustainable: result.weekly.alternative_kg_co2e,
        },
        {
          period: "Monthly",
          Baseline: result.monthly.baseline_kg_co2e,
          Sustainable: result.monthly.alternative_kg_co2e,
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">
          Sustainable Lifestyle &amp; Emission Impact Calculator
        </h1>
        <p className="text-sm text-slate-600">
          Compare everyday Indian household choices using transparent, configurable CO2-equivalent
          emission factors.
        </p>
      </div>

      {/* Inputs */}
      <section className="card-surface p-6">
        <h2 className="text-base font-bold text-slate-900">Compare Everyday Choices</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label htmlFor="calc-current" className="block text-xs font-semibold text-slate-700">
              Current / Higher-Emission Commute
            </label>
            <select
              id="calc-current"
              value={form.current_commute}
              onChange={(e) =>
                setForm({ ...form, current_commute: e.target.value as CommuteChoice })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              {COMMUTE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="calc-alt" className="block text-xs font-semibold text-slate-700">
              Sustainable Alternative Commute
            </label>
            <select
              id="calc-alt"
              value={form.alternative_commute}
              onChange={(e) =>
                setForm({ ...form, alternative_commute: e.target.value as CommuteChoice })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            >
              {COMMUTE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="calc-km" className="block text-xs font-semibold text-slate-700">
              Round-Trip Commute Distance (km/day)
            </label>
            <input
              id="calc-km"
              type="number"
              min={0}
              max={200}
              value={form.round_trip_commute_km}
              onChange={(e) =>
                setForm({
                  ...form,
                  round_trip_commute_km: Math.max(0, Math.min(200, Number(e.target.value) || 0)),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="calc-days" className="block text-xs font-semibold text-slate-700">
              Commute Days per Week
            </label>
            <input
              id="calc-days"
              type="number"
              min={1}
              max={7}
              value={form.active_days_per_week}
              onChange={(e) =>
                setForm({
                  ...form,
                  active_days_per_week: Math.max(1, Math.min(7, Number(e.target.value) || 5)),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="calc-elec" className="block text-xs font-semibold text-slate-700">
              Electricity Saved (kWh/day — e.g. AC/geyser habits)
            </label>
            <input
              id="calc-elec"
              type="number"
              step="0.5"
              min={0}
              max={50}
              value={form.daily_electricity_kwh_saved}
              onChange={(e) =>
                setForm({
                  ...form,
                  daily_electricity_kwh_saved: Math.max(0, Math.min(50, Number(e.target.value) || 0)),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="calc-waste" className="block text-xs font-semibold text-slate-700">
              Waste Diverted from Open Burning (kg/week)
            </label>
            <input
              id="calc-waste"
              type="number"
              step="0.5"
              min={0}
              max={100}
              value={form.weekly_organic_waste_kg_diverted_from_burning}
              onChange={(e) =>
                setForm({
                  ...form,
                  weekly_organic_waste_kg_diverted_from_burning: Math.max(
                    0,
                    Math.min(100, Number(e.target.value) || 0)
                  ),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm"
            />
          </div>
        </div>
      </section>

      {loading && !result && <LoadingCard lines={4} />}
      {error && <ErrorState message={error} />}

      {result && (
        <div className="space-y-6">
          {/* Summary Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="card-surface p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Daily CO2e Saved
              </p>
              <p className="mt-2 text-3xl font-extrabold text-teal-700">
                {result.daily.saved_kg_co2e.toFixed(2)}{" "}
                <span className="text-sm font-semibold text-slate-500">kg</span>
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {result.daily.baseline_kg_co2e} → {result.daily.alternative_kg_co2e} kg CO2e
              </p>
            </div>

            <div className="card-surface p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Weekly CO2e Saved
              </p>
              <p className="mt-2 text-3xl font-extrabold text-teal-700">
                {result.weekly.saved_kg_co2e.toFixed(1)}{" "}
                <span className="text-sm font-semibold text-slate-500">kg</span>
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {result.weekly.baseline_kg_co2e} → {result.weekly.alternative_kg_co2e} kg CO2e
              </p>
            </div>

            <div className="card-surface p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Monthly CO2e Saved
              </p>
              <p className="mt-2 text-3xl font-extrabold text-teal-700">
                {result.monthly.saved_kg_co2e.toFixed(1)}{" "}
                <span className="text-sm font-semibold text-slate-500">kg</span>
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {result.monthly.baseline_kg_co2e} → {result.monthly.alternative_kg_co2e} kg CO2e
              </p>
            </div>

            <div className="card-surface border-teal-200 bg-teal-50/50 p-5">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-teal-800">
                <Leaf className="h-4 w-4" aria-hidden="true" />
                <span>Footprint Reduction</span>
              </div>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">
                {result.percent_reduction}%
              </p>
              <p className="mt-1 text-xs text-slate-600">
                ~{result.annual_projected_saved_kg_co2e} kg CO2e/year projected
              </p>
            </div>
          </div>

          {/* Chart & Breakdown */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="card-surface p-5 lg:col-span-6">
              <h3 className="text-base font-bold text-slate-900">
                Baseline vs. Sustainable Alternative (kg CO2e)
              </h3>
              <div className="mt-4 h-64 w-full" aria-label="Emission comparison bar chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#475569" }} />
                    <YAxis tick={{ fontSize: 12, fill: "#475569" }} />
                    <Tooltip />
                    <Bar dataKey="Baseline" fill="#94a3b8" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Sustainable" fill="#0d9488" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="card-surface p-5 lg:col-span-6">
              <div className="flex items-center gap-2">
                <Calculator className="h-4 w-4 text-teal-600" aria-hidden="true" />
                <h3 className="text-base font-bold text-slate-900">Activity Breakdown</h3>
              </div>
              <div className="mt-4 space-y-3">
                {result.breakdown.map((row) => (
                  <div
                    key={row.category}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-bold text-slate-900">{row.category}</p>
                      <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-xs font-bold text-teal-900">
                        Saves {row.daily_saved_kg.toFixed(2)} kg/day
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{row.notes}</p>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {/* Transparency & Assumptions */}
          <section className="card-surface p-6">
            <h3 className="text-base font-bold text-slate-900">
              How This Helps &amp; Calculation Assumptions
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-700">
              {result.environmental_explanation}
            </p>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-slate-600">
              {result.assumptions.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              <span>{result.city_aqi_disclaimer}</span>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

