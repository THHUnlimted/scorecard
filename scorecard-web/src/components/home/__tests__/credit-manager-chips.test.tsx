import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { CreditManagerChips } from "../credit-manager-chips";
import { toast } from "sonner";

vi.mock("sonner", () => ({
  toast: vi.fn(),
}));

const pushMock = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

describe("CreditManagerChips", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders all 4 chips", () => {
    renderWithProviders(<CreditManagerChips />);

    expect(screen.getByText("Calendar")).toBeInTheDocument();
    expect(screen.getByText("Goals")).toBeInTheDocument();
    expect(screen.getByText("Simulator")).toBeInTheDocument();
    expect(screen.getByText("Upgrade")).toBeInTheDocument();
  });

  it("navigates to diagnostic on Goals click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<CreditManagerChips />);

    await user.click(screen.getByText("Goals"));
    expect(pushMock).toHaveBeenCalledWith("/credit-builder/diagnostic");
  });

  it("navigates to paths on Simulator click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<CreditManagerChips />);

    await user.click(screen.getByText("Simulator"));
    expect(pushMock).toHaveBeenCalledWith("/credit-builder/paths");
  });

  it("shows toast on Calendar click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<CreditManagerChips />);

    await user.click(screen.getByText("Calendar"));
    expect(toast).toHaveBeenCalledWith("Coming soon");
  });

  it("shows toast on Upgrade click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<CreditManagerChips />);

    await user.click(screen.getByText("Upgrade"));
    expect(toast).toHaveBeenCalledWith("Coming soon");
  });
});
