"use client";

import { useQuery, useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, type ProductFilters, type RecommendationFilters } from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const productKeys = {
  all: ["products"] as const,
  list: (filters?: ProductFilters) => [...productKeys.all, "list", filters] as const,
  detail: (id: string) => [...productKeys.all, "detail", id] as const,
  recommendations: (filters?: RecommendationFilters) =>
    [...productKeys.all, "recommendations", filters] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useProducts(filters?: ProductFilters) {
  return useQuery({
    queryKey: productKeys.list(filters),
    queryFn: () => api.products.list(filters),
  });
}

export function useProduct(id: string | undefined) {
  return useQuery({
    queryKey: productKeys.detail(id ?? ""),
    queryFn: () => api.products.getDetail(id!),
    enabled: !!id,
  });
}

export function useProductRecommendations(filters?: RecommendationFilters) {
  return useQuery({
    queryKey: productKeys.recommendations(filters),
    queryFn: async () => {
      try {
        return await api.products.recommendations(filters);
      } catch (error) {
        if (error instanceof ApiError && error.status === 422) {
          return { recommendations: [], total: 0 };
        }
        throw error;
      }
    },
    staleTime: 5 * 60 * 1000,
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useApplyProduct() {
  return useMutation({
    mutationFn: (productId: string) => api.products.apply(productId),
    onSuccess: (data) => {
      try {
        const parsed = new URL(data.url);
        if (parsed.protocol !== "https:") {
          console.warn("[useApplyProduct] Blocked non-HTTPS URL:", data.url);
          return;
        }
        window.open(data.url, "_blank", "noopener,noreferrer");
      } catch {
        console.warn("[useApplyProduct] Invalid URL:", data.url);
      }
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Could not open application link";
      toast.error(msg);
    },
  });
}
