import {
  AlertCircle,
  AlertTriangle,
  CloudOff,
  Leaf,
  OctagonAlert,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import type { AqiBadgeTone } from "../../types";
import { AQI_TONE_STYLES } from "../../utils/aqi";

interface StatusBadgeProps {
  category: string;
  tone: AqiBadgeTone;
  size?: "sm" | "md";
}

function getIcon(tone: AqiBadgeTone) {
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

export function StatusBadge({ category, tone, size = "md" }: StatusBadgeProps) {
  const style = AQI_TONE_STYLES[tone] || AQI_TONE_STYLES.neutral;
  const Icon = getIcon(tone);
  const padding = size === "sm" ? "px-2.5 py-1 text-xs" : "px-3 py-1.5 text-sm";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold ${style.bg} ${style.text} ${style.border} ${padding}`}
    >
      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
      <span>{category}</span>
    </span>
  );
}

