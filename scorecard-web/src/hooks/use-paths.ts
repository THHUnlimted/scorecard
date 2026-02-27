"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  api,
  ApiError,
  type PathGenerateRequest,
  type StepCompleteRequest,
  type StepFailRequest,
  type ContingencyRequest,
} from "@/lib/api-client";

// ─── Query keys ─────────────────────────────────────────────────

export const pathKeys = {
  all: ["paths"] as const,
  list: (status?: string, goalType?: string) =>
    [...pathKeys.all, "list", status, goalType] as const,
  detail: (id: string) => [...pathKeys.all, "detail", id] as const,
  steps: (id: string) => [...pathKeys.all, "steps", id] as const,
  progress: (id: string) => [...pathKeys.all, "progress", id] as const,
};

// ─── Queries ────────────────────────────────────────────────────

export function usePaths(status?: string, goalType?: string) {
  return useQuery({
    queryKey: pathKeys.list(status, goalType),
    queryFn: () => api.paths.list(status, goalType),
  });
}

export function usePathDetail(pathId: string | undefined) {
  return useQuery({
    queryKey: pathKeys.detail(pathId ?? ""),
    queryFn: () => api.paths.getDetail(pathId!),
    enabled: !!pathId,
  });
}

export function usePathSteps(pathId: string | undefined) {
  return useQuery({
    queryKey: pathKeys.steps(pathId ?? ""),
    queryFn: () => api.paths.getSteps(pathId!),
    enabled: !!pathId,
  });
}

export function usePathProgress(pathId: string | undefined) {
  return useQuery({
    queryKey: pathKeys.progress(pathId ?? ""),
    queryFn: () => api.paths.getProgress(pathId!),
    enabled: !!pathId,
  });
}

// ─── Mutations ──────────────────────────────────────────────────

export function useGeneratePath() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: PathGenerateRequest) => api.paths.generate(data),
    onSuccess: () => {
      toast.success("Path generated successfully");
      queryClient.invalidateQueries({ queryKey: pathKeys.all });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}

export function useStartStep(pathId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (stepId: string) => api.paths.startStep(pathId, stepId),
    onSuccess: () => {
      toast.success("Step started successfully");
      queryClient.invalidateQueries({ queryKey: pathKeys.steps(pathId) });
      queryClient.invalidateQueries({ queryKey: pathKeys.progress(pathId) });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}

export function useCompleteStep(pathId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ stepId, data }: { stepId: string; data?: StepCompleteRequest }) =>
      api.paths.completeStep(pathId, stepId, data),
    onSuccess: () => {
      toast.success("Step completed successfully");
      queryClient.invalidateQueries({ queryKey: pathKeys.steps(pathId) });
      queryClient.invalidateQueries({ queryKey: pathKeys.progress(pathId) });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}

export function useFailStep(pathId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ stepId, data }: { stepId: string; data?: StepFailRequest }) =>
      api.paths.failStep(pathId, stepId, data),
    onSuccess: () => {
      toast.success("Step marked as failed");
      queryClient.invalidateQueries({ queryKey: pathKeys.steps(pathId) });
      queryClient.invalidateQueries({ queryKey: pathKeys.progress(pathId) });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}

export function useApplyContingency(pathId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ stepId, data }: { stepId: string; data: ContingencyRequest }) =>
      api.paths.applyContingency(pathId, stepId, data),
    onSuccess: () => {
      toast.success("Contingency applied successfully");
      queryClient.invalidateQueries({ queryKey: pathKeys.steps(pathId) });
      queryClient.invalidateQueries({ queryKey: pathKeys.progress(pathId) });
    },
    onError: (error: Error) => {
      const msg = error instanceof ApiError ? error.message : "Something went wrong";
      toast.error(msg);
    },
  });
}
