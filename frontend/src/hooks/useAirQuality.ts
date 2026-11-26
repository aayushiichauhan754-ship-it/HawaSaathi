import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";
import type { AirQualitySnapshot, LocationResult } from "../types";

export const DEFAULT_INDIAN_CITY: LocationResult = {
  name: "Delhi",
  state: "Delhi",
  country: "India",
  country_code: "IN",
  latitude: 28.6139,
  longitude: 77.209,
};

export function useAirQuality(location: LocationResult, useDemoIfUnavailable: boolean) {
  const [snapshot, setSnapshot] = useState<AirQualitySnapshot | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    async (forceRefresh = false) => {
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

  return { snapshot, loading, error, refresh: () => load(true) };
}

