import { describe, it, expect } from "vitest";
import {
  groupByDate,
  getNotificationTypeColor,
  getNotificationTypeLabel,
} from "../notification-helpers";
import type { NotificationResponse } from "@/lib/api-client";

function makeNotification(
  overrides: Partial<NotificationResponse> = {}
): NotificationResponse {
  return {
    id: "n1",
    notification_type: "path_progress",
    channel: "in_app",
    title: "Test",
    body: "Test body",
    delivery_status: "delivered",
    delivered_at: new Date().toISOString(),
    read_at: null,
    metadata: null,
    created_at: new Date().toISOString(),
    ...overrides,
  };
}

describe("groupByDate", () => {
  it("groups today notifications correctly", () => {
    const now = new Date();
    const groups = groupByDate([
      makeNotification({ id: "1", created_at: now.toISOString() }),
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("Today");
    expect(groups[0].items).toHaveLength(1);
  });

  it("groups yesterday notifications correctly", () => {
    const yesterday = new Date(Date.now() - 86_400_000);
    yesterday.setHours(12); // midday yesterday
    const groups = groupByDate([
      makeNotification({ id: "1", created_at: yesterday.toISOString() }),
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("Yesterday");
  });

  it("groups older notifications as Earlier", () => {
    const twoWeeksAgo = new Date(Date.now() - 14 * 86_400_000);
    const groups = groupByDate([
      makeNotification({ id: "1", created_at: twoWeeksAgo.toISOString() }),
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("Earlier");
  });

  it("returns empty array for no notifications", () => {
    const groups = groupByDate([]);
    expect(groups).toHaveLength(0);
  });
});

describe("getNotificationTypeColor", () => {
  it("returns green for path_progress", () => {
    const colors = getNotificationTypeColor("path_progress");
    expect(colors.bg).toContain("green");
    expect(colors.text).toContain("green");
  });

  it("returns blue for recalculation_alert", () => {
    const colors = getNotificationTypeColor("recalculation_alert");
    expect(colors.bg).toContain("blue");
  });

  it("returns gray for unknown type", () => {
    const colors = getNotificationTypeColor("unknown");
    expect(colors.bg).toContain("gray");
  });
});

describe("getNotificationTypeLabel", () => {
  it("returns Progress for path_progress", () => {
    expect(getNotificationTypeLabel("path_progress")).toBe("Progress");
  });

  it("returns Notification for unknown type", () => {
    expect(getNotificationTypeLabel("unknown")).toBe("Notification");
  });
});
