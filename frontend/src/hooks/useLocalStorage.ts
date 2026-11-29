import { useEffect, useState, type Dispatch, type SetStateAction } from "react";

/**
 * Synchronizes a React state value with `window.localStorage`, falling back
 * gracefully when storage is unavailable or contains malformed JSON.
 *
 * @typeParam T - Serializable value type stored under `key`.
 * @param key - LocalStorage key name.
 * @param initialValue - Fallback value used when no valid stored entry exists.
 * @returns A tuple containing the current state value and its React state setter.
 */
export function useLocalStorage<T>(
  key: string,
  initialValue: T
): [T, Dispatch<SetStateAction<T>>] {
  const [stored, setStored] = useState<T>(() => {
    try {
      const raw = window.localStorage.getItem(key);
      return raw ? (JSON.parse(raw) as T) : initialValue;
    } catch {
      return initialValue;
    }
  });

  useEffect(() => {
    try {
      window.localStorage.setItem(key, JSON.stringify(stored));
    } catch {
      // Ignore storage quota or private-mode restrictions
    }
  }, [key, stored]);

  return [stored, setStored];
}
