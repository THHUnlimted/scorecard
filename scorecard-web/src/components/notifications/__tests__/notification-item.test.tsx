import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { NotificationItem } from "../notification-item";
import type { NotificationResponse } from "@/lib/api-client";

function makeNotification(
  overrides: Partial<NotificationResponse> = {}
): NotificationResponse {
  return {
    id: "n1",
    notification_type: "path_progress",
    channel: "in_app",
    title: "Step Completed",
    body: "You completed the payment step.",
    delivery_status: "delivered",
    delivered_at: new Date().toISOString(),
    read_at: null,
    metadata: null,
    created_at: new Date().toISOString(),
    ...overrides,
  };
}

describe("NotificationItem", () => {
  it("renders title and body", () => {
    render(
      <NotificationItem
        notification={makeNotification()}
        onMarkRead={() => {}}
      />
    );
    expect(screen.getByText("Step Completed")).toBeInTheDocument();
    expect(
      screen.getByText("You completed the payment step.")
    ).toBeInTheDocument();
  });

  it("calls onMarkRead when unread notification is clicked", async () => {
    const onMarkRead = vi.fn();
    const user = userEvent.setup();
    render(
      <NotificationItem
        notification={makeNotification({ read_at: null })}
        onMarkRead={onMarkRead}
      />
    );
    await user.click(screen.getByRole("button"));
    expect(onMarkRead).toHaveBeenCalledWith("n1");
  });

  it("does not call onMarkRead when already read", async () => {
    const onMarkRead = vi.fn();
    const user = userEvent.setup();
    render(
      <NotificationItem
        notification={makeNotification({
          read_at: new Date().toISOString(),
        })}
        onMarkRead={onMarkRead}
      />
    );
    await user.click(screen.getByRole("button"));
    expect(onMarkRead).not.toHaveBeenCalled();
  });
});
