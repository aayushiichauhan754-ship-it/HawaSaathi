import type {
  AirQualitySnapshot,
  ChatResponse,
  CommunityOverviewResponse,
  HealthStatus,
  ImpactCalculatorRequest,
  ImpactCalculatorResponse,
  IndoorAssessmentRequest,
  IndoorAssessmentResponse,
  LocationResult,
  RoutinePlanResponse,
  RoutinePreferences,
} from "../types";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const API_PREFIX = `${BASE_URL}/api/v1`;

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), 20000);

  try {
    const response = await fetch(`${API_PREFIX}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers || {}),
      },
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const errBody = await response.json();
        if (errBody?.detail) {
          detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
        }
      } catch {
        // Keep generic message
      }
      throw new Error(detail);
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error("Request timed out. Please verify the backend server is running.");
    }
    throw err;
  } finally {
    window.clearTimeout(timer);
  }
}

export const api = {
  getHealth: () => requestJson<HealthStatus>("/health"),

  getPopularLocations: () => requestJson<LocationResult[]>("/locations/popular"),

  searchLocations: (query: string) =>
    requestJson<LocationResult[]>(`/locations/search?q=${encodeURIComponent(query)}&limit=8`),

  getAirQuality: (params: {
    latitude: number;
    longitude: number;
    cityName?: string;
    state?: string | null;
    refresh?: boolean;
    useDemoIfUnavailable?: boolean;
  }) => {
    const qs = new URLSearchParams({
      latitude: String(params.latitude),
      longitude: String(params.longitude),
      refresh: String(Boolean(params.refresh)),
      use_demo_if_unavailable: String(Boolean(params.useDemoIfUnavailable)),
    });
    if (params.cityName) qs.set("city_name", params.cityName);
    if (params.state) qs.set("state", params.state);
    return requestJson<AirQualitySnapshot>(`/air-quality?${qs.toString()}`);
  },

  planRoutine: (payload: {
    latitude: number;
    longitude: number;
    city_name: string;
    preferences: RoutinePreferences;
    use_demo_if_unavailable: boolean;
  }) =>
    requestJson<RoutinePlanResponse>("/routine/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  assessIndoor: (payload: IndoorAssessmentRequest) =>
    requestJson<IndoorAssessmentResponse>("/indoor/assess", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  calculateImpact: (payload: ImpactCalculatorRequest) =>
    requestJson<ImpactCalculatorResponse>("/impact/calculate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  sendChatMessage: (payload: {
    message: string;
    latitude: number;
    longitude: number;
    city_name: string;
    preferences?: RoutinePreferences;
    history: Array<{ role: "user" | "assistant"; content: string }>;
    use_demo_if_unavailable: boolean;
  }) =>
    requestJson<ChatResponse>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getCommunityOverview: () => requestJson<CommunityOverviewResponse>("/community/overview"),

  logCommunityAction: (challengeId: string, completed: boolean, cityName: string) =>
    requestJson<{ acknowledged: boolean }>("/community/log", {
      method: "POST",
      body: JSON.stringify({
        challenge_id: challengeId,
        completed,
        city_name: cityName,
      }),
    }),
};

