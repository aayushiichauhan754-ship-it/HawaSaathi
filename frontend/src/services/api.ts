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

/** Base API origin configured via Vite environment variables, without trailing slash. */
const BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

/** Versioned API path prefix for HawaSaathi backend endpoints. */
const API_PREFIX = `${BASE_URL}/api/v1`;

/** Request timeout duration in milliseconds before aborting fetch calls. */
const REQUEST_TIMEOUT_MS = 20_000;

/** Maximum number of location search results requested from the backend. */
const LOCATION_SEARCH_LIMIT = 8;

/**
 * Parameters required to fetch an air-quality snapshot for a location.
 */
export interface GetAirQualityParams {
  latitude: number;
  longitude: number;
  cityName?: string;
  state?: string | null;
  refresh?: boolean;
  useDemoIfUnavailable?: boolean;
}

/**
 * Request payload for generating a personalized daily routine plan.
 */
export interface PlanRoutinePayload {
  latitude: number;
  longitude: number;
  city_name: string;
  preferences: RoutinePreferences;
  use_demo_if_unavailable: boolean;
}

/**
 * Single conversation message entry sent as context to the AI assistant.
 */
export interface ChatHistoryItem {
  role: "user" | "assistant";
  content: string;
}

/**
 * Request payload for sending a user message to the HawaSaathi AI companion.
 */
export interface SendChatMessagePayload {
  message: string;
  latitude: number;
  longitude: number;
  city_name: string;
  preferences?: RoutinePreferences;
  history: ChatHistoryItem[];
  use_demo_if_unavailable: boolean;
}

/**
 * Acknowledgement response returned after logging a community challenge action.
 */
export interface CommunityLogResponse {
  acknowledged: boolean;
}

/**
 * Shape of an error payload returned by FastAPI endpoints.
 */
interface ApiErrorBody {
  detail?: unknown;
}

/**
 * Executes a typed JSON HTTP request against the HawaSaathi API with timeout handling.
 *
 * @typeParam T - Expected decoded JSON response type.
 * @param path - Endpoint path relative to `/api/v1`.
 * @param init - Optional Fetch API request configuration.
 * @returns A promise resolving to the parsed JSON response body.
 */
async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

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
        const errBody = (await response.json()) as ApiErrorBody;
        if (errBody?.detail) {
          detail =
            typeof errBody.detail === "string"
              ? errBody.detail
              : JSON.stringify(errBody.detail);
        }
      } catch {
        // Keep generic message when response body is not valid JSON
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

/**
 * Typed client wrapper for all HawaSaathi backend REST API endpoints.
 */
export const api = {
  /**
   * Fetches backend health status and configured service integration flags.
   *
   * @returns A promise resolving to the backend `HealthStatus`.
   */
  getHealth: (): Promise<HealthStatus> => requestJson<HealthStatus>("/health"),

  /**
   * Retrieves the curated list of popular Indian cities.
   *
   * @returns A promise resolving to an array of `LocationResult` items.
   */
  getPopularLocations: (): Promise<LocationResult[]> =>
    requestJson<LocationResult[]>("/locations/popular"),

  /**
   * Searches Indian cities and locations matching a user query string.
   *
   * @param query - Partial or full city name to search.
   * @returns A promise resolving to matching `LocationResult` entries.
   */
  searchLocations: (query: string): Promise<LocationResult[]> =>
    requestJson<LocationResult[]>(
      `/locations/search?q=${encodeURIComponent(query)}&limit=${LOCATION_SEARCH_LIMIT}`
    ),

  /**
   * Retrieves current air quality, pollutant breakdown, weather, and 24-hour forecast.
   *
   * @param params - Coordinates, city context, refresh flag, and demo fallback option.
   * @returns A promise resolving to an `AirQualitySnapshot`.
   */
  getAirQuality: (params: GetAirQualityParams): Promise<AirQualitySnapshot> => {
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

  /**
   * Generates an adaptive Morning/Afternoon/Evening routine plan for the user.
   *
   * @param payload - Location coordinates, city name, preferences, and demo fallback flag.
   * @returns A promise resolving to a `RoutinePlanResponse`.
   */
  planRoutine: (payload: PlanRoutinePayload): Promise<RoutinePlanResponse> =>
    requestJson<RoutinePlanResponse>("/routine/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Evaluates indoor air quality risk factors and returns a room improvement checklist.
   *
   * @param payload - Room configuration, cooking, ventilation, smoke, and filtration inputs.
   * @returns A promise resolving to an `IndoorAssessmentResponse`.
   */
  assessIndoor: (payload: IndoorAssessmentRequest): Promise<IndoorAssessmentResponse> =>
    requestJson<IndoorAssessmentResponse>("/indoor/assess", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Calculates CO2-equivalent emission savings across commute, electricity, and waste habits.
   *
   * @param payload - Baseline vs. alternative lifestyle and commute parameters.
   * @returns A promise resolving to an `ImpactCalculatorResponse`.
   */
  calculateImpact: (payload: ImpactCalculatorRequest): Promise<ImpactCalculatorResponse> =>
    requestJson<ImpactCalculatorResponse>("/impact/calculate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Sends a conversational query to the HawaSaathi AI companion grounded in live AQI context.
   *
   * @param payload - User message, city coordinates, routine preferences, and recent chat history.
   * @returns A promise resolving to a `ChatResponse`.
   */
  sendChatMessage: (payload: SendChatMessagePayload): Promise<ChatResponse> =>
    requestJson<ChatResponse>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Fetches weekly clean-air challenges and illustrative neighborhood benchmarks.
   *
   * @returns A promise resolving to a `CommunityOverviewResponse`.
   */
  getCommunityOverview: (): Promise<CommunityOverviewResponse> =>
    requestJson<CommunityOverviewResponse>("/community/overview"),

  /**
   * Logs completion state for a community sustainability challenge.
   *
   * @param challengeId - Unique identifier of the community challenge.
   * @param completed - Whether the challenge was marked completed or unchecked.
   * @param cityName - Active city name associated with the action.
   * @returns A promise resolving to the acknowledgement payload.
   */
  logCommunityAction: (
    challengeId: string,
    completed: boolean,
    cityName: string
  ): Promise<CommunityLogResponse> =>
    requestJson<CommunityLogResponse>("/community/log", {
      method: "POST",
      body: JSON.stringify({
        challenge_id: challengeId,
        completed,
        city_name: cityName,
      }),
    }),
};
