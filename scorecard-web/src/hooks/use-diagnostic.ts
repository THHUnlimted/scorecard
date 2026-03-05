"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api-client";
import { MOCK_DIAGNOSTIC_REPORT } from "@/lib/diagnostic-data.mock";

// ─── Query keys ─────────────────────────────────────────────────

export const diagnosticKeys = {
  all: ["diagnostic"] as const,
  report: () => [...diagnosticKeys.all, "report"] as const,
  history: (page: number) => [...diagnosticKeys.all, "history", page] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useDiagnostic() {
  return useQuery({
    queryKey: diagnosticKeys.report(),
    queryFn: async () => {
      try {
        return await api.diagnostic.get();
      } catch (error) {
        // 422 = no data yet → return mock data
        if (error instanceof ApiError && error.status === 422) {
          return MOCK_DIAGNOSTIC_REPORT;
        }
        throw error;
      }
    },
    staleTime: 5 * 60 * 1000,
  });
}

export function useDiagnosticHistory(page: number = 0) {
  return useQuery({
    queryKey: diagnosticKeys.history(page),
    queryFn: () => api.diagnostic.history(10, page * 10),
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useDiagnosticRefresh() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.diagnostic.refresh(),
    onSuccess: () => {
      toast.success("Diagnostic report refreshed");
      queryClient.invalidateQueries({ queryKey: diagnosticKeys.all });
    },
    onError: (error: Error) => {
      if (error instanceof ApiError && error.errorCode === "REFRESH_RATE_LIMITED") {
        toast.error("Please wait before refreshing again");
        return;
      }
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
