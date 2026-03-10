import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { NotificationBadge } from "../notification-badge";

const mockUseUnreadCount = vi.fn();
vi.mock("@/hooks/use-notifications", () => ({
  useUnreadCount: () => mockUseUnreadCount(),
}));

vi.mock("../notification-dropdown", () => ({
  NotificationDropdown: function MockDropdown() { return <div data-testid="notification-dropdown" />; },
}));

describe("NotificationBadge", () => {
  it("renders bell button", () => {
    mockUseUnreadCount.mockReturnValue({ data: { count: 0 } });
    renderWithProviders(<NotificationBadge />);
    expect(screen.getByRole("button", { name: /notifications/i })).toBeInTheDocument();
  });

  it("hides dot when count is 0", () => {
    mockUseUnreadCount.mockReturnValue({ data: { count: 0 } });
    renderWithProviders(<NotificationBadge />);
    expect(screen.queryByText("0")).not.toBeInTheDocument();
  });

  it("shows count and caps at 9+", () => {
    mockUseUnreadCount.mockReturnValue({ data: { count: 15 } });
    renderWithProviders(<NotificationBadge />);
    expect(screen.getByText("9+")).toBeInTheDocument();
  });
});
