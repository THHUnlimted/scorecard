import { describe, it, expect, vi } from "vitest";
import { outcomeKeys } from "../use-outcomes";

// Mock dependencies
vi.mock("@/lib/api-client", () => ({
  api: {
    outcomes: {
      create: vi.fn(),
      list: vi.fn(),
      get: vi.fn(),
      update: vi.fn(),
    },
  },
  ApiError: class ApiError extends Error {
    status: number;
    constructor(status: number, body: { message: string }) {
      super(body.message);
      this.status = status;
    }
  },
}));

vi.mock("@/hooks/use-products", () => ({
  productKeys: {
    all: ["products"] as const,
    recommendations: (filters?: unknown) => ["products", "recommendations", filters] as const,
  },
}));

describe("outcomeKeys", () => {
  it("creates 'all' key", () => {
    expect(outcomeKeys.all).toEqual(["outcomes"]);
  });

  it("creates 'list' key without page", () => {
    expect(outcomeKeys.list()).toEqual(["outcomes", "list", undefined]);
  });

  it("creates 'list' key with page", () => {
    expect(outcomeKeys.list(2)).toEqual(["outcomes", "list", 2]);
  });

  it("creates 'detail' key", () => {
    expect(outcomeKeys.detail("abc")).toEqual(["outcomes", "detail", "abc"]);
  });

  it("list key varies by page", () => {
    expect(outcomeKeys.list(1)).not.toEqual(outcomeKeys.list(2));
  });

  it("all key is prefix of list key", () => {
    const listKey = outcomeKeys.list();
    expect(listKey.slice(0, outcomeKeys.all.length)).toEqual(outcomeKeys.all);
  });
});
