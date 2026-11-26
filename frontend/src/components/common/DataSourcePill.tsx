import { CheckCircle2, Cpu, FlaskConical, TriangleAlert } from "lucide-react";
import type { DataProvenance } from "../../types";

export function DataSourcePill({ provenance }: { provenance: DataProvenance }) {
  if (provenance.is_demo_data) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-900">
        <FlaskConical className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Sample Winter Smog Data (Demo Mode — Not Live)</span>
      </span>
    );
  }

  if (provenance.source_type === "unavailable") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-200 bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-800">
        <TriangleAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Live Feed Unavailable</span>
      </span>
    );
  }

  if (provenance.is_official_observation) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Official CPCB + Open-Meteo Hybrid</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-900">
      <Cpu className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>Model Estimate (Open-Meteo CAMS)</span>
    </span>
  );
}

