import type { AqiBadgeTone } from "../types";

/** Upper inclusive Indian NAQI threshold for the "Good" category. */
export const AQI_GOOD_MAX = 50;

/** Upper inclusive Indian NAQI threshold for the "Satisfactory" category. */
export const AQI_SATISFACTORY_MAX = 100;

/** Upper inclusive Indian NAQI threshold for the "Moderately Polluted" category. */
export const AQI_MODERATE_MAX = 200;

/** Upper inclusive Indian NAQI threshold for the "Poor" category. */
export const AQI_POOR_MAX = 300;

/** Upper inclusive Indian NAQI threshold for the "Very Poor" category. */
export const AQI_VERY_POOR_MAX = 400;

/** Number of characters in an `HH:MM` formatted hour label. */
const HOUR_LABEL_LENGTH = 5;

/** Minimum parts expected when splitting an ISO-8601 date-time string on `"T"`. */
const MIN_ISO_PARTS = 2;

/**
 * Tailwind CSS style tokens and accessible label metadata for an AQI badge tone.
 * All text/background combinations are chosen to meet WCAG 2.1 AA (>= 4.5:1) contrast.
 */
export interface ToneStyle {
  bg: string;
  text: string;
  border: string;
  dot: string;
  label: string;
}

/**
 * Mapping from semantic AQI badge tones to WCAG 2.1 AA compliant Tailwind styles.
 */
export const AQI_TONE_STYLES: Record<AqiBadgeTone, ToneStyle> = {
  good: {
    bg: "bg-teal-50",
    text: "text-teal-900",
    border: "border-teal-300",
    dot: "bg-teal-700",
    label: "Good (0-50)",
  },
  satisfactory: {
    bg: "bg-emerald-50",
    text: "text-emerald-900",
    border: "border-emerald-300",
    dot: "bg-emerald-700",
    label: "Satisfactory (51-100)",
  },
  moderate: {
    bg: "bg-amber-50",
    text: "text-amber-900",
    border: "border-amber-300",
    dot: "bg-amber-700",
    label: "Moderately Polluted (101-200)",
  },
  poor: {
    bg: "bg-orange-50",
    text: "text-orange-900",
    border: "border-orange-300",
    dot: "bg-orange-700",
    label: "Poor (201-300)",
  },
  very_poor: {
    bg: "bg-rose-50",
    text: "text-rose-900",
    border: "border-rose-300",
    dot: "bg-rose-700",
    label: "Very Poor (301-400)",
  },
  severe: {
    bg: "bg-red-100",
    text: "text-red-950",
    border: "border-red-300",
    dot: "bg-red-800",
    label: "Severe (401-500)",
  },
  neutral: {
    bg: "bg-slate-100",
    text: "text-slate-800",
    border: "border-slate-300",
    dot: "bg-slate-600",
    label: "Unavailable",
  },
};

/**
 * Maps a numeric Indian National AQI (NAQI) reading to a semantic badge tone.
 *
 * @param aqi - Numeric Indian NAQI value, or `null` if unavailable.
 * @returns The corresponding `AqiBadgeTone` key.
 */
export function getToneFromAqi(aqi: number | null): AqiBadgeTone {
  if (aqi === null || Number.isNaN(aqi)) return "neutral";
  if (aqi <= AQI_GOOD_MAX) return "good";
  if (aqi <= AQI_SATISFACTORY_MAX) return "satisfactory";
  if (aqi <= AQI_MODERATE_MAX) return "moderate";
  if (aqi <= AQI_POOR_MAX) return "poor";
  if (aqi <= AQI_VERY_POOR_MAX) return "very_poor";
  return "severe";
}

/**
 * Extracts a compact `HH:MM` hour label from an ISO-8601 timestamp string.
 *
 * @param isoTime - ISO-8601 date-time string (e.g., `"2026-11-26T14:00"`).
 * @returns The `HH:MM` slice, or the original string if no `"T"` separator exists.
 */
export function formatHourLabel(isoTime: string): string {
  const parts = isoTime.split("T");
  if (parts.length < MIN_ISO_PARTS) return isoTime;
  return parts[1].slice(0, HOUR_LABEL_LENGTH);
}

/**
 * Formats an optional ISO-8601 timestamp into a human-readable Indian English date/time string.
 *
 * @param iso - Optional ISO-8601 timestamp string.
 * @returns Formatted local timestamp string, `"Not available"` when empty, or the input string if unparseable.
 */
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
