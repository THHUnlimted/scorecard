"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type NotificationFilters,
  type NotificationPreferencesUpdateRequest,
  type NotificationPreferenceResponse,
} from "@/lib/api-client";
import { toast } from "sonner";

// ─── Query keys ─────────────────────────────────────────────────

export const notificationKeys = {
  all: ["notifications"] as const,
  list: (filters?: NotificationFilters) =>
    [...notificationKeys.all, "list", filters] as const,
  unreadCount: () => [...notificationKeys.all, "unreadCount"] as const,
  preferences: () => [...notificationKeys.all, "preferences"] as const,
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
    staleTime: 30 * 1000,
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

// ─── Preferences ─────────────────────────────────────────────────

export function useNotificationPreferences() {
  return useQuery({
    queryKey: notificationKeys.preferences(),
    queryFn: () => api.notifications.getPreferences(),
  });
}

export function useUpdatePreferences() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: NotificationPreferencesUpdateRequest) =>
      api.notifications.updatePreferences(data),
    onMutate: async (data) => {
      await queryClient.cancelQueries({
        queryKey: notificationKeys.preferences(),
      });
      const previous = queryClient.getQueryData<NotificationPreferenceResponse[]>(
        notificationKeys.preferences()
      );
      queryClient.setQueryData<NotificationPreferenceResponse[]>(
        notificationKeys.preferences(),
        data.preferences
      );
      return { previous };
    },
    onError: (_err, _data, context) => {
      if (context?.previous) {
        queryClient.setQueryData(
          notificationKeys.preferences(),
          context.previous
        );
      }
      toast.error("Failed to update preferences");
    },
    onSuccess: () => {
      toast.success("Preferences updated");
    },
    onSettled: () => {
      queryClient.invalidateQueries({
        queryKey: notificationKeys.preferences(),
      });
    },
  });
}
