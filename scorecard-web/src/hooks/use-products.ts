"use client";

import { useQuery } from "@tanstack/react-query";
import { api, type ProductFilters } from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const productKeys = {
  all: ["products"] as const,
  list: (filters?: ProductFilters) => [...productKeys.all, "list", filters] as const,
  detail: (id: string) => [...productKeys.all, "detail", id] as const,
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
