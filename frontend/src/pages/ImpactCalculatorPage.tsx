import { useEffect, useState, type ReactElement } from "react";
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

/** Default round-trip daily commute distance in kilometers. */
const DEFAULT_ROUND_TRIP_KM = 20;

/** Minimum round-trip commute distance input in kilometers. */
const MIN_COMMUTE_KM = 0;

/** Maximum round-trip commute distance input in kilometers. */
const MAX_COMMUTE_KM = 200;

/** Default daily household electricity savings in kWh. */
const DEFAULT_ELECTRICITY_SAVED_KWH = 2.0;

/** Minimum daily household electricity savings in kWh. */
const MIN_ELECTRICITY_SAVED_KWH = 0;

/** Maximum daily household electricity savings in kWh. */
const MAX_ELECTRICITY_SAVED_KWH = 50;

/** Default weekly organic waste diverted from open burning in kilograms. */
const DEFAULT_WASTE_DIVERTED_KG = 4.0;

/** Minimum weekly organic waste diverted in kilograms. */
const MIN_WASTE_DIVERTED_KG = 0;

/** Maximum weekly organic waste diverted in kilograms. */
const MAX_WASTE_DIVERTED_KG = 100;

/** Default active commute days per week. */
const DEFAULT_ACTIVE_DAYS = 5;

/** Minimum active commute days per week. */
const MIN_ACTIVE_DAYS = 1;

/** Maximum active commute days per week. */
const MAX_ACTIVE_DAYS = 7;

/** Number of skeleton lines shown during initial impact calculation. */
const LOADING_SKELETON_LINES = 4;

/** Decimal precision for daily CO2e values. */
const DAILY_CO2E_DECIMALS = 2;

/** Decimal precision for weekly and monthly CO2e values. */
const PERIOD_CO2E_DECIMALS = 1;

/** Rounded corner radius in pixels for top corners of bar chart columns. */
const BAR_TOP_CORNER_RADIUS = 6;

/** Recharts bar radius tuple [topLeft, topRight, bottomRight, bottomLeft]. */
const BAR_CORNER_RADIUS: [number, number, number, number] = [
  BAR_TOP_CORNER_RADIUS,
  BAR_TOP_CORNER_RADIUS,
  0,
  0,
];

/**
 * Available transport options for emission comparison dropdowns.
 */
interface CommuteOption {
  value: CommuteChoice;
  label: string;
}

