"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api-client";
import { pathKeys } from "./use-paths";

// ─── Query keys ─────────────────────────────────────────────────

export const recalculationKeys = {
  all: ["recalculations"] as const,
  list: (triggerType?: string, status?: string) =>
    [...recalculationKeys.all, "list", triggerType, status] as const,
  detail: (id: string) => [...recalculationKeys.all, "detail", id] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useRecalculations(triggerType?: string, status?: string) {
  return useQuery({
    queryKey: recalculationKeys.list(triggerType, status),
    queryFn: () => api.recalculations.list(triggerType, status),
  });
}

export function useRecalculationDetail(id: string | undefined) {
  return useQuery({
    queryKey: recalculationKeys.detail(id ?? ""),
    queryFn: () => api.recalculations.getDetail(id!),
    enabled: !!id,
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useManualRecalculate() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.recalculations.trigger(),
    onSuccess: () => {
      toast.success("Recalculation triggered successfully");
      queryClient.invalidateQueries({ queryKey: recalculationKeys.all });
      queryClient.invalidateQueries({ queryKey: pathKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
