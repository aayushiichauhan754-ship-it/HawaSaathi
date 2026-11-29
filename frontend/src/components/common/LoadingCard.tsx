import type { ReactElement } from "react";

/** Default number of skeleton lines rendered in the loading placeholder. */
const DEFAULT_LOADING_LINES = 3;

/**
 * Props accepted by the `LoadingCard` component.
 */
export interface LoadingCardProps {
  lines?: number;
}

/**
 * Accessible animated skeleton card announcing loading progress to assistive technologies.
 *
 * @param props - Configuration specifying how many placeholder lines to render.
 * @returns The rendered loading skeleton card.
 */
export function LoadingCard({ lines = DEFAULT_LOADING_LINES }: LoadingCardProps): ReactElement {
  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      aria-label="Loading content"
      className="card-surface animate-pulse p-6"
    >
      <span className="sr-only">Loading content, please wait...</span>
      <div className="h-4 w-1/3 rounded bg-slate-200" aria-hidden="true" />
      <div className="mt-4 space-y-2.5" aria-hidden="true">
        {Array.from({ length: lines }).map((_, idx) => (
          <div
            key={idx}
            className={`h-3 rounded bg-slate-100 ${idx === lines - 1 ? "w-2/3" : "w-full"}`}
          />
        ))}
      </div>
    </div>
  );
}
