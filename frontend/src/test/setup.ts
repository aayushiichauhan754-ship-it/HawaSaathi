import "@testing-library/jest-dom";

/**
 * Lightweight ResizeObserver polyfill for JSDOM test environments rendering Recharts.
 */
class ResizeObserverMock {
  /**
   * Starts observing resize changes on a target element (no-op in tests).
   *
   * @returns Nothing.
   */
  public observe(): void {
    // No-op in JSDOM environment
  }

  /**
   * Stops observing resize changes on a target element (no-op in tests).
   *
   * @returns Nothing.
   */
  public unobserve(): void {
    // No-op in JSDOM environment
  }

  /**
   * Disconnects all observed targets (no-op in tests).
   *
   * @returns Nothing.
   */
  public disconnect(): void {
    // No-op in JSDOM environment
  }
}

if (typeof window !== "undefined" && !window.ResizeObserver) {
  window.ResizeObserver = ResizeObserverMock;
}
