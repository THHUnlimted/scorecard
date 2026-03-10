import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { OutcomeSheet } from "../outcome-sheet";

const mockMutate = vi.fn();
vi.mock("@/hooks/use-outcomes", () => ({
  useReportOutcome: () => ({
    mutate: mockMutate,
    isPending: false,
  }),
}));

const defaultProps = {
  productId: "prod-1",
  productName: "Chase Sapphire Preferred",
  isOpen: true,
  onClose: vi.fn(),
};

describe("OutcomeSheet", () => {
  it("renders nothing when closed", () => {
    const { container } = renderWithProviders(
      <OutcomeSheet {...defaultProps} isOpen={false} />
    );
    expect(container.innerHTML).toBe("");
  });

  it("renders heading and product name when open", () => {
    renderWithProviders(<OutcomeSheet {...defaultProps} />);
    expect(screen.getByText("How did your application go?")).toBeInTheDocument();
    expect(screen.getByText("Chase Sapphire Preferred")).toBeInTheDocument();
  });

  it("shows three outcome buttons", () => {
    renderWithProviders(<OutcomeSheet {...defaultProps} />);
    expect(screen.getByText("Approved")).toBeInTheDocument();
    expect(screen.getByText("Denied")).toBeInTheDocument();
    expect(screen.getByText("Pending")).toBeInTheDocument();
  });

  it("shows credit line input when Approved is selected", async () => {
    const user = userEvent.setup();
    renderWithProviders(<OutcomeSheet {...defaultProps} />);
    await user.click(screen.getByText("Approved"));
    expect(screen.getByLabelText(/credit line/i)).toBeInTheDocument();
  });

  it("shows denial reason input when Denied is selected", async () => {
    const user = userEvent.setup();
    renderWithProviders(<OutcomeSheet {...defaultProps} />);
    await user.click(screen.getByText("Denied"));
    expect(screen.getByLabelText(/denial reason/i)).toBeInTheDocument();
  });

  it("calls onClose when Skip is clicked", async () => {
    const onClose = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(<OutcomeSheet {...defaultProps} onClose={onClose} />);
    await user.click(screen.getByText("Skip for now"));
    expect(onClose).toHaveBeenCalled();
  });
});
