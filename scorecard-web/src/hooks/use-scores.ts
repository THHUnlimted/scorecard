"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, type ScoreCreate } from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const scoreKeys = {
  all: ["scores"] as const,
  list: () => [...scoreKeys.all, "list"] as const,
  latest: () => [...scoreKeys.all, "latest"] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useScores() {
  return useQuery({
    queryKey: scoreKeys.list(),
    queryFn: () => api.scores.list(),
  });
}

export function useLatestScores() {
  return useQuery({
    queryKey: scoreKeys.latest(),
    queryFn: () => api.scores.latest(),
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useCreateScore() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ScoreCreate) => api.scores.create(data),
    onSuccess: () => {
      toast.success("Score recorded successfully");
      queryClient.invalidateQueries({ queryKey: scoreKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
