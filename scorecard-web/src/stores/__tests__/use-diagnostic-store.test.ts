import { describe, it, expect, beforeEach } from "vitest";
import { useDiagnosticStore } from "../use-diagnostic-store";

describe("useDiagnosticStore", () => {
  beforeEach(() => {
    // Reset store state between tests
    useDiagnosticStore.setState({
      selectedFactor: null,
      lastRefreshAt: null,
    });
  });

  it("has initial null state", () => {
    const state = useDiagnosticStore.getState();
    expect(state.selectedFactor).toBeNull();
    expect(state.lastRefreshAt).toBeNull();
  });

  it("sets and reads selectedFactor", () => {
    useDiagnosticStore.getState().setSelectedFactor("credit_utilization");
    expect(useDiagnosticStore.getState().selectedFactor).toBe("credit_utilization");

    useDiagnosticStore.getState().setSelectedFactor(null);
    expect(useDiagnosticStore.getState().selectedFactor).toBeNull();
  });

  it("sets and reads lastRefreshAt", () => {
    const timestamp = "2025-12-01T10:00:00Z";
    useDiagnosticStore.getState().setLastRefreshAt(timestamp);
    expect(useDiagnosticStore.getState().lastRefreshAt).toBe(timestamp);

    useDiagnosticStore.getState().setLastRefreshAt(null);
    expect(useDiagnosticStore.getState().lastRefreshAt).toBeNull();
  });
});
