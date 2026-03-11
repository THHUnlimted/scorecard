import type { NotificationResponse } from "@/lib/api-client";

export interface NotificationGroup {
  label: string;
  items: NotificationResponse[];
}

export function groupByDate(
  notifications: NotificationResponse[]
): NotificationGroup[] {
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterday = new Date(today.getTime() - 86_400_000);
  const weekAgo = new Date(today.getTime() - 7 * 86_400_000);

  const groups: Record<string, NotificationResponse[]> = {
    Today: [],
    Yesterday: [],
    "This Week": [],
    Earlier: [],
  };

  for (const n of notifications) {
    const date = new Date(n.created_at);
    if (date >= today) {
      groups["Today"].push(n);
    } else if (date >= yesterday) {
      groups["Yesterday"].push(n);
    } else if (date >= weekAgo) {
      groups["This Week"].push(n);
    } else {
      groups["Earlier"].push(n);
    }
  }

  return Object.entries(groups)
    .filter(([, items]) => items.length > 0)
    .map(([label, items]) => ({ label, items }));
}

export function getNotificationTypeColor(type: string): {
  bg: string;
  text: string;
} {
  switch (type) {
    case "path_progress":
      return { bg: "bg-green-100", text: "text-green-600" };
    case "recalculation_alert":
      return { bg: "bg-blue-100", text: "text-blue-600" };
    case "approval_threshold":
      return { bg: "bg-amber-100", text: "text-amber-600" };
    case "payment_reminder":
      return { bg: "bg-amber-100", text: "text-amber-600" };
    case "dispute_update":
      return { bg: "bg-purple-100", text: "text-purple-600" };
    default:
      return { bg: "bg-gray-100", text: "text-gray-600" };
  }
}

export function getNotificationTypeLabel(type: string): string {
  switch (type) {
    case "path_progress":
      return "Progress";
    case "recalculation_alert":
      return "Score Alert";
    case "approval_threshold":
      return "Threshold";
    case "payment_reminder":
      return "Reminder";
    case "dispute_update":
      return "Dispute";
    default:
      return "Notification";
  }
}
