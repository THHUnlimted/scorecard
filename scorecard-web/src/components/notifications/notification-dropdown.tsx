"use client";

import Link from "next/link";
import { useNotifications, useMarkRead } from "@/hooks/use-notifications";
import { timeAgo } from "@/lib/format";

export function NotificationDropdown() {
  const { data, isLoading } = useNotifications({ limit: 5 });
  const markRead = useMarkRead();

  const notifications = data?.notifications ?? [];

  function handleClick(id: string, readAt: string | null) {
    if (!readAt) {
      markRead.mutate(id);
    }
  }

  return (
    <div className="absolute right-0 top-full z-50 mt-2 w-80 overflow-hidden rounded-card bg-white shadow-lg">
      <div className="border-b border-gray-100 px-4 py-3">
        <h3 className="text-sm font-semibold text-navy">Notifications</h3>
      </div>

      {isLoading && (
        <div className="px-4 py-6 text-center text-sm text-gray-400">
          Loading...
        </div>
      )}

      {!isLoading && notifications.length === 0 && (
        <div className="px-4 py-6 text-center text-sm text-gray-400">
          No notifications yet
        </div>
      )}

      <div className="max-h-80 overflow-y-auto">
        {notifications.map((n) => (
          <button
            key={n.id}
            onClick={() => handleClick(n.id, n.read_at)}
            className="flex w-full gap-3 border-b border-gray-50 px-4 py-3 text-left transition-colors hover:bg-gray-50 last:border-b-0"
          >
            <span
              className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${!n.read_at ? "bg-electric-blue" : ""}`}
            />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-gray-900">
                {n.title}
              </p>
              <p className="mt-0.5 truncate text-xs text-gray-500">
                {n.body}
              </p>
              <p className="mt-1 text-xs text-gray-400">
                {timeAgo(n.created_at)}
              </p>
            </div>
          </button>
        ))}
      </div>

      <div className="border-t border-gray-100 px-4 py-2">
        <Link
          href="/notifications"
          className="block text-center text-xs font-medium text-electric-blue"
        >
          View All Notifications
        </Link>
      </div>
    </div>
  );
}
