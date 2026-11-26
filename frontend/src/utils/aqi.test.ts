import { describe, expect, it } from "vitest";
import { formatHourLabel, getToneFromAqi } from "./aqi";

describe("AQI utility helpers", () => {
  it("maps Indian NAQI ranges to semantic badge tones", () => {
    expect(getToneFromAqi(null)).toBe("neutral");
    expect(getToneFromAqi(42)).toBe("good");
    expect(getToneFromAqi(88)).toBe("satisfactory");
    expect(getToneFromAqi(165)).toBe("moderate");
    expect(getToneFromAqi(245)).toBe("poor");
    expect(getToneFromAqi(340)).toBe("very_poor");
    expect(getToneFromAqi(430)).toBe("severe");
  });

  it("formats ISO hour labels cleanly", () => {
    expect(formatHourLabel("2026-11-26T14:00")).toBe("14:00");
  });
});

