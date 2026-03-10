"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, type OutcomeCreateRequest, type OutcomeUpdateRequest } from "@/lib/api-client";
import { productKeys } from "@/hooks/use-products";

// ─── Query keys ─────────────────────────────────────────────────

export const outcomeKeys = {
  all: ["outcomes"] as const,
  list: (page?: number) => [...outcomeKeys.all, "list", page] as const,
  detail: (id: string) => [...outcomeKeys.all, "detail", id] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useOutcomes(page?: number, perPage = 20) {
  const offset = page ? (page - 1) * perPage : undefined;
  const limit = page ? perPage : undefined;
  return useQuery({
    queryKey: outcomeKeys.list(page),
    queryFn: () => api.outcomes.list(limit, offset),
  });
}

export function useOutcome(id: string | undefined) {
  return useQuery({
    queryKey: outcomeKeys.detail(id ?? ""),
    queryFn: () => api.outcomes.get(id!),
    enabled: !!id,
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useReportOutcome() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: OutcomeCreateRequest) => api.outcomes.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: outcomeKeys.all });
      queryClient.invalidateQueries({ queryKey: productKeys.recommendations() });
      toast.success("Outcome reported");
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Could not report outcome";
      toast.error(msg);
    },
  });
}

export function useUpdateOutcome() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: OutcomeUpdateRequest }) =>
      api.outcomes.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: outcomeKeys.all });
      toast.success("Outcome updated");
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Could not update outcome";
      toast.error(msg);
    },
  });
}
