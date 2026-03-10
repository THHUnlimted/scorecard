import { describe, it, expect, vi } from "vitest";
import { notificationKeys } from "../use-notifications";

vi.mock("@/lib/api-client", () => ({
  api: {
    notifications: {
      list: vi.fn(),
      unreadCount: vi.fn(),
      markRead: vi.fn(),
    },
  },
}));

describe("notificationKeys", () => {
  it("creates 'all' key", () => {
    expect(notificationKeys.all).toEqual(["notifications"]);
  });

  it("creates 'list' key without filters", () => {
    expect(notificationKeys.list()).toEqual(["notifications", "list", undefined]);
  });

  it("creates 'list' key with filters", () => {
    const filters = { limit: 5 };
    expect(notificationKeys.list(filters)).toEqual(["notifications", "list", filters]);
  });

  it("creates 'unreadCount' key", () => {
    expect(notificationKeys.unreadCount()).toEqual(["notifications", "unreadCount"]);
  });

  it("all key is prefix of list key", () => {
    const listKey = notificationKeys.list();
    expect(listKey.slice(0, notificationKeys.all.length)).toEqual(notificationKeys.all);
  });
});
