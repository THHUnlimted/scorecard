"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, type AccountCreate, type AccountUpdate } from "@/lib/api-client";
import { scoreKeys } from "@/hooks/use-scores";
import { diagnosticKeys } from "@/hooks/use-diagnostic";

// ─── Query keys ─────────────────────────────────────────────────

export const accountKeys = {
  all: ["accounts"] as const,
  list: () => [...accountKeys.all, "list"] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useAccounts() {
  return useQuery({
    queryKey: accountKeys.list(),
    queryFn: () => api.accounts.list(),
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useCreateAccount() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: AccountCreate) => api.accounts.create(data),
    onSuccess: () => {
      toast.success("Account added successfully");
      queryClient.invalidateQueries({ queryKey: accountKeys.all });
      queryClient.invalidateQueries({ queryKey: scoreKeys.all });
      queryClient.invalidateQueries({ queryKey: diagnosticKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}

export function useUpdateAccount(accountId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: AccountUpdate) => api.accounts.update(accountId, data),
    onSuccess: () => {
      toast.success("Account updated successfully");
      queryClient.invalidateQueries({ queryKey: accountKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
