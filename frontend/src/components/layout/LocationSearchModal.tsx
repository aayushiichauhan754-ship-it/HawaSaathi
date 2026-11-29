import { useEffect, useRef, useState, type ReactElement } from "react";
import { LocateFixed, MapPin, Search, X } from "lucide-react";
import { api } from "../../services/api";
import type { LocationResult } from "../../types";

/** Minimum trimmed query length required before triggering backend location search. */
const MIN_SEARCH_QUERY_LENGTH = 2;

/** Debounce interval in milliseconds for city search API requests. */
const SEARCH_DEBOUNCE_MS = 280;

/** Geolocation request timeout in milliseconds. */
const GEOLOCATION_TIMEOUT_MS = 8000;

/** Decimal precision retained when storing GPS coordinates. */
const STORED_COORDINATE_DECIMALS = 4;

/** Decimal precision displayed in city selection rows. */
const DISPLAY_COORDINATE_DECIMALS = 2;

/** Selector matching focusable interactive elements inside the modal dialog. */
const FOCUSABLE_SELECTOR =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Props accepted by the `LocationSearchModal` component.
 */
export interface LocationSearchModalProps {
  open: boolean;
  onClose: () => void;
  onSelectLocation: (loc: LocationResult) => void;
}

/**
 * Accessible modal dialog allowing users to search Indian cities, pick popular cities,
 * or resolve browser geolocation. Includes Escape-to-close, focus trapping, and focus restoration.
 *
 * @param props - Modal visibility state, close handler, and location selection callback.
 * @returns The modal dialog element when open, or `null` when closed.
 */
export function LocationSearchModal({
  open,
  onClose,
  onSelectLocation,
}: LocationSearchModalProps): ReactElement | null {
  const [query, setQuery] = useState<string>("");
  const [popular, setPopular] = useState<LocationResult[]>([]);
  const [results, setResults] = useState<LocationResult[]>([]);
  const [searching, setSearching] = useState<boolean>(false);
  const [geoError, setGeoError] = useState<string | null>(null);
  const [locating, setLocating] = useState<boolean>(false);

  const dialogRef = useRef<HTMLDivElement | null>(null);
  const searchInputRef = useRef<HTMLInputElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);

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
    if (trimmed.length < MIN_SEARCH_QUERY_LENGTH) {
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
    }, SEARCH_DEBOUNCE_MS);
    return (): void => window.clearTimeout(timer);
  }, [query, open]);

  useEffect(() => {
    if (!open) {
      if (previousFocusRef.current) {
        previousFocusRef.current.focus();
        previousFocusRef.current = null;
      }
      return undefined;
    }

    previousFocusRef.current =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    searchInputRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key === "Tab" && dialogRef.current) {
        const focusables = Array.from(
          dialogRef.current.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)
        );
        if (focusables.length === 0) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return (): void => {
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open, onClose]);

  if (!open) return null;

  /**
   * Requests browser GPS coordinates and updates the selected location on success.
   *
   * @returns Nothing.
   */
  const handleUseBrowserLocation = (): void => {
    if (!navigator.geolocation) {
      setGeoError(
        "Browser geolocation is not supported here. Please search and pick a city manually."
      );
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
          latitude: Number(pos.coords.latitude.toFixed(STORED_COORDINATE_DECIMALS)),
          longitude: Number(pos.coords.longitude.toFixed(STORED_COORDINATE_DECIMALS)),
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
      { timeout: GEOLOCATION_TIMEOUT_MS }
    );
  };

  const isSearchingMode = query.trim().length >= MIN_SEARCH_QUERY_LENGTH;
  const displayedList = isSearchingMode ? results : popular;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="location-modal-title"
      aria-describedby="location-modal-description"
      onClick={onClose}
    >
      <div
        ref={dialogRef}
        className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <div>
            <h2 id="location-modal-title" className="text-lg font-bold text-slate-900">
              Select Indian City or Location
            </h2>
            <p id="location-modal-description" className="text-xs text-slate-600">
              Search any city or use browser GPS for local air quality estimates.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            aria-label="Close location selector"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <div className="mt-4 flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
              aria-hidden="true"
            />
            <label htmlFor="city-search-input" className="sr-only">
              Search Indian city
            </label>
            <input
              ref={searchInputRef}
              id="city-search-input"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search city (e.g. Delhi, Jaipur, Patna, Pune)..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-500 focus:border-teal-600 focus:bg-white"
            />
          </div>
          <button
            type="button"
            onClick={handleUseBrowserLocation}
            disabled={locating}
            className="btn-secondary shrink-0"
            aria-label="Use my current browser GPS location"
          >
            <LocateFixed className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>{locating ? "Locating..." : "Use My Location"}</span>
          </button>
        </div>

        {geoError && (
          <p
            className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900"
            role="alert"
            aria-live="assertive"
          >
            {geoError}
          </p>
        )}

        <div className="mt-4">
          <p
            className="text-xs font-semibold uppercase tracking-wider text-slate-600"
            role="status"
            aria-live="polite"
          >
            {isSearchingMode
              ? searching
                ? "Searching..."
                : "Matching Locations"
              : "Popular Indian Cities"}
          </p>
          <ul
            className="mt-2 max-h-64 space-y-1 overflow-y-auto pr-1"
            aria-label="City search results"
          >
            {displayedList.length === 0 && !searching && (
              <li className="rounded-xl bg-slate-50 p-4 text-center text-sm text-slate-600">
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
                  aria-label={`Select ${loc.name}${loc.state ? `, ${loc.state}` : ""}, ${loc.country}`}
                >
                  <div className="flex items-center gap-2.5">
                    <MapPin className="h-4 w-4 text-teal-700" aria-hidden="true" />
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{loc.name}</p>
                      <p className="text-xs text-slate-600">
                        {[loc.state, loc.country].filter(Boolean).join(", ")}
                      </p>
                    </div>
                  </div>
                  <span className="font-mono text-xs text-slate-600" aria-hidden="true">
                    {loc.latitude.toFixed(DISPLAY_COORDINATE_DECIMALS)},{" "}
                    {loc.longitude.toFixed(DISPLAY_COORDINATE_DECIMALS)}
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
