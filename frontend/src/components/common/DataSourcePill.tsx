import type { ReactElement } from "react";
import { CheckCircle2, Cpu, FlaskConical, TriangleAlert } from "lucide-react";
import type { DataProvenance } from "../../types";

/**
 * Props accepted by the `DataSourcePill` component.
 */
export interface DataSourcePillProps {
  provenance: DataProvenance;
}

/**
 * Renders a transparent provenance badge distinguishing official CPCB observations,
 * Open-Meteo model estimates, demo snapshots, and unavailable feeds.
 *
 * @param props - Provenance metadata from an air-quality snapshot.
 * @returns A styled pill badge describing the active data source.
 */
export function DataSourcePill({ provenance }: DataSourcePillProps): ReactElement {
  if (provenance.is_demo_data) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-900">
        <FlaskConical className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span className="sr-only">Data source: </span>
        <span>Sample Winter Smog Data (Demo Mode — Not Live)</span>
      </span>
    );
  }

  if (provenance.source_type === "unavailable") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-300 bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-900">
        <TriangleAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span className="sr-only">Data source: </span>
        <span>Live Feed Unavailable</span>
      </span>
    );
  }

  if (provenance.is_official_observation) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-900">
        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span className="sr-only">Data source: </span>
        <span>Official CPCB + Open-Meteo Hybrid</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-300 bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-900">
      <Cpu className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span className="sr-only">Data source: </span>
      <span>Model Estimate (Open-Meteo CAMS)</span>
    </span>
  );
}
