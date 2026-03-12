import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderWithProviders } from "@/test/test-utils";
import { AccountSection, AccountHeader } from "../account-section";

// ─── Mocks ──────────────────────────────────────────────────────

const mockSignOut = vi.fn();

vi.mock("@clerk/nextjs", () => ({
  useClerk: vi.fn(() => ({ signOut: mockSignOut })),
  useUser: vi.fn(() => ({
    user: {
      fullName: "Jane Doe",
      imageUrl: "https://example.com/avatar.png",
      primaryEmailAddress: { emailAddress: "jane@example.com" },
    },
  })),
}));

describe("AccountHeader", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders user name and email", () => {
    renderWithProviders(<AccountHeader />);

    expect(screen.getByText("Jane Doe")).toBeInTheDocument();
    expect(screen.getByText("jane@example.com")).toBeInTheDocument();
  });

  it("calls signOut with redirectUrl on click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<AccountHeader />);

    await user.click(screen.getByRole("button", { name: "Sign out" }));

    expect(mockSignOut).toHaveBeenCalledWith({ redirectUrl: "/" });
  });
});

describe("AccountSection", () => {
  it("shows version text", () => {
    renderWithProviders(<AccountSection />);

    expect(screen.getByText("Scorecard v0.5.0")).toBeInTheDocument();
  });
});
