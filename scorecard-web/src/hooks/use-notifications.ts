"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, type NotificationFilters } from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const notificationKeys = {
  all: ["notifications"] as const,
  list: (filters?: NotificationFilters) =>
    [...notificationKeys.all, "list", filters] as const,
  unreadCount: () => [...notificationKeys.all, "unreadCount"] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useNotifications(filters?: NotificationFilters) {
  return useQuery({
    queryKey: notificationKeys.list(filters),
    queryFn: () => api.notifications.list(filters),
  });
}

export function useUnreadCount() {
  return useQuery({
    queryKey: notificationKeys.unreadCount(),
    queryFn: () => api.notifications.unreadCount(),
    refetchOnWindowFocus: true,
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useMarkRead() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.notifications.markRead(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: notificationKeys.unreadCount() });
      queryClient.invalidateQueries({ queryKey: notificationKeys.list() });
    },
  });
}
