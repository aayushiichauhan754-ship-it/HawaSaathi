import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";

describe("api client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("calls GET endpoints with expected URLs and query parameters", async () => {
    const fetchMock = vi.fn(
      async (_input: RequestInfo | URL, _init?: RequestInit) =>
        new Response(JSON.stringify({ status: "ok" }), { status: 200 })
    );
    vi.stubGlobal("fetch", fetchMock);

    await api.getHealth();
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/health",
      expect.objectContaining({
        headers: expect.objectContaining({ "Content-Type": "application/json" }),
      })
    );

    await api.getPopularLocations();
    expect(fetchMock).toHaveBeenLastCalledWith("/api/v1/locations/popular", expect.any(Object));

    await api.searchLocations("New Delhi");
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/locations/search?q=New%20Delhi&limit=8",
      expect.any(Object)
    );

    await api.getAirQuality({
      latitude: 28.6139,
      longitude: 77.209,
      cityName: "Delhi",
      state: "Delhi",
      refresh: true,
      useDemoIfUnavailable: true,
    });
    const lastUrl = String(fetchMock.mock.calls[fetchMock.mock.calls.length - 1]?.[0] ?? "");
    expect(lastUrl).toContain("/api/v1/air-quality?");
    expect(lastUrl).toContain("latitude=28.6139");
    expect(lastUrl).toContain("longitude=77.209");
    expect(lastUrl).toContain("refresh=true");
    expect(lastUrl).toContain("use_demo_if_unavailable=true");
    expect(lastUrl).toContain("city_name=Delhi");
    expect(lastUrl).toContain("state=Delhi");
  });

  it("sends POST payloads for calculator, indoor, routine, chat, and community log", async () => {
    const fetchMock = vi.fn(
      async (_input: RequestInfo | URL, _init?: RequestInit) =>
        new Response(JSON.stringify({ acknowledged: true }), { status: 200 })
    );
    vi.stubGlobal("fetch", fetchMock);

    await api.calculateImpact({
      round_trip_commute_km: 20,
      current_commute: "petrol_car_solo",
      alternative_commute: "metro_rail",
      daily_electricity_kwh_saved: 2,
      weekly_organic_waste_kg_diverted_from_burning: 4,
      active_days_per_week: 5,
    });
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/impact/calculate",
      expect.objectContaining({ method: "POST" })
    );

    await api.assessIndoor({
      room_type: "bedroom",
      cooking_practice: "lpg_with_exhaust",
      ventilation: "cross_ventilation_windows",
      indoor_smoke_source: "none",
      filtration: "hepa_air_purifier",
    });
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/indoor/assess",
      expect.objectContaining({ method: "POST" })
    );

    await api.planRoutine({
      latitude: 28.61,
      longitude: 77.21,
      city_name: "Delhi",
      use_demo_if_unavailable: false,
      preferences: {
        role: "working_professional",
        commute_mode: "metro_rail",
        commute_duration_minutes: 40,
        activity_preference: "balanced",
        household_routine: "Morning walk",
        sensitive_household_members: false,
      },
    });
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/routine/plan",
      expect.objectContaining({ method: "POST" })
    );

    await api.sendChatMessage({
      message: "Can I jog?",
      latitude: 28.61,
      longitude: 77.21,
      city_name: "Delhi",
      history: [],
      use_demo_if_unavailable: false,
    });
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/assistant/chat",
      expect.objectContaining({ method: "POST" })
    );

    await api.getCommunityOverview();
    expect(fetchMock).toHaveBeenLastCalledWith("/api/v1/community/overview", expect.any(Object));

    await api.logCommunityAction("carpool-2-days", true, "Delhi");
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/v1/community/log",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          challenge_id: "carpool-2-days",
          completed: true,
          city_name: "Delhi",
        }),
      })
    );
  });

  it("extracts backend error details, handles malformed error JSON, and handles timeouts", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ detail: "Rate limit exceeded" }), { status: 429 }))
    );
    await expect(api.getHealth()).rejects.toThrow("Rate limit exceeded");

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ detail: [{ msg: "Invalid latitude" }] }), { status: 422 }))
    );
    await expect(api.getHealth()).rejects.toThrow("Invalid latitude");

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("Internal Error", { status: 500 }))
    );
    await expect(api.getHealth()).rejects.toThrow("Request failed (500)");

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new DOMException("The operation was aborted", "AbortError");
      })
    );
    await expect(api.getHealth()).rejects.toThrow(
      "Request timed out. Please verify the backend server is running."
    );
  });
});
