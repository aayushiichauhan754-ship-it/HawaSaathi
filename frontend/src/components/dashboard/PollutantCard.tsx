import type { ReactElement } from "react";

/** Threshold below which pollutant readings display two decimal places for precision. */
const LOW_VALUE_PRECISION_THRESHOLD = 10;

/** Decimal places formatted for low pollutant concentrations. */
const LOW_VALUE_DECIMALS = 2;

/** Decimal places formatted for standard pollutant concentrations. */
const STANDARD_DECIMALS = 1;

/**
 * Props accepted by the `PollutantCard` component.
 */
export interface PollutantCardProps {
  name: string;
  formula: string;
  value: number | null;
  unit: string;
  referenceNote: string;
  isDominant?: boolean;
}

/**
 * Displays an individual ambient pollutant concentration card with dominant-driver
 * highlighting and NAAQS reference context.
 *
 * @param props - Pollutant label, chemical formula, numeric value, unit, and guidance note.
 * @returns The rendered pollutant metric card.
 */
export function PollutantCard({
  name,
  formula,
  value,
  unit,
  referenceNote,
  isDominant = false,
}: PollutantCardProps): ReactElement {
  const formattedValue =
    value !== null
      ? value.toFixed(value < LOW_VALUE_PRECISION_THRESHOLD ? LOW_VALUE_DECIMALS : STANDARD_DECIMALS)
      : null;

  return (
    <div
      className={`card-surface p-4 transition ${
        isDominant ? "border-teal-400 ring-1 ring-teal-300" : ""
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-600">{name}</p>
          <p className="text-xs font-medium text-slate-600">{formula}</p>
        </div>
        {isDominant && (
          <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-900">
            Primary Driver
          </span>
        )}
      </div>
      <div className="mt-3 flex items-baseline gap-1.5">
        {formattedValue !== null ? (
          <span className="text-2xl font-extrabold text-slate-900">{formattedValue}</span>
        ) : (
          <span className="text-2xl font-extrabold text-slate-900">
            <span aria-hidden="true">—</span>
            <span className="sr-only">Not available</span>
          </span>
        )}
        <span className="text-xs font-medium text-slate-600">{unit}</span>
      </div>
      <p className="mt-2 text-xs text-slate-600">{referenceNote}</p>
    </div>
  );
}
