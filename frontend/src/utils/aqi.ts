import type { AqiBadgeTone } from "../types";

export interface ToneStyle {
  bg: string;
  text: string;
  border: string;
  dot: string;
  label: string;
}

export const AQI_TONE_STYLES: Record<AqiBadgeTone, ToneStyle> = {
  good: {
    bg: "bg-teal-50",
    text: "text-teal-800",
    border: "border-teal-200",
    dot: "bg-teal-600",
    label: "Good (0-50)",
  },
  satisfactory: {
    bg: "bg-emerald-50",
    text: "text-emerald-800",
    border: "border-emerald-200",
    dot: "bg-emerald-600",
    label: "Satisfactory (51-100)",
  },
  moderate: {
    bg: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-200",
    dot: "bg-amber-500",
    label: "Moderately Polluted (101-200)",
  },
  poor: {
    bg: "bg-orange-50",
    text: "text-orange-800",
    border: "border-orange-200",
    dot: "bg-orange-600",
    label: "Poor (201-300)",
  },
  very_poor: {
    bg: "bg-rose-50",
    text: "text-rose-800",
    border: "border-rose-200",
    dot: "bg-rose-600",
    label: "Very Poor (301-400)",
  },
  severe: {
    bg: "bg-red-100",
    text: "text-red-900",
    border: "border-red-300",
    dot: "bg-red-800",
    label: "Severe (401-500)",
  },
  neutral: {
    bg: "bg-slate-100",
    text: "text-slate-700",
    border: "border-slate-200",
    dot: "bg-slate-500",
    label: "Unavailable",
  },
};

export function getToneFromAqi(aqi: number | null): AqiBadgeTone {
  if (aqi === null || Number.isNaN(aqi)) return "neutral";
  if (aqi <= 50) return "good";
  if (aqi <= 100) return "satisfactory";
  if (aqi <= 200) return "moderate";
  if (aqi <= 300) return "poor";
  if (aqi <= 400) return "very_poor";
  return "severe";
}

export function formatHourLabel(isoTime: string): string {
  const parts = isoTime.split("T");
  if (parts.length < 2) return isoTime;
  return parts[1].slice(0, 5);
}

export function formatTimestampReadable(iso?: string | null): string {
  if (!iso) return "Not available";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

