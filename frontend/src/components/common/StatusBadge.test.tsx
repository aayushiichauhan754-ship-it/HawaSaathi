import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { AqiBadgeTone } from "../../types";
import { AQI_TONE_STYLES } from "../../utils/aqi";
import { StatusBadge } from "./StatusBadge";

describe("StatusBadge", () => {
  const cases: Array<{ tone: AqiBadgeTone; category: string }> = [
    { tone: "good", category: "Good" },
    { tone: "satisfactory", category: "Satisfactory" },
    { tone: "moderate", category: "Moderately Polluted" },
    { tone: "poor", category: "Poor" },
    { tone: "very_poor", category: "Very Poor" },
    { tone: "severe", category: "Severe" },
    { tone: "neutral", category: "Unavailable" },
  ];

  it.each(cases)("renders '$category' with expected classes for tone '$tone'", ({ tone, category }) => {
    const { container } = render(<StatusBadge category={category} tone={tone} />);
    const badge = container.querySelector("span.inline-flex");

    expect(screen.getByText(category)).toBeInTheDocument();
    expect(badge).not.toBeNull();
    expect(badge).toHaveClass(
      AQI_TONE_STYLES[tone].bg,
      AQI_TONE_STYLES[tone].text,
      AQI_TONE_STYLES[tone].border
    );
  });

  it("supports sm and md size variants", () => {
    const { container, rerender } = render(<StatusBadge category="Poor" tone="poor" size="sm" />);
    expect(container.querySelector("span.inline-flex")).toHaveClass("px-2.5", "py-1", "text-xs");

    rerender(<StatusBadge category="Poor" tone="poor" size="md" />);
    expect(container.querySelector("span.inline-flex")).toHaveClass("px-3", "py-1.5", "text-sm");
  });
});
