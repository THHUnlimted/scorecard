import { create } from "zustand";

interface DiagnosticStore {
  selectedFactor: string | null;
  lastRefreshAt: string | null;
  setSelectedFactor: (factor: string | null) => void;
  setLastRefreshAt: (timestamp: string | null) => void;
}

export const useDiagnosticStore = create<DiagnosticStore>()((set) => ({
  selectedFactor: null,
  lastRefreshAt: null,
  setSelectedFactor: (factor) => set({ selectedFactor: factor }),
  setLastRefreshAt: (timestamp) => set({ lastRefreshAt: timestamp }),
}));
