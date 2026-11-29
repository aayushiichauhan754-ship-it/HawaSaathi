import type { ReactElement } from "react";
import {
  AlertCircle,
  AlertTriangle,
  CloudOff,
  Leaf,
  OctagonAlert,
  ShieldAlert,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import type { AqiBadgeTone } from "../../types";
import { AQI_TONE_STYLES } from "../../utils/aqi";

/**
 * Props accepted by the `StatusBadge` component.
 */
export interface StatusBadgeProps {
  category: string;
  tone: AqiBadgeTone;
  size?: "sm" | "md";
}

/**
 * Resolves the appropriate Lucide icon component for an AQI badge tone.
 *
 * @param tone - Semantic AQI tone identifier.
 * @returns A Lucide icon component matching the severity level.
 */
function getIcon(tone: AqiBadgeTone): LucideIcon {
  switch (tone) {
    case "good":
      return ShieldCheck;
    case "satisfactory":
      return Leaf;
    case "moderate":
      return AlertCircle;
    case "poor":
      return AlertTriangle;
    case "very_poor":
      return ShieldAlert;
    case "severe":
      return OctagonAlert;
    default:
      return CloudOff;
  }
}

/**
 * Displays a WCAG 2.1 AA compliant pill badge representing an Indian NAQI category.
 *
 * @param props - Badge label, semantic tone, and optional size variant.
 * @returns The rendered status badge element.
 */
export function StatusBadge({ category, tone, size = "md" }: StatusBadgeProps): ReactElement {
  const style = AQI_TONE_STYLES[tone] || AQI_TONE_STYLES.neutral;
  const Icon = getIcon(tone);
  const padding = size === "sm" ? "px-2.5 py-1 text-xs" : "px-3 py-1.5 text-sm";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold ${style.bg} ${style.text} ${style.border} ${padding}`}
    >
      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
      <span className="sr-only">Air quality status: </span>
      <span>{category}</span>
    </span>
  );
}
