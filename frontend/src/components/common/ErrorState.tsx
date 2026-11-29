import type { ReactElement } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

/**
 * Props accepted by the `ErrorState` component.
 */
export interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  actionLabel?: string;
}

/**
 * Accessible alert banner displayed when an API request or view fails to load.
 *
 * @param props - Error title, descriptive message, and optional retry callback.
 * @returns The rendered error alert element.
 */
export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
  actionLabel = "Retry",
}: ErrorStateProps): ReactElement {
  return (
    <div
      role="alert"
      aria-live="assertive"
      className="card-surface border-rose-300 bg-rose-50/70 p-6 text-slate-900"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-rose-100 p-2.5 text-rose-800">
            <AlertTriangle className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-base font-bold text-slate-900">{title}</h2>
            <p className="mt-1 text-sm text-slate-700">{message}</p>
          </div>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="btn-secondary shrink-0"
            aria-label={actionLabel}
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            <span>{actionLabel}</span>
          </button>
        )}
      </div>
    </div>
  );
}
