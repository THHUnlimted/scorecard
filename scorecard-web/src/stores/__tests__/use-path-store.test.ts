import { describe, it, expect, beforeEach, beforeAll, vi } from "vitest";
import type { StoreApi, UseBoundStore } from "zustand";

// Mock localStorage before importing the store
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: vi.fn((key: string) => store[key] ?? null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value; }),
    removeItem: vi.fn((key: string) => { delete store[key]; }),
    clear: vi.fn(() => { store = {}; }),
    get length() { return Object.keys(store).length; },
    key: vi.fn((index: number) => Object.keys(store)[index] ?? null),
  };
})();

Object.defineProperty(globalThis, "localStorage", { value: localStorageMock, writable: true });

interface PathStore {
  activePathId: string | null;
  setActivePathId: (id: string | null) => void;
}

let usePathStore: UseBoundStore<StoreApi<PathStore>>;

beforeAll(async () => {
  const mod = await import("../use-path-store");
  usePathStore = mod.usePathStore;
});

beforeEach(() => {
  usePathStore.setState({ activePathId: null });
  localStorageMock.clear();
});

describe("usePathStore", () => {
  it("starts with null activePathId", () => {
    expect(usePathStore.getState().activePathId).toBeNull();
  });

  it("sets activePathId", () => {
    usePathStore.getState().setActivePathId("path-123");
    expect(usePathStore.getState().activePathId).toBe("path-123");
  });

  it("clears activePathId", () => {
    usePathStore.getState().setActivePathId("path-123");
    usePathStore.getState().setActivePathId(null);
    expect(usePathStore.getState().activePathId).toBeNull();
  });

  it("persists to localStorage with correct key", () => {
    usePathStore.getState().setActivePathId("path-456");
    expect(localStorageMock.setItem).toHaveBeenCalledWith(
      "scorecard-active-path",
      expect.stringContaining("path-456")
    );
  });
});
