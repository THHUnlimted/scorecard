import { screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderWithProviders } from "@/test/test-utils";
import NotificationPreferencesPage from "../page";

vi.mock("@/hooks/use-notifications", () => ({
  useNotificationPreferences: vi.fn(),
  useUpdatePreferences: vi.fn(() => ({ mutate: vi.fn() })),
}));

import {
  useNotificationPreferences,
  useUpdatePreferences,
} from "@/hooks/use-notifications";

const mockPreferences = [
  { notification_type: "path_progress", channel: "in_app", enabled: true },
  { notification_type: "recalculation_alert", channel: "in_app", enabled: true },
  { notification_type: "approval_threshold", channel: "in_app", enabled: false },
  { notification_type: "payment_reminder", channel: "in_app", enabled: true },
  { notification_type: "path_progress", channel: "push", enabled: false },
  { notification_type: "path_progress", channel: "email", enabled: true },
];

describe("NotificationPreferencesPage", () => {
  beforeEach(() => {
    vi.mocked(useUpdatePreferences).mockReturnValue({
      mutate: vi.fn(),
    } as never);
  });

  it("renders notification type and channel sections", () => {
    vi.mocked(useNotificationPreferences).mockReturnValue({
      data: mockPreferences,
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as never);

    renderWithProviders(<NotificationPreferencesPage />);
    expect(screen.getByText("Notification Types")).toBeInTheDocument();
    expect(screen.getByText("Delivery Channels")).toBeInTheDocument();
  });

  it("renders all notification type toggles", () => {
    vi.mocked(useNotificationPreferences).mockReturnValue({
      data: mockPreferences,
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as never);

    renderWithProviders(<NotificationPreferencesPage />);
    expect(screen.getByText("Path Progress")).toBeInTheDocument();
    expect(screen.getByText("Score Alerts")).toBeInTheDocument();
    expect(screen.getByText("Approval Thresholds")).toBeInTheDocument();
    expect(screen.getByText("Payment Reminders")).toBeInTheDocument();
  });

  it("renders all delivery channel toggles", () => {
    vi.mocked(useNotificationPreferences).mockReturnValue({
      data: mockPreferences,
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as never);

    renderWithProviders(<NotificationPreferencesPage />);
    expect(screen.getByText("In-App")).toBeInTheDocument();
    expect(screen.getByText("Push Notifications")).toBeInTheDocument();
    expect(screen.getByText("Email")).toBeInTheDocument();
  });

  it("shows loading spinner while pending", () => {
    vi.mocked(useNotificationPreferences).mockReturnValue({
      data: undefined,
      isPending: true,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as never);

    renderWithProviders(<NotificationPreferencesPage />);
    const loadingElements = screen.getAllByText("Loading preferences...");
    expect(loadingElements.length).toBeGreaterThan(0);
  });
});
