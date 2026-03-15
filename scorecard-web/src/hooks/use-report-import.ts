"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api-client";
import { accountKeys } from "@/hooks/use-accounts";
import { scoreKeys } from "@/hooks/use-scores";
import { diagnosticKeys } from "@/hooks/use-diagnostic";
import { productKeys } from "@/hooks/use-products";

// ─── Query keys ─────────────────────────────────────────────────

export const reportImportKeys = {
  all: ["reportImports"] as const,
  list: () => [...reportImportKeys.all, "list"] as const,
  detail: (id: string) => [...reportImportKeys.all, "detail", id] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useReportImports() {
  return useQuery({
    queryKey: reportImportKeys.list(),
    queryFn: () => api.reports.list(),
  });
}

export function useReportImport(id: string | undefined) {
  return useQuery({
    queryKey: reportImportKeys.detail(id ?? ""),
    queryFn: () => api.reports.getDetail(id!),
    enabled: !!id,
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useUploadReport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => api.reports.upload(file),
    onSuccess: (data) => {
      // Invalidate all data that may have changed from the import
      queryClient.invalidateQueries({ queryKey: reportImportKeys.all });
      queryClient.invalidateQueries({ queryKey: accountKeys.all });
      queryClient.invalidateQueries({ queryKey: scoreKeys.all });
      queryClient.invalidateQueries({ queryKey: diagnosticKeys.all });
      queryClient.invalidateQueries({ queryKey: productKeys.recommendations() });

      const parts: string[] = [];
      if (data.accounts_created > 0) parts.push(`${data.accounts_created} new account${data.accounts_created > 1 ? "s" : ""}`);
      if (data.accounts_updated > 0) parts.push(`${data.accounts_updated} updated`);
      if (data.scores_created > 0) parts.push(`${data.scores_created} score${data.scores_created > 1 ? "s" : ""}`);

      const summary = parts.length > 0 ? parts.join(", ") : "No new data found";
      toast.success(`Report imported: ${summary}`);
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Could not upload report";
      toast.error(msg);
    },
  });
}
