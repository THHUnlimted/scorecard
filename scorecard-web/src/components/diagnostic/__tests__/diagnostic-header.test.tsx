import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DiagnosticHeader } from "../diagnostic-header";

describe("DiagnosticHeader", () => {
  const defaultProps = {
    currentScore: 680,
    scorePotential: 95,
    generatedAt: "2025-12-01T10:00:00Z",
    expiresAt: "2025-12-08T10:00:00Z",
    onRefresh: vi.fn(),
    isRefreshing: false,
    isMockData: false,
  };

  it("renders current score and score potential", () => {
    render(<DiagnosticHeader {...defaultProps} />);
    expect(screen.getByText("680")).toBeInTheDocument();
    expect(screen.getByText("+95")).toBeInTheDocument();
  });

  it("renders progress bar", () => {
    const { container } = render(<DiagnosticHeader {...defaultProps} />);
    const bars = container.querySelectorAll(".bg-gradient-to-r");
    expect(bars.length).toBeGreaterThan(0);
  });

  it("renders formatted timestamps", () => {
    render(<DiagnosticHeader {...defaultProps} />);
    // formatDate will produce locale-specific output; just check the text is present
    expect(screen.getByText(/Updated/)).toBeInTheDocument();
    expect(screen.getByText(/Expires/)).toBeInTheDocument();
  });

  it("shows disclaimer when isMockData is true", () => {
    render(<DiagnosticHeader {...defaultProps} isMockData={true} />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(
      screen.getByText(/sample data/i)
    ).toBeInTheDocument();
  });

  it("does not show disclaimer when isMockData is false", () => {
    render(<DiagnosticHeader {...defaultProps} isMockData={false} />);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("calls onRefresh when Refresh button is clicked", async () => {
    const onRefresh = vi.fn();
    render(<DiagnosticHeader {...defaultProps} onRefresh={onRefresh} />);
    await userEvent.click(screen.getByRole("button", { name: /refresh/i }));
    expect(onRefresh).toHaveBeenCalledOnce();
  });

  it("shows Refreshing text when isRefreshing is true", () => {
    render(<DiagnosticHeader {...defaultProps} isRefreshing={true} />);
    expect(screen.getByText("Refreshing…")).toBeInTheDocument();
  });
});
