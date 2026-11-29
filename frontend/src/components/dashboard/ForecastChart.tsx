import type { ReactElement } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { HourlyForecastPoint } from "../../types";
import { formatHourLabel } from "../../utils/aqi";

/** Maximum number of hourly forecast points displayed in the 24-hour chart. */
const FORECAST_HOURS_LIMIT = 24;

/** Tick interval used on the horizontal hour axis to prevent label overlap. */
const CHART_X_AXIS_INTERVAL = 2;

/** Outer chart margins in pixels. */
const CHART_MARGIN = { top: 10, right: 16, left: -12, bottom: 0 };

/** Stroke width in pixels for the Indian AQI trend line. */
const AQI_STROKE_WIDTH = 2.5;

/** Stroke width in pixels for the PM2.5 trend line. */
const PM_STROKE_WIDTH = 2;

/**
 * Props accepted by the `ForecastChart` component.
 */
export interface ForecastChartProps {
  hourly: HourlyForecastPoint[];
}

/**
 * Renders a responsive 24-hour Indian AQI and PM2.5 trend area chart along with
 * a screen-reader summary of the forecasted range.
 *
 * @param props - Hourly air-quality forecast points.
 * @returns The forecast chart container or an empty-state message.
 */
export function ForecastChart({ hourly }: ForecastChartProps): ReactElement {
  const chartData = hourly.slice(0, FORECAST_HOURS_LIMIT).map((pt) => ({
    hour: formatHourLabel(pt.time),
    indian_aqi: pt.indian_aqi,
    pm2_5: pt.pm2_5,
    pm10: pt.pm10,
  }));

  if (chartData.length === 0) {
    return (
      <div
        role="status"
        className="flex h-64 items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-600"
      >
        No 24-hour forecast series available.
      </div>
    );
  }

  const aqiValues = chartData
    .map((point) => point.indian_aqi)
    .filter((value): value is number => value !== null);
  const summaryText =
    aqiValues.length > 0
      ? `24-hour forecast covering ${chartData.length} hours from ${chartData[0].hour} to ${chartData[chartData.length - 1].hour}, with estimated Indian AQI ranging from ${Math.min(...aqiValues)} to ${Math.max(...aqiValues)}.`
      : `24-hour forecast covering ${chartData.length} hours.`;

  return (
    <div
      role="region"
      aria-label="24-hour air quality and PM2.5 trend chart"
      className="h-72 w-full"
    >
      <p className="sr-only">{summaryText}</p>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={CHART_MARGIN}>
          <defs>
            <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0f766e" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#0f766e" stopOpacity={0.02} />
            </linearGradient>
            <linearGradient id="pmGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0f172a" stopOpacity={0.18} />
              <stop offset="95%" stopColor="#0f172a" stopOpacity={0.01} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis
            dataKey="hour"
            tick={{ fontSize: 11, fill: "#475569" }}
            interval={CHART_X_AXIS_INTERVAL}
            axisLine={{ stroke: "#cbd5e1" }}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#475569" }}
            axisLine={{ stroke: "#cbd5e1" }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#ffffff",
              borderRadius: "12px",
              border: "1px solid #e2e8f0",
              fontSize: "12px",
            }}
          />
          <Area
            type="monotone"
            dataKey="indian_aqi"
            name="Est. Indian AQI"
            stroke="#0f766e"
            strokeWidth={AQI_STROKE_WIDTH}
            fill="url(#aqiGradient)"
          />
          <Area
            type="monotone"
            dataKey="pm2_5"
            name="PM2.5 (µg/m³)"
            stroke="#334155"
            strokeWidth={PM_STROKE_WIDTH}
            fill="url(#pmGradient)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
