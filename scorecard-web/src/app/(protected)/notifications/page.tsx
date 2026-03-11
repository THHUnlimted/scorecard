"use client";

import { useState } from "react";
import Link from "next/link";
import { useNotifications, useMarkRead } from "@/hooks/use-notifications";
import { groupByDate } from "@/lib/notification-helpers";
import { NotificationItem } from "@/components/notifications/notification-item";
import { NotificationSkeleton } from "@/components/notifications/notification-skeleton";
import { EmptyState } from "@/components/ui/empty-state";

const TABS = [
  { label: "All", value: undefined },
  { label: "Path Progress", value: "path_progress" },
  { label: "Score Alerts", value: "recalculation_alert" },
  { label: "Threshold", value: "approval_threshold" },
  { label: "Reminders", value: "payment_reminder" },
] as const;

export default function NotificationsPage() {
  const [activeTab, setActiveTab] = useState<string | undefined>(undefined);
  const [displayLimit, setDisplayLimit] = useState(20);

  const { data, isPending } = useNotifications({
    notification_type: activeTab,
    limit: displayLimit,
  });
  const markRead = useMarkRead();

  const notifications = data?.notifications ?? [];
  const total = data?.total ?? 0;
  const groups = groupByDate(notifications);
  const hasMore = notifications.length < total;

  function handleTabChange(value: string | undefined) {
    setActiveTab(value);
    setDisplayLimit(20);
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      {/* Header */}
      <div className="mb-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link
            href="/credit-builder/diagnostic"
            className="inline-flex items-center text-gray-500 transition-colors hover:text-electric-blue"
          >
            <svg
              className="h-5 w-5"
              viewBox="0 0 20 20"
              fill="currentColor"
              aria-hidden="true"
            >
              <path
                fillRule="evenodd"
                d="M12.79 5.23a.75.75 0 01-.02 1.06L8.832 10l3.938 3.71a.75.75 0 11-1.04 1.08l-4.5-4.25a.75.75 0 010-1.08l4.5-4.25a.75.75 0 011.06.02z"
                clipRule="evenodd"
              />
            </svg>
          </Link>
          <h1 className="font-display text-2xl font-bold text-navy">
            Notifications
          </h1>
        </div>
        <Link
          href="/notifications/preferences"
          className="text-gray-400 transition-colors hover:text-electric-blue"
          aria-label="Notification preferences"
        >
          <svg
            className="h-5 w-5"
            viewBox="0 0 20 20"
            fill="currentColor"
            aria-hidden="true"
          >
            <path
              fillRule="evenodd"
              d="M8.34 1.804A1 1 0 019.32 1h1.36a1 1 0 01.98.804l.295 1.473c.497.144.971.342 1.416.587l1.25-.834a1 1 0 011.262.125l.962.962a1 1 0 01.125 1.262l-.834 1.25c.245.445.443.919.587 1.416l1.473.295a1 1 0 01.804.98v1.361a1 1 0 01-.804.98l-1.473.295a6.95 6.95 0 01-.587 1.416l.834 1.25a1 1 0 01-.125 1.262l-.962.962a1 1 0 01-1.262.125l-1.25-.834a6.953 6.953 0 01-1.416.587l-.295 1.473a1 1 0 01-.98.804H9.32a1 1 0 01-.98-.804l-.295-1.473a6.957 6.957 0 01-1.416-.587l-1.25.834a1 1 0 01-1.262-.125l-.962-.962a1 1 0 01-.125-1.262l.834-1.25a6.957 6.957 0 01-.587-1.416l-1.473-.295A1 1 0 011 11.18V9.82a1 1 0 01.804-.98l1.473-.295c.144-.497.342-.971.587-1.416l-.834-1.25a1 1 0 01.125-1.262l.962-.962A1 1 0 015.38 3.53l1.25.834a6.957 6.957 0 011.416-.587l.295-1.473zM13 10a3 3 0 11-6 0 3 3 0 016 0z"
              clipRule="evenodd"
            />
          </svg>
        </Link>
      </div>

      {/* Tab pills */}
      <div className="mb-6 flex flex-wrap gap-2">
        {TABS.map((tab) => (
          <button
            key={tab.label}
            onClick={() => handleTabChange(tab.value)}
            className={`rounded-full px-3 py-1.5 text-xs font-medium transition-colors ${
              activeTab === tab.value
                ? "bg-electric-blue text-white"
                : "bg-white text-gray-600 shadow-sm hover:bg-gray-50"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      {isPending ? (
        <NotificationSkeleton />
      ) : notifications.length === 0 ? (
        <EmptyState
          title="No notifications"
          description={
            activeTab
              ? "No notifications of this type yet."
              : "You're all caught up!"
          }
        />
      ) : (
        <div className="space-y-6">
          {groups.map((group) => (
            <div key={group.label}>
              <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-400">
                {group.label}
              </h2>
              <div className="space-y-2">
                {group.items.map((n) => (
                  <NotificationItem
                    key={n.id}
                    notification={n}
                    onMarkRead={(id) => markRead.mutate(id)}
                  />
                ))}
              </div>
            </div>
          ))}

          {hasMore && (
            <button
              onClick={() => setDisplayLimit((l) => l + 20)}
              className="w-full rounded-lg border border-gray-200 py-2 text-sm font-medium text-gray-600 transition-colors hover:bg-gray-50"
            >
              Load More
            </button>
          )}
        </div>
      )}
    </div>
  );
}
