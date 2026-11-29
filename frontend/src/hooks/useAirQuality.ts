import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";
import type { AirQualitySnapshot, LocationResult } from "../types";

/** Default Indian metropolitan city used on initial load before user selection. */
export const DEFAULT_INDIAN_CITY: LocationResult = {
  name: "Delhi",
  state: "Delhi",
  country: "India",
  country_code: "IN",
  latitude: 28.6139,
  longitude: 77.209,
};

/**
 * Return contract for the `useAirQuality` React hook.
 */
export interface UseAirQualityResult {
  snapshot: AirQualitySnapshot | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
}

/**
 * Fetches and manages real-time air-quality state for a given location.
 *
 * @param location - Selected city or coordinate location.
 * @param useDemoIfUnavailable - Whether to request demo winter smog data when live providers fail.
 * @returns Current snapshot, loading status, error message, and manual refresh callback.
 */
export function useAirQuality(
  location: LocationResult,
  useDemoIfUnavailable: boolean
): UseAirQualityResult {
  const [snapshot, setSnapshot] = useState<AirQualitySnapshot | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  /**
   * Loads air-quality data from the backend API.
   *
   * @param forceRefresh - When `true`, bypasses backend cache for a fresh fetch.
   * @returns A promise that resolves once state updates finish.
   */
  const load = useCallback(
    async (forceRefresh = false): Promise<void> => {
      setLoading(true);
      setError(null);
      try {
        const data = await api.getAirQuality({
          latitude: location.latitude,
          longitude: location.longitude,
          cityName: location.name,
          state: location.state,
          refresh: forceRefresh,
          useDemoIfUnavailable,
        });
        setSnapshot(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load air quality data.");
      } finally {
        setLoading(false);
      }
    },
    [location.latitude, location.longitude, location.name, location.state, useDemoIfUnavailable]
  );

  useEffect(() => {
    void load(false);
  }, [load]);

  /**
   * Triggers a forced refresh of the current location's air-quality data.
   *
   * @returns A promise that resolves after the refreshed snapshot loads.
   */
  const refresh = useCallback((): Promise<void> => load(true), [load]);

  return { snapshot, loading, error, refresh };
}
