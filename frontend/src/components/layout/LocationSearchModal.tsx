import { useEffect, useState } from "react";
import { LocateFixed, MapPin, Search, X } from "lucide-react";
import { api } from "../../services/api";
import type { LocationResult } from "../../types";

interface LocationSearchModalProps {
  open: boolean;
  onClose: () => void;
  onSelectLocation: (loc: LocationResult) => void;
}

export function LocationSearchModal({
  open,
  onClose,
  onSelectLocation,
}: LocationSearchModalProps) {
  const [query, setQuery] = useState("");
  const [popular, setPopular] = useState<LocationResult[]>([]);
  const [results, setResults] = useState<LocationResult[]>([]);
  const [searching, setSearching] = useState(false);
  const [geoError, setGeoError] = useState<string | null>(null);
  const [locating, setLocating] = useState(false);

  useEffect(() => {
    if (!open) return;
    setGeoError(null);
    api
      .getPopularLocations()
      .then(setPopular)
      .catch(() => setPopular([]));
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults([]);
      return;
    }
    const timer = window.setTimeout(() => {
      setSearching(true);
      api
        .searchLocations(trimmed)
        .then(setResults)
        .catch(() => setResults([]))
        .finally(() => setSearching(false));
    }, 280);
    return () => window.clearTimeout(timer);
  }, [query, open]);

  if (!open) return null;

  const handleUseBrowserLocation = () => {
    if (!navigator.geolocation) {
      setGeoError("Browser geolocation is not supported here. Please search and pick a city manually.");
      return;
    }
    setLocating(true);
    setGeoError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        onSelectLocation({
          name: "My Current Location",
          country: "India",
          latitude: Number(pos.coords.latitude.toFixed(4)),
          longitude: Number(pos.coords.longitude.toFixed(4)),
        });
        onClose();
      },
      (err) => {
        setLocating(false);
        setGeoError(
          err.code === err.PERMISSION_DENIED
            ? "Location permission was denied. Select any Indian city below instead."
            : "Could not determine your GPS coordinates. Please select a city manually."
        );
      },
      { timeout: 8000 }
    );
  };

  const displayedList = query.trim().length >= 2 ? results : popular;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="location-modal-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <div>
            <h2 id="location-modal-title" className="text-lg font-bold text-slate-900">
              Select Indian City or Location
            </h2>
            <p className="text-xs text-slate-500">
              Search any city or use browser GPS for local air quality estimates.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            aria-label="Close location selector"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4 flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <label htmlFor="city-search-input" className="sr-only">
              Search Indian city
            </label>
            <input
              id="city-search-input"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search city (e.g. Delhi, Jaipur, Patna, Pune)..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-500 focus:bg-white"
              autoFocus
            />
          </div>
          <button
            type="button"
            onClick={handleUseBrowserLocation}
            disabled={locating}
            className="btn-secondary shrink-0"
          >
            <LocateFixed className="h-4 w-4 text-teal-600" aria-hidden="true" />
            <span>{locating ? "Locating..." : "Use My Location"}</span>
          </button>
        </div>

        {geoError && (
          <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800" role="status">
            {geoError}
          </p>
        )}

        <div className="mt-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {query.trim().length >= 2
              ? searching
                ? "Searching..."
                : "Matching Locations"
              : "Popular Indian Cities"}
          </p>
          <ul className="mt-2 max-h-64 space-y-1 overflow-y-auto pr-1">
            {displayedList.length === 0 && !searching && (
              <li className="rounded-xl bg-slate-50 p-4 text-center text-sm text-slate-500">
                No matching cities found. Try another spelling.
              </li>
            )}
            {displayedList.map((loc, idx) => (
              <li key={`${loc.name}-${loc.latitude}-${idx}`}>
                <button
                  type="button"
                  onClick={() => {
                    onSelectLocation(loc);
                    onClose();
                  }}
                  className="flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left transition hover:bg-teal-50"
                >
                  <div className="flex items-center gap-2.5">
                    <MapPin className="h-4 w-4 text-teal-600" aria-hidden="true" />
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{loc.name}</p>
                      <p className="text-xs text-slate-500">
                        {[loc.state, loc.country].filter(Boolean).join(", ")}
                      </p>
                    </div>
                  </div>
                  <span className="font-mono text-xs text-slate-400">
                    {loc.latitude.toFixed(2)}, {loc.longitude.toFixed(2)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

