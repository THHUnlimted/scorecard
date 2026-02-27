import { create } from "zustand";
import { persist } from "zustand/middleware";

interface PathStore {
  activePathId: string | null;
  setActivePathId: (id: string | null) => void;
}

export const usePathStore = create<PathStore>()(
  persist(
    (set) => ({
      activePathId: null,
      setActivePathId: (id) => set({ activePathId: id }),
    }),
    { name: "scorecard-active-path" }
  )
);