/** Ordered list of Indian urban commute choices supported by the impact calculator. */
const COMMUTE_OPTIONS: CommuteOption[] = [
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

/**
 * Renders the Sustainable Lifestyle & Emission Impact Calculator page allowing households
 * to model daily, weekly, monthly, and annual CO2-equivalent savings.
 *
 * @returns The rendered emission impact calculator page.
 */
export function ImpactCalculatorPage(): ReactElement {
  const [form, setForm] = useState<ImpactCalculatorRequest>({
    round_trip_commute_km: DEFAULT_ROUND_TRIP_KM,
    current_commute: "petrol_car_solo",
    alternative_commute: "metro_rail",
    daily_electricity_kwh_saved: DEFAULT_ELECTRICITY_SAVED_KWH,
    weekly_organic_waste_kg_diverted_from_burning: DEFAULT_WASTE_DIVERTED_KG,
    active_days_per_week: DEFAULT_ACTIVE_DAYS,
  });

  const [result, setResult] = useState<ImpactCalculatorResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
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
      <section
        role="region"
        aria-labelledby="impact-inputs-heading"
        className="card-surface p-6"
      >
        <h2 id="impact-inputs-heading" className="text-base font-bold text-slate-900">
          Compare Everyday Choices
        </h2>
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
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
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
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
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
              min={MIN_COMMUTE_KM}
              max={MAX_COMMUTE_KM}
              value={form.round_trip_commute_km}
              onChange={(e) =>
                setForm({
                  ...form,
                  round_trip_commute_km: Math.max(
                    MIN_COMMUTE_KM,
                    Math.min(MAX_COMMUTE_KM, Number(e.target.value) || MIN_COMMUTE_KM)
                  ),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            />
          </div>

          <div>
            <label htmlFor="calc-days" className="block text-xs font-semibold text-slate-700">
              Commute Days per Week
            </label>
            <input
              id="calc-days"
              type="number"
              min={MIN_ACTIVE_DAYS}
              max={MAX_ACTIVE_DAYS}
              value={form.active_days_per_week}
              onChange={(e) =>
                setForm({
                  ...form,
                  active_days_per_week: Math.max(
                    MIN_ACTIVE_DAYS,
                    Math.min(MAX_ACTIVE_DAYS, Number(e.target.value) || DEFAULT_ACTIVE_DAYS)
                  ),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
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
              min={MIN_ELECTRICITY_SAVED_KWH}
              max={MAX_ELECTRICITY_SAVED_KWH}
              value={form.daily_electricity_kwh_saved}
              onChange={(e) =>
                setForm({
                  ...form,
                  daily_electricity_kwh_saved: Math.max(
                    MIN_ELECTRICITY_SAVED_KWH,
                    Math.min(
                      MAX_ELECTRICITY_SAVED_KWH,
                      Number(e.target.value) || MIN_ELECTRICITY_SAVED_KWH
                    )
                  ),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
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
              min={MIN_WASTE_DIVERTED_KG}
              max={MAX_WASTE_DIVERTED_KG}
              value={form.weekly_organic_waste_kg_diverted_from_burning}
              onChange={(e) =>
                setForm({
                  ...form,
                  weekly_organic_waste_kg_diverted_from_burning: Math.max(
                    MIN_WASTE_DIVERTED_KG,
                    Math.min(
                      MAX_WASTE_DIVERTED_KG,
                      Number(e.target.value) || MIN_WASTE_DIVERTED_KG
                    )
                  ),
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
            />
          </div>
        </div>
      </section>

      {loading && !result && <LoadingCard lines={LOADING_SKELETON_LINES} />}
      {error && <ErrorState message={error} />}

      {result && (
        <div className="space-y-6" aria-live="polite">
          {/* Summary Cards */}
          <section
            role="region"
            aria-label="Estimated CO2e emission savings summary"
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
          >
            <div className="card-surface p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Daily CO2e Saved
              </p>
              <p className="mt-2 text-3xl font-extrabold text-teal-800">
                {result.daily.saved_kg_co2e.toFixed(DAILY_CO2E_DECIMALS)}{" "}
                <span className="text-sm font-semibold text-slate-600">kg</span>
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {result.daily.baseline_kg_co2e} <span aria-hidden="true">→</span>
                <span className="sr-only">reduced to</span> {result.daily.alternative_kg_co2e} kg
                CO2e
              </p>
            </div>

            <div className="card-surface p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Weekly CO2e Saved
              </p>
              <p className="mt-2 text-3xl font-extrabold text-teal-800">
                {result.weekly.saved_kg_co2e.toFixed(PERIOD_CO2E_DECIMALS)}{" "}
                <span className="text-sm font-semibold text-slate-600">kg</span>
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {result.weekly.baseline_kg_co2e} <span aria-hidden="true">→</span>
                <span className="sr-only">reduced to</span> {result.weekly.alternative_kg_co2e} kg
                CO2e
              </p>
            </div>

            <div className="card-surface p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Monthly CO2e Saved
              </p>
              <p className="mt-2 text-3xl font-extrabold text-teal-800">
                {result.monthly.saved_kg_co2e.toFixed(PERIOD_CO2E_DECIMALS)}{" "}
                <span className="text-sm font-semibold text-slate-600">kg</span>
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {result.monthly.baseline_kg_co2e} <span aria-hidden="true">→</span>
                <span className="sr-only">reduced to</span> {result.monthly.alternative_kg_co2e} kg
                CO2e
              </p>
            </div>

            <div className="card-surface border-teal-200 bg-teal-50/50 p-5">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-teal-900">
                <Leaf className="h-4 w-4" aria-hidden="true" />
                <span>Footprint Reduction</span>
              </div>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">
                {result.percent_reduction}%
              </p>
              <p className="mt-1 text-xs text-slate-700">
                ~{result.annual_projected_saved_kg_co2e} kg CO2e/year projected
              </p>
            </div>
          </section>

          {/* Chart & Breakdown */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section
              role="region"
              aria-labelledby="impact-chart-heading"
              className="card-surface p-5 lg:col-span-6"
            >
              <h2 id="impact-chart-heading" className="text-base font-bold text-slate-900">
                Baseline vs. Sustainable Alternative (kg CO2e)
              </h2>
              <p className="sr-only">
                Bar chart comparing baseline versus sustainable alternative emissions: Daily{" "}
                {result.daily.baseline_kg_co2e} vs {result.daily.alternative_kg_co2e} kg CO2e;
                Weekly {result.weekly.baseline_kg_co2e} vs {result.weekly.alternative_kg_co2e} kg
                CO2e; Monthly {result.monthly.baseline_kg_co2e} vs{" "}
                {result.monthly.alternative_kg_co2e} kg CO2e.
              </p>
              <div className="mt-4 h-64 w-full" aria-label="Emission comparison bar chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#475569" }} />
                    <YAxis tick={{ fontSize: 12, fill: "#475569" }} />
                    <Tooltip />
                    <Bar dataKey="Baseline" fill="#64748b" radius={BAR_CORNER_RADIUS} />
                    <Bar dataKey="Sustainable" fill="#0f766e" radius={BAR_CORNER_RADIUS} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section
              role="region"
              aria-labelledby="impact-breakdown-heading"
              className="card-surface p-5 lg:col-span-6"
            >
              <div className="flex items-center gap-2">
                <Calculator className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <h2 id="impact-breakdown-heading" className="text-base font-bold text-slate-900">
                  Activity Breakdown
                </h2>
              </div>
              <div className="mt-4 space-y-3">
                {result.breakdown.map((row) => (
                  <div
                    key={row.category}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-bold text-slate-900">{row.category}</p>
                      <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-xs font-bold text-teal-950">
                        Saves {row.daily_saved_kg.toFixed(DAILY_CO2E_DECIMALS)} kg/day
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{row.notes}</p>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {/* Transparency & Assumptions */}
          <section
            role="region"
            aria-labelledby="impact-assumptions-heading"
            className="card-surface p-6"
          >
            <h2 id="impact-assumptions-heading" className="text-base font-bold text-slate-900">
              How This Helps &amp; Calculation Assumptions
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-700">
              {result.environmental_explanation}
            </p>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-slate-600">
              {result.assumptions.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
              <span>{result.city_aqi_disclaimer}</span>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
