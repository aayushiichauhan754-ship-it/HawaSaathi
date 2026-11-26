import { AlertCircle, AlertTriangle, Info, ShieldAlert } from "lucide-react";
import type { SmartAlert } from "../../types";

function getAlertStyle(severity: SmartAlert["severity"]) {
  switch (severity) {
    case "critical":
      return {
        wrap: "border-red-300 bg-red-50/90",
        iconWrap: "bg-red-100 text-red-800",
        Icon: ShieldAlert,
      };
    case "warning":
      return {
        wrap: "border-orange-200 bg-orange-50/80",
        iconWrap: "bg-orange-100 text-orange-800",
        Icon: AlertTriangle,
      };
    case "advisory":
      return {
        wrap: "border-amber-200 bg-amber-50/70",
        iconWrap: "bg-amber-100 text-amber-800",
        Icon: AlertCircle,
      };
    default:
      return {
        wrap: "border-sky-200 bg-sky-50/70",
        iconWrap: "bg-sky-100 text-sky-800",
        Icon: Info,
      };
  }
}

export function SmartAlertsPanel({ alerts }: { alerts: SmartAlert[] }) {
  if (alerts.length === 0) {
    return (
      <div className="card-surface p-5">
        <h3 className="text-base font-bold text-slate-900">Smart Threshold Alerts</h3>
        <p className="mt-2 text-sm text-slate-600">
          No elevated pollution or forecast-spike thresholds are currently triggered for this location.
        </p>
      </div>
    );
  }

  return (
    <div className="card-surface p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-bold text-slate-900">Smart Threshold Alerts</h3>
          <p className="text-xs text-slate-500">
            Generated automatically from live estimates and 24-hour forecast rules (in-app only; no background push).
          </p>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
          {alerts.length} Active
        </span>
      </div>

      <div className="mt-4 space-y-3">
        {alerts.map((alert) => {
          const style = getAlertStyle(alert.severity);
          const Icon = style.Icon;
          return (
            <div key={alert.id} className={`rounded-xl border p-4 ${style.wrap}`}>
              <div className="flex items-start gap-3">
                <div className={`rounded-lg p-2 ${style.iconWrap}`}>
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-sm font-bold text-slate-900">{alert.title}</h4>
                    {alert.time_window && (
                      <span className="rounded-full bg-white/80 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                        {alert.time_window}
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-700">
                    <span className="font-semibold">Why triggered:</span> {alert.reason}
                  </p>
                  <p className="mt-1 text-xs text-slate-800">
                    <span className="font-semibold">Suggested action:</span> {alert.suggested_action}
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

