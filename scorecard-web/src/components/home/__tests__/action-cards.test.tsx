import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { ActionCards } from "../action-cards";
import { toast } from "sonner";

vi.mock("sonner", () => ({
  toast: vi.fn(),
}));

const pushMock = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

describe("ActionCards", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders all 4 cards with data", () => {
    renderWithProviders(
      <ActionCards
        topStepDescription="Pay down Chase card balance"
        pathProgress={{ completed: 3, total: 5 }}
        worstFactor="credit_utilization"
        criticalFactorCount={2}
        isLoading={false}
      />
    );

    expect(screen.getByText("POTENTIAL SCORE BOOST")).toBeInTheDocument();
    expect(screen.getByText("Pay down Chase card balance")).toBeInTheDocument();
    expect(screen.getByText("3/5 actions")).toBeInTheDocument();
    expect(screen.getByText("RISK REDUCTION")).toBeInTheDocument();
    expect(screen.getByText(/Credit Utilization/)).toBeInTheDocument();
    expect(screen.getByText("IDENTITY PROTECTION")).toBeInTheDocument();
    expect(screen.getByText("UPCOMING PAYMENT")).toBeInTheDocument();
  });

  it("shows loading skeletons when isLoading", () => {
    const { container } = renderWithProviders(
      <ActionCards
        topStepDescription={null}
        pathProgress={null}
        worstFactor={null}
        criticalFactorCount={0}
        isLoading={true}
      />
    );

    const skeletons = container.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBe(2);
  });

  it("navigates to paths on score boost click", async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <ActionCards
        topStepDescription={null}
        pathProgress={null}
        worstFactor={null}
        criticalFactorCount={0}
        isLoading={false}
      />
    );

    const boostCard = screen.getByText("POTENTIAL SCORE BOOST").closest("[role='button']")!;
    await user.click(boostCard);
    expect(pushMock).toHaveBeenCalledWith("/credit-builder/paths");
  });

  it("shows toast on identity protection click", async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <ActionCards
        topStepDescription={null}
        pathProgress={null}
        worstFactor={null}
        criticalFactorCount={0}
        isLoading={false}
      />
    );

    const identityCard = screen.getByText("IDENTITY PROTECTION").closest("[role='button']")!;
    await user.click(identityCard);
    expect(toast).toHaveBeenCalledWith("Coming in Scorecard Premium");
  });

  it("handles null data gracefully", () => {
    renderWithProviders(
      <ActionCards
        topStepDescription={null}
        pathProgress={null}
        worstFactor={null}
        criticalFactorCount={0}
        isLoading={false}
      />
    );

    expect(screen.getByText("Start a credit improvement path to boost your score.")).toBeInTheDocument();
    expect(screen.getByText("Review your credit factors to reduce risk")).toBeInTheDocument();
  });
});
