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

interface ForecastChartProps {
  hourly: HourlyForecastPoint[];
}

export function ForecastChart({ hourly }: ForecastChartProps) {
  const chartData = hourly.slice(0, 24).map((pt) => ({
    hour: formatHourLabel(pt.time),
    indian_aqi: pt.indian_aqi,
    pm2_5: pt.pm2_5,
    pm10: pt.pm10,
  }));

  if (chartData.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-500">
        No 24-hour forecast series available.
      </div>
    );
  }

  return (
    <div className="h-72 w-full" aria-label="24-hour air quality and PM2.5 trend chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
          <defs>
            <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0d9488" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#0d9488" stopOpacity={0.02} />
            </linearGradient>
            <linearGradient id="pmGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0f172a" stopOpacity={0.18} />
              <stop offset="95%" stopColor="#0f172a" stopOpacity={0.01} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis
            dataKey="hour"
            tick={{ fontSize: 11, fill: "#64748b" }}
            interval={2}
            axisLine={{ stroke: "#cbd5e1" }}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#64748b" }}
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
            stroke="#0d9488"
            strokeWidth={2.5}
            fill="url(#aqiGradient)"
          />
          <Area
            type="monotone"
            dataKey="pm2_5"
            name="PM2.5 (µg/m³)"
            stroke="#334155"
            strokeWidth={2}
            fill="url(#pmGradient)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

