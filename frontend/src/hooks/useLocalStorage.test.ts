import { act, renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useLocalStorage } from "./useLocalStorage";

function createMemoryStorage(): Storage {
  let store: Record<string, string> = {};
  return {
    get length() {
      return Object.keys(store).length;
    },
    clear() {
      store = {};
    },
    getItem(key: string) {
      return Object.prototype.hasOwnProperty.call(store, key) ? store[key] : null;
    },
    key(index: number) {
      return Object.keys(store)[index] ?? null;
    },
    removeItem(key: string) {
      delete store[key];
    },
    setItem(key: string, value: string) {
      store[key] = String(value);
    },
  };
}

describe("useLocalStorage", () => {
  beforeEach(() => {
    Object.defineProperty(window, "localStorage", {
      value: createMemoryStorage(),
      configurable: true,
      writable: true,
    });
  });

  it("returns initialValue when key is absent and persists updates", () => {
    const { result } = renderHook(() => useLocalStorage("hawasaathi_city", { name: "Delhi" }));
    expect(result.current[0]).toEqual({ name: "Delhi" });

    act(() => {
      result.current[1]({ name: "Pune" });
    });

    expect(result.current[0]).toEqual({ name: "Pune" });
    expect(JSON.parse(window.localStorage.getItem("hawasaathi_city") || "{}")).toEqual({
      name: "Pune",
    });
  });

  it("retrieves previously stored JSON values and supports functional updates", () => {
    window.localStorage.setItem("hawasaathi_count", JSON.stringify(3));

    const { result } = renderHook(() => useLocalStorage("hawasaathi_count", 0));
    expect(result.current[0]).toBe(3);

    act(() => {
      result.current[1]((prev) => prev + 2);
    });

    expect(result.current[0]).toBe(5);
    expect(window.localStorage.getItem("hawasaathi_count")).toBe("5");
  });

  it("falls back to initialValue when stored value is invalid JSON", () => {
    window.localStorage.setItem("hawasaathi_broken", "{not-valid-json");

    const { result } = renderHook(() => useLocalStorage("hawasaathi_broken", ["fallback"]));
    expect(result.current[0]).toEqual(["fallback"]);
  });

  it("handles localStorage write errors gracefully", () => {
    vi.spyOn(window.localStorage, "setItem").mockImplementation(() => {
      throw new Error("QuotaExceededError");
    });

    const { result } = renderHook(() => useLocalStorage("hawasaathi_quota", "init"));
    act(() => {
      result.current[1]("updated");
    });

    expect(result.current[0]).toBe("updated");
  });
});
