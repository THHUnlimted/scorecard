import { create } from "zustand";

interface SimulationStore {
  selectedAction: string | null;
  selectedAccounts: string[];
  setAction: (action: string | null) => void;
  setAccounts: (accounts: string[]) => void;
  reset: () => void;
}

export const useSimulationStore = create<SimulationStore>((set) => ({
  selectedAction: null,
  selectedAccounts: [],
  setAction: (action) => set({ selectedAction: action }),
  setAccounts: (accounts) => set({ selectedAccounts: accounts }),
  reset: () => set({ selectedAction: null, selectedAccounts: [] }),
}));
