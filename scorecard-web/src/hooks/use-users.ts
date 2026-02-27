"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, type UserProfileCreate } from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const userKeys = {
  all: ["users"] as const,
  profile: () => [...userKeys.all, "profile"] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function useUserProfile() {
  return useQuery({
    queryKey: userKeys.profile(),
    queryFn: () => api.users.getProfile(),
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useCreateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: UserProfileCreate) => api.users.createProfile(data),
    onSuccess: () => {
      toast.success("Profile saved successfully");
      queryClient.invalidateQueries({ queryKey: userKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
