"use client";

import type { NotificationResponse } from "@/lib/api-client";
import {
  getNotificationTypeColor,
  getNotificationTypeLabel,
} from "@/lib/notification-helpers";
import { timeAgo } from "@/lib/format";

interface NotificationItemProps {
  notification: NotificationResponse;
  onMarkRead: (id: string) => void;
}

export function NotificationItem({
  notification,
  onMarkRead,
}: NotificationItemProps) {
  const colors = getNotificationTypeColor(notification.notification_type);
  const typeLabel = getNotificationTypeLabel(notification.notification_type);
  const isUnread = !notification.read_at;

  function handleClick() {
    if (isUnread) {
      onMarkRead(notification.id);
    }
  }

  return (
    <button
      onClick={handleClick}
      className="flex w-full gap-3 rounded-card bg-white p-4 text-left shadow-sm transition-shadow hover:shadow-md"
    >
      {/* Type icon circle */}
      <div
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${colors.bg}`}
      >
        <span className={`text-xs font-bold ${colors.text}`}>
          {typeLabel.charAt(0)}
        </span>
      </div>

      {/* Content */}
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-medium text-gray-900">
            {notification.title}
          </p>
          <div className="flex shrink-0 items-center gap-2">
            <span className="text-xs text-gray-400">
              {timeAgo(notification.created_at)}
            </span>
            {isUnread && (
              <span className="h-2 w-2 rounded-full bg-electric-blue" />
            )}
          </div>
        </div>
        <p className="mt-0.5 line-clamp-2 text-xs text-gray-500">
          {notification.body}
        </p>
      </div>
    </button>
  );
}
