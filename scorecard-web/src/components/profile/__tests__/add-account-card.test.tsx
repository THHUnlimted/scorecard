import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderWithProviders } from "@/test/test-utils";
import { AddAccountCard } from "../add-account-card";

// ─── Mocks ──────────────────────────────────────────────────────

const mockMutate = vi.fn();
let mockIsPending = false;

vi.mock("@/hooks/use-accounts", () => ({
  useCreateAccount: vi.fn(() => ({
    mutate: mockMutate,
    isPending: mockIsPending,
  })),
}));

describe("AddAccountCard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockIsPending = false;
  });

  it("renders the add account button", () => {
    renderWithProviders(<AddAccountCard />);
    expect(screen.getByText("Add a credit account")).toBeInTheDocument();
  });

  it("shows form when button is clicked", async () => {
    const user = userEvent.setup();
    renderWithProviders(<AddAccountCard />);

    await user.click(screen.getByText("Add a credit account"));
    expect(screen.getByLabelText("Creditor Name")).toBeInTheDocument();
  });

  it("non-numeric balance is treated as null (M12)", async () => {
    const user = userEvent.setup();
    renderWithProviders(<AddAccountCard />);

    // Open the form
    await user.click(screen.getByText("Add a credit account"));

    // Fill creditor name (required)
    const nameInput = screen.getByLabelText("Creditor Name");
    await user.type(nameInput, "Test Bank");

    // Submit the form — balance field is empty, so it should be null
    await user.click(screen.getByText("Add Account"));

    expect(mockMutate).toHaveBeenCalledWith(
      expect.objectContaining({
        creditor_name: "Test Bank",
        current_balance: null,
        credit_limit: null,
      }),
      expect.anything()
    );
  });

  it("includes collection and other account types (M17)", async () => {
    const user = userEvent.setup();
    renderWithProviders(<AddAccountCard />);

    await user.click(screen.getByText("Add a credit account"));

    const select = screen.getByLabelText("Account Type");
    const options = Array.from((select as HTMLSelectElement).options).map((o) => o.value);

    expect(options).toContain("collection");
    expect(options).toContain("other");
  });
});
