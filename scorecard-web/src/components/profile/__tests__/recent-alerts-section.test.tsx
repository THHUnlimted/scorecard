import { describe, it, expect } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { RecentAlertsSection } from "../recent-alerts-section";
import type { NotificationResponse } from "@/lib/api-client";

const mockNotifications: NotificationResponse[] = [
  {
    id: "n-1",
    notification_type: "path_progress",
    channel: "in_app",
    title: "Step completed",
    body: "You finished the payment step",
    delivery_status: "delivered",
    delivered_at: "2026-03-10T10:00:00Z",
    read_at: null,
    metadata: null,
    created_at: new Date(Date.now() - 300_000).toISOString(), // 5 min ago
  },
  {
    id: "n-2",
    notification_type: "recalculation_alert",
    channel: "in_app",
    title: "Score updated",
    body: "Your score increased by 12 points",
    delivery_status: "delivered",
    delivered_at: "2026-03-09T08:00:00Z",
    read_at: "2026-03-09T09:00:00Z",
    metadata: null,
    created_at: new Date(Date.now() - 3_600_000).toISOString(), // 1 hour ago
  },
];

describe("RecentAlertsSection", () => {
  it("renders notification titles and timeAgo", () => {
    renderWithProviders(
      <RecentAlertsSection notifications={mockNotifications} isLoading={false} />
    );

    expect(screen.getByText("Recent Alerts")).toBeInTheDocument();
    expect(screen.getByText("Step completed")).toBeInTheDocument();
    expect(screen.getByText("Score updated")).toBeInTheDocument();
    expect(screen.getByText("5m")).toBeInTheDocument();
    expect(screen.getByText("1h")).toBeInTheDocument();
  });
});
