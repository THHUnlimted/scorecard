"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type TransitionRequest,
  type PreFillRequest,
} from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const disputeKeys = {
  all: ["disputes"] as const,
  list: (userId: string) => [...disputeKeys.all, "list", userId] as const,
  state: (instanceId: string) => [...disputeKeys.all, "state", instanceId] as const,
  history: (instanceId: string) => [...disputeKeys.all, "history", instanceId] as const,
};

export const letterKeys = {
  all: ["letters"] as const,
  detail: (letterId: string) => [...letterKeys.all, letterId] as const,
  versions: (instanceId: string) => [...letterKeys.all, "versions", instanceId] as const,
};

export const gapKeys = {
  all: ["gaps"] as const,
  list: (userId: string, status?: string) => [...gapKeys.all, "list", userId, status] as const,
  detail: (gapId: string) => [...gapKeys.all, gapId] as const,
};

// ─── Dispute queries ────────────────────────────────────────────

export function useDisputeList(userId: string | undefined) {
  return useQuery({
    queryKey: disputeKeys.list(userId ?? ""),
    queryFn: () => api.disputes.list(userId!),
    enabled: !!userId,
  });
}

export function useDisputeState(instanceId: string | undefined) {
  return useQuery({
    queryKey: disputeKeys.state(instanceId ?? ""),
    queryFn: () => api.disputes.getState(instanceId!),
    enabled: !!instanceId,
  });
}

export function useDisputeHistory(instanceId: string | undefined) {
  return useQuery({
    queryKey: disputeKeys.history(instanceId ?? ""),
    queryFn: () => api.disputes.getHistory(instanceId!),
    enabled: !!instanceId,
  });
}

// ─── Dispute mutations ──────────────────────────────────────────

export function useTransitionMutation(instanceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: TransitionRequest) =>
      api.disputes.transition(instanceId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: disputeKeys.state(instanceId) });
      queryClient.invalidateQueries({ queryKey: disputeKeys.history(instanceId) });
      queryClient.invalidateQueries({ queryKey: disputeKeys.all });
    },
  });
}

// ─── Letter queries ─────────────────────────────────────────────

export function useLetterDetail(letterId: string | undefined) {
  return useQuery({
    queryKey: letterKeys.detail(letterId ?? ""),
    queryFn: () => api.letters.getDetail(letterId!),
    enabled: !!letterId,
  });
}

export function useLetterVersions(instanceId: string | undefined) {
  return useQuery({
    queryKey: letterKeys.versions(instanceId ?? ""),
    queryFn: () => api.letters.listVersions(instanceId!),
    enabled: !!instanceId,
  });
}

// ─── Gap queries ────────────────────────────────────────────────

export function useGapList(userId: string | undefined, status?: string) {
  return useQuery({
    queryKey: gapKeys.list(userId ?? "", status),
    queryFn: () => api.gaps.list(userId!, status),
    enabled: !!userId,
  });
}

export function useGapDetail(gapId: string | undefined) {
  return useQuery({
    queryKey: gapKeys.detail(gapId ?? ""),
    queryFn: () => api.gaps.getDetail(gapId!),
    enabled: !!gapId,
  });
}

// ─── Gap mutations ──────────────────────────────────────────────

export function usePrefillMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: PreFillRequest) => api.gaps.prefill(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: gapKeys.all });
      queryClient.invalidateQueries({ queryKey: disputeKeys.all });
    },
  });
}

export function useDismissGapMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ gapId, userId }: { gapId: string; userId: string }) =>
      api.gaps.dismiss(gapId, userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: gapKeys.all });
    },
  });
}
