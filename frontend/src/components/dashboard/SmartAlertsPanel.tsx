import type { ReactElement } from "react";
import { AlertCircle, AlertTriangle, Info, ShieldAlert, type LucideIcon } from "lucide-react";
import type { SmartAlert } from "../../types";

/**
 * Styling tokens and icon component mapped to an alert severity level.
 */
interface AlertSeverityStyle {
  wrap: string;
  iconWrap: string;
  Icon: LucideIcon;
  label: string;
}

/**
 * Props accepted by the `SmartAlertsPanel` component.
 */
export interface SmartAlertsPanelProps {
  alerts: SmartAlert[];
}

/**
 * Resolves WCAG 2.1 AA compliant styling tokens and icons for a smart alert severity.
 *
 * @param severity - Severity classification of the triggered threshold alert.
 * @returns Visual container classes, icon component, and screen-reader severity label.
 */
function getAlertStyle(severity: SmartAlert["severity"]): AlertSeverityStyle {
  switch (severity) {
    case "critical":
      return {
        wrap: "border-red-300 bg-red-50/90",
        iconWrap: "bg-red-100 text-red-900",
        Icon: ShieldAlert,
        label: "Critical alert",
      };
    case "warning":
      return {
        wrap: "border-orange-300 bg-orange-50/80",
        iconWrap: "bg-orange-100 text-orange-900",
        Icon: AlertTriangle,
        label: "Warning alert",
      };
    case "advisory":
      return {
        wrap: "border-amber-300 bg-amber-50/70",
        iconWrap: "bg-amber-100 text-amber-900",
        Icon: AlertCircle,
        label: "Advisory alert",
      };
    default:
      return {
        wrap: "border-sky-300 bg-sky-50/70",
        iconWrap: "bg-sky-100 text-sky-900",
        Icon: Info,
        label: "Informational alert",
      };
  }
}

/**
 * Displays rule-based pollution threshold alerts with live region updates for
 * screen readers.
 *
 * @param props - Active threshold alerts for the current location and forecast.
 * @returns The rendered smart threshold alerts panel.
 */
export function SmartAlertsPanel({ alerts }: SmartAlertsPanelProps): ReactElement {
  if (alerts.length === 0) {
    return (
      <div
        className="card-surface p-5"
        role="region"
        aria-labelledby="smart-alerts-heading"
        aria-live="polite"
      >
        <h2 id="smart-alerts-heading" className="text-base font-bold text-slate-900">
          Smart Threshold Alerts
        </h2>
        <p className="mt-2 text-sm text-slate-600">
          No elevated pollution or forecast-spike thresholds are currently triggered for this
          location.
        </p>
      </div>
    );
  }

  return (
    <div
      className="card-surface p-5"
      role="region"
      aria-labelledby="smart-alerts-heading"
      aria-live="polite"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 id="smart-alerts-heading" className="text-base font-bold text-slate-900">
            Smart Threshold Alerts
          </h2>
          <p className="text-xs text-slate-600">
            Generated automatically from live estimates and 24-hour forecast rules (in-app only; no
            background push).
          </p>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-800">
          {alerts.length} Active
        </span>
      </div>

      <div className="mt-4 space-y-3">
        {alerts.map((alert) => {
          const style = getAlertStyle(alert.severity);
          const Icon = style.Icon;
          return (
            <div
              key={alert.id}
              role="alert"
              className={`rounded-xl border p-4 ${style.wrap}`}
            >
              <div className="flex items-start gap-3">
                <div className={`rounded-lg p-2 ${style.iconWrap}`}>
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-bold text-slate-900">
                      <span className="sr-only">{style.label}: </span>
                      {alert.title}
                    </h3>
                    {alert.time_window && (
                      <span className="rounded-full bg-white/90 px-2 py-0.5 text-[11px] font-semibold text-slate-800">
                        {alert.time_window}
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-800">
                    <span className="font-semibold">Why triggered:</span> {alert.reason}
                  </p>
                  <p className="mt-1 text-xs text-slate-900">
                    <span className="font-semibold">Suggested action:</span>{" "}
                    {alert.suggested_action}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
