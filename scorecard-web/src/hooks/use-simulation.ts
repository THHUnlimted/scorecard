"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, type SimulationRequest } from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const simulationKeys = {
  all: ["simulation"] as const,
  history: () => [...simulationKeys.all, "history"] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useSimulationHistory() {
  return useQuery({
    queryKey: simulationKeys.history(),
    queryFn: () => api.simulation.history(),
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useRunSimulation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: SimulationRequest) => api.simulation.estimate(data),
    onSuccess: () => {
      toast.success("Simulation completed");
      queryClient.invalidateQueries({ queryKey: simulationKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
