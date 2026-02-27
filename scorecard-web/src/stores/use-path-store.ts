import { create } from "zustand";

interface PathStore {
  activePathId: string | null;
  setActivePathId: (id: string | null) => void;
}

export const usePathStore = create<PathStore>((set) => ({
  activePathId: null,
  setActivePathId: (id) => set({ activePathId: id }),
}));
