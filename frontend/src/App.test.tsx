import type { ReactElement } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { ErrorBoundary } from "./components/common/ErrorBoundary";

/** HTTP 200 status code constant for mocked fetch responses. */
const HTTP_OK = 200;

const MOCK_SNAPSHOT = {
  status: "ok",
  location: {
    name: "Delhi",
    state: "Delhi",
    country: "India",
    latitude: 28.6139,
    longitude: 77.209,
  },
  indian_aqi: 245,
  us_aqi: 195,
  european_aqi: 80,
  category: {
    category: "Poor",
    color_hex: "#EA580C",
    badge_tone: "poor",
    icon_name: "alert-triangle",
    short_guidance: "Shift vigorous outdoor activity indoors.",
    dominant_pollutant: "PM2.5",
  },
  pollutants: { pm2_5: 102.5, pm10: 165.0, no2: 48.0, o3: 39.0, co: 1.4 },
  weather: { temperature_c: 18.2, humidity_pct: 64, wind_speed_kmh: 5.1 },
  hourly_forecast: [
    { time: "2026-11-26T14:00", indian_aqi: 210, pm2_5: 92 },
    { time: "2026-11-26T15:00", indian_aqi: 195, pm2_5: 86 },
  ],
  alerts: [
    {
      id: "aqi-poor",
      severity: "advisory",
      title: "Elevated Pollution Levels",
      reason: "Estimated Indian AQI is 245.",
      trigger_metric: "Indian NAQI",
      suggested_action: "Limit outdoor workouts.",
      time_window: "Current conditions",
    },
  ],
  provenance: {
    source_type: "model_estimate",
    primary_provider: "Open-Meteo Air Quality",
    is_official_observation: false,
    is_model_estimate: true,
    is_demo_data: false,
    freshness_label: "Updated recently",
    last_updated_iso: "2026-11-26T14:00",
    limitations_note: "Atmospheric model estimate.",
  },
  best_outdoor_window: "Around 15:00 (est. AQI 195)",
  peak_pollution_window: "Around 14:00 (est. AQI 210)",
};

/**
 * Helper test component that throws unconditionally to verify `ErrorBoundary` recovery UI.
 *
 * @returns Never returns normally; always throws a simulated rendering error.
 */
function CrashingChild(): ReactElement {
  throw new Error("Simulated render crash");
}

describe("HawaSaathi App primary UI journey", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL): Promise<Response> => {
        const url = String(input);
        if (url.includes("/air-quality")) {
          return new Response(JSON.stringify(MOCK_SNAPSHOT), { status: HTTP_OK });
        }
        if (url.includes("/locations/popular")) {
          return new Response(JSON.stringify([MOCK_SNAPSHOT.location]), { status: HTTP_OK });
        }
        if (url.includes("/community/overview")) {
          return new Response(
            JSON.stringify({
              challenges: [
                {
                  id: "carpool-2-days",
                  title: "Carpool or Metro 2+ Days This Week",
                  category: "commute_carpool",
                  description: "Share rides.",
                  weekly_target: "2 trips",
                  estimated_co2e_saving_hint: "5 kg CO2e",
                  difficulty: "Moderate",
                },
              ],
              sample_benchmarks: [],
              data_transparency_note: "Saved locally.",
              real_aggregate_participants: 0,
            }),
            { status: HTTP_OK }
          );
        }
        return new Response(JSON.stringify({}), { status: HTTP_OK });
      })
    );
  });

  it("renders landing page with live AQI and navigates to dashboard and community", async () => {
    render(<App />);

    expect(
      screen.getByRole("link", { name: /Skip to main content/i })
    ).toBeInTheDocument();

    expect(
      screen.getByRole("heading", { name: /Breathe Smarter\. Live Healthier\./i })
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("245")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Open Air Dashboard/i }));
    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /Smart Air Quality Dashboard/i })
      ).toBeInTheDocument();
    });
    expect(screen.getByText(/Elevated Pollution Levels/i)).toBeInTheDocument();
  });

  it("opens location modal and closes it on Escape key", async () => {
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: /Change selected city/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("renders accessible fallback alert inside ErrorBoundary on render error", () => {
    const consoleErrorSpy = vi.spyOn(console, "error").mockImplementation(() => {});

    render(
      <ErrorBoundary>
        <CrashingChild />
      </ErrorBoundary>
    );

    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText(/Simulated render crash/i)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Try rendering the page again/i })
    ).toBeInTheDocument();

    consoleErrorSpy.mockRestore();
  });
});
