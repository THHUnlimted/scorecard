import { render, type RenderOptions } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactElement, ReactNode } from "react";
import { vi } from "vitest";

function createTestQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

function Providers({ children }: { children: ReactNode }) {
  const queryClient = createTestQueryClient();
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

export function renderWithProviders(
  ui: ReactElement,
  options?: Omit<RenderOptions, "wrapper">
) {
  return render(ui, { wrapper: Providers, ...options });
}

export function mockQueryResult<T>(data: T, isLoading = false) {
  return {
    data,
    isLoading,
    isError: false,
    error: null,
    isFetching: false,
    isSuccess: !isLoading && data !== undefined,
    isPending: isLoading,
    refetch: vi.fn(),
    status: isLoading ? "pending" : "success",
  } as unknown;
}

export { render } from "@testing-library/react";
export { default as userEvent } from "@testing-library/user-event";
