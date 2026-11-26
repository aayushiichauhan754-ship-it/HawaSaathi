interface PollutantCardProps {
  name: string;
  formula: string;
  value: number | null;
  unit: string;
  referenceNote: string;
  isDominant?: boolean;
}

export function PollutantCard({
  name,
  formula,
  value,
  unit,
  referenceNote,
  isDominant = false,
}: PollutantCardProps) {
  return (
    <div
      className={`card-surface p-4 transition ${
        isDominant ? "border-teal-300 ring-1 ring-teal-200" : ""
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {name}
          </p>
          <p className="text-xs font-medium text-slate-400">{formula}</p>
        </div>
        {isDominant && (
          <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-800">
            Primary Driver
          </span>
        )}
      </div>
      <div className="mt-3 flex items-baseline gap-1.5">
        <span className="text-2xl font-extrabold text-slate-900">
          {value !== null ? value.toFixed(value < 10 ? 2 : 1) : "—"}
        </span>
        <span className="text-xs font-medium text-slate-500">{unit}</span>
      </div>
      <p className="mt-2 text-xs text-slate-500">{referenceNote}</p>
    </div>
  );
}

