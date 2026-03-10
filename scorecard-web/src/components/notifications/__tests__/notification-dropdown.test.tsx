import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { NotificationDropdown } from "../notification-dropdown";

const mockMarkRead = vi.fn();
const mockUseNotifications = vi.fn();

vi.mock("@/hooks/use-notifications", () => ({
  useNotifications: (filters?: unknown) => mockUseNotifications(filters),
  useMarkRead: () => ({
    mutate: mockMarkRead,
  }),
}));

const mockNotifications = [
  {
    id: "n-1",
    notification_type: "score_change",
    channel: "in_app",
    title: "Score Updated",
    body: "Your credit score increased by 15 points",
    delivery_status: "delivered",
    delivered_at: new Date().toISOString(),
    read_at: null,
    metadata: null,
    created_at: new Date().toISOString(),
  },
  {
    id: "n-2",
    notification_type: "step_completed",
    channel: "in_app",
    title: "Step Complete",
    body: "You completed paying down your balance",
    delivery_status: "delivered",
    delivered_at: new Date().toISOString(),
    read_at: new Date().toISOString(),
    metadata: null,
    created_at: new Date(Date.now() - 3600000).toISOString(),
  },
];

describe("NotificationDropdown", () => {
  it("renders notification items", () => {
    mockUseNotifications.mockReturnValue({
      data: { notifications: mockNotifications, total: 2 },
      isLoading: false,
    });
    renderWithProviders(<NotificationDropdown />);
    expect(screen.getByText("Score Updated")).toBeInTheDocument();
    expect(screen.getByText("Step Complete")).toBeInTheDocument();
  });

  it("shows empty state", () => {
    mockUseNotifications.mockReturnValue({
      data: { notifications: [], total: 0 },
      isLoading: false,
    });
    renderWithProviders(<NotificationDropdown />);
    expect(screen.getByText("No notifications yet")).toBeInTheDocument();
  });

  it("calls markRead on unread notification click", async () => {
    mockUseNotifications.mockReturnValue({
      data: { notifications: mockNotifications, total: 2 },
      isLoading: false,
    });
    const user = userEvent.setup();
    renderWithProviders(<NotificationDropdown />);
    await user.click(screen.getByText("Score Updated"));
    expect(mockMarkRead).toHaveBeenCalledWith("n-1");
  });

  it("shows unread dot for unread notifications", () => {
    mockUseNotifications.mockReturnValue({
      data: { notifications: mockNotifications, total: 2 },
      isLoading: false,
    });
    const { container } = renderWithProviders(
      <NotificationDropdown onClose={vi.fn()} />
    );
    // First notification is unread — has blue dot
    const blueDots = container.querySelectorAll(".bg-electric-blue");
    expect(blueDots.length).toBe(1);
  });
});
