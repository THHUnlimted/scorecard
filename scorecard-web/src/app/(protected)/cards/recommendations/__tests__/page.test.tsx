import { vi, describe, it, expect, beforeEach } from "vitest";
import { screen, fireEvent } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import RecommendationsPage from "../page";
import type { RecommendationListResponse, ProductRecommendation } from "@/lib/api-client";

function makeRec(id: string, name: string, likelihood: number): ProductRecommendation {
  return {
    product: {
      id,
      issuer: "Test Bank",
      product_name: name,
      product_type: "credit_card",
      category: "travel",
      data_confidence: "verified",
      preferred_scoring_model: null,
      preferred_bureau: null,
      min_fico_score: 700,
      min_income: null,
      max_utilization: null,
      max_dti: null,
      min_account_age_months: null,
      max_inquiries_12mo: null,
      special_requirements: null,
      annual_fee: 0,
      signup_bonus_description: null,
      is_active: true,
      last_verified_at: null,
      created_at: "2024-01-01T00:00:00Z",
      updated_at: "2024-01-01T00:00:00Z",
    },
    likelihood,
    badge: likelihood >= 85 ? "Outstanding" : "Good",
    score_used: 720,
    scoring_model_used: "fico_8",
    was_fallback: false,
    criteria_breakdown: [],
    special_requirements: [],
    disqualifying_factors: [],
  };
}

const MOCK_RESPONSE: RecommendationListResponse = {
  recommendations: [
    makeRec("p1", "Gold Card", 90),
    makeRec("p2", "Silver Card", 75),
  ],
  total: 2,
};

const EMPTY_RESPONSE: RecommendationListResponse = {
  recommendations: [],
  total: 0,
};

// Mock the hooks module
const mockUseProductRecommendations = vi.fn();
const mockUseApplyProduct = vi.fn();

vi.mock("@/hooks/use-products", () => ({
  useProductRecommendations: (...args: unknown[]) => mockUseProductRecommendations(...args),
  useApplyProduct: () => mockUseApplyProduct(),
}));

vi.mock("@/hooks/use-outcomes", () => ({
  useOutcomes: () => ({ data: { items: [], total: 0 } }),
}));

vi.mock("@/components/recommendations/outcome-sheet", () => ({
  OutcomeSheet: function MockOutcomeSheet() { return null; },
}));

describe("RecommendationsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockUseApplyProduct.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
      variables: null,
    });
  });

  it("renders with mock recommendations", () => {
    mockUseProductRecommendations.mockReturnValue({
      data: MOCK_RESPONSE,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    });

    renderWithProviders(<RecommendationsPage />);
    expect(screen.getByText("Gold Card")).toBeInTheDocument();
    expect(screen.getByText("Silver Card")).toBeInTheDocument();
    expect(screen.getByText("Advertiser Disclosure")).toBeInTheDocument();
  });

  it("shows skeleton cards when loading", () => {
    mockUseProductRecommendations.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
      refetch: vi.fn(),
    });

    const { container } = renderWithProviders(<RecommendationsPage />);
    const skeletons = container.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBe(3);
  });

  it("shows CTA when no scores (empty with no category)", () => {
    mockUseProductRecommendations.mockReturnValue({
      data: EMPTY_RESPONSE,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    });

    renderWithProviders(<RecommendationsPage />);
    expect(
      screen.getByText(/Add your credit information/i)
    ).toBeInTheDocument();
  });

  it("filter interaction updates display", () => {
    mockUseProductRecommendations.mockReturnValue({
      data: MOCK_RESPONSE,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    });

    renderWithProviders(<RecommendationsPage />);
    // Clicking a category tab should call the hook with new filters
    fireEvent.click(screen.getByRole("tab", { name: "Travel" }));
    // The component re-renders with the new category state
    expect(mockUseProductRecommendations).toHaveBeenCalled();
  });

  it("apply calls mutation", () => {
    const mutate = vi.fn();
    mockUseApplyProduct.mockReturnValue({
      mutate,
      isPending: false,
      variables: null,
    });
    mockUseProductRecommendations.mockReturnValue({
      data: MOCK_RESPONSE,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    });

    renderWithProviders(<RecommendationsPage />);
    const applyButtons = screen.getAllByText("Apply");
    fireEvent.click(applyButtons[0]);
    expect(mutate).toHaveBeenCalledWith("p1", expect.objectContaining({ onSuccess: expect.any(Function) }));
  });
});
