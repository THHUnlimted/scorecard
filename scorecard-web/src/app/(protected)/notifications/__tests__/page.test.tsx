import { screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderWithProviders } from "@/test/test-utils";
import NotificationsPage from "../page";

vi.mock("@/hooks/use-notifications", () => ({
  useNotifications: vi.fn(),
  useMarkRead: vi.fn(() => ({ mutate: vi.fn() })),
}));

import { useNotifications, useMarkRead } from "@/hooks/use-notifications";

const mockNotifications = [
  {
    id: "n1",
    notification_type: "path_progress",
    channel: "in_app",
    title: "Step Completed",
    body: "Great job!",
    delivery_status: "delivered",
    delivered_at: new Date().toISOString(),
    read_at: null,
    metadata: null,
    created_at: new Date().toISOString(),
  },
  {
    id: "n2",
    notification_type: "recalculation_alert",
    channel: "in_app",
    title: "Score Changed",
    body: "Your score went up 15 points.",
    delivery_status: "delivered",
    delivered_at: new Date().toISOString(),
    read_at: new Date().toISOString(),
    metadata: null,
    created_at: new Date().toISOString(),
  },
];

describe("NotificationsPage", () => {
  beforeEach(() => {
    vi.mocked(useMarkRead).mockReturnValue({ mutate: vi.fn() } as never);
  });

  it("renders tab pills", () => {
    vi.mocked(useNotifications).mockReturnValue({
      data: { notifications: mockNotifications, total: 2 },
      isPending: false,
    } as never);

    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText("All")).toBeInTheDocument();
    expect(screen.getByText("Path Progress")).toBeInTheDocument();
    expect(screen.getByText("Score Alerts")).toBeInTheDocument();
    expect(screen.getByText("Threshold")).toBeInTheDocument();
    expect(screen.getByText("Reminders")).toBeInTheDocument();
  });

  it("shows empty state when no notifications", () => {
    vi.mocked(useNotifications).mockReturnValue({
      data: { notifications: [], total: 0 },
      isPending: false,
    } as never);

    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText("No notifications")).toBeInTheDocument();
  });

  it("shows skeleton while loading", () => {
    vi.mocked(useNotifications).mockReturnValue({
      data: undefined,
      isPending: true,
    } as never);

    renderWithProviders(<NotificationsPage />);
    // Skeleton renders 4 pulse items
    const skeletonItems = document.querySelectorAll(".animate-pulse");
    expect(skeletonItems.length).toBeGreaterThan(0);
  });

  it("renders notification items when data is loaded", () => {
    vi.mocked(useNotifications).mockReturnValue({
      data: { notifications: mockNotifications, total: 2 },
      isPending: false,
    } as never);

    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText("Step Completed")).toBeInTheDocument();
    expect(screen.getByText("Score Changed")).toBeInTheDocument();
  });

  it("shows Load More button when there are more notifications", () => {
    vi.mocked(useNotifications).mockReturnValue({
      data: { notifications: mockNotifications, total: 50 },
      isPending: false,
    } as never);

    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText("Load More")).toBeInTheDocument();
  });
});
