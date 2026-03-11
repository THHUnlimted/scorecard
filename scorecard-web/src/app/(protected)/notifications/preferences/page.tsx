"use client";

import Link from "next/link";
import {
  useNotificationPreferences,
  useUpdatePreferences,
} from "@/hooks/use-notifications";
import { PreferenceToggle } from "@/components/notifications/preference-toggle";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { ErrorDisplay } from "@/components/ui/error-display";
import type { PreferenceItem } from "@/lib/api-client";

const NOTIFICATION_TYPES = [
  {
    type: "path_progress",
    label: "Path Progress",
    description: "Updates when you complete steps in your credit path",
  },
  {
    type: "recalculation_alert",
    label: "Score Alerts",
    description: "Alerts when your score changes significantly",
  },
  {
    type: "approval_threshold",
    label: "Approval Thresholds",
    description: "Notifications when you meet card approval criteria",
  },
  {
    type: "payment_reminder",
    label: "Payment Reminders",
    description: "Reminders for upcoming payment due dates",
  },
];

const DELIVERY_CHANNELS = [
  {
    channel: "in_app",
    label: "In-App",
    description: "Notifications within Scorecard",
    alwaysOn: true,
  },
  {
    channel: "push",
    label: "Push Notifications",
    description: "Browser push notifications",
    alwaysOn: false,
  },
  {
    channel: "email",
    label: "Email",
    description: "Email notifications to your registered address",
    alwaysOn: false,
  },
];

export default function NotificationPreferencesPage() {
  const { data: preferences, isPending, isError, error, refetch } =
    useNotificationPreferences();
  const updateMutation = useUpdatePreferences();

  function isTypeEnabled(type: string): boolean {
    if (!preferences) return true;
    const typePrefs = preferences.filter((p) => p.notification_type === type);
    if (typePrefs.length === 0) return true;
    return typePrefs.some((p) => p.enabled);
  }

  function handleTypeToggle(type: string, enabled: boolean) {
    if (!preferences) return;

    const updated: PreferenceItem[] = preferences.map((p) => ({
      notification_type: p.notification_type,
      channel: p.channel,
      enabled: p.notification_type === type ? enabled : p.enabled,
    }));

    updateMutation.mutate({ preferences: updated });
  }

  function isChannelEnabled(channel: string): boolean {
    if (!preferences) return true;
    const channelPrefs = preferences.filter((p) => p.channel === channel);
    if (channelPrefs.length === 0) return true;
    return channelPrefs.some((p) => p.enabled);
  }

  function handleChannelToggle(channel: string, enabled: boolean) {
    if (!preferences) return;

    const updated: PreferenceItem[] = preferences.map((p) => ({
      notification_type: p.notification_type,
      channel: p.channel,
      enabled: p.channel === channel ? enabled : p.enabled,
    }));

    updateMutation.mutate({ preferences: updated });
  }

  if (isPending) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <LoadingSpinner label="Loading preferences..." />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <ErrorDisplay error={error} onRetry={() => refetch()} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <Link
        href="/notifications"
        className="mb-4 inline-flex items-center gap-1 text-sm text-gray-500 transition-colors hover:text-electric-blue"
      >
        <svg
          className="h-4 w-4"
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
        Back to Notifications
      </Link>

      <h1 className="font-display text-2xl font-bold text-navy">
        Notification Preferences
      </h1>
      <p className="mt-1 text-sm text-gray-500">
        Choose which notifications you receive and how.
      </p>

      {/* Notification Types */}
      <div className="mt-6 rounded-card bg-white p-5 shadow-lg">
        <h2 className="text-sm font-semibold text-navy">Notification Types</h2>
        <div className="mt-2 divide-y divide-gray-100">
          {NOTIFICATION_TYPES.map((nt) => (
            <PreferenceToggle
              key={nt.type}
              label={nt.label}
              description={nt.description}
              enabled={isTypeEnabled(nt.type)}
              onChange={(enabled) => handleTypeToggle(nt.type, enabled)}
            />
          ))}
        </div>
      </div>

      {/* Delivery Channels */}
      <div className="mt-4 rounded-card bg-white p-5 shadow-lg">
        <h2 className="text-sm font-semibold text-navy">Delivery Channels</h2>
        <div className="mt-2 divide-y divide-gray-100">
          {DELIVERY_CHANNELS.map((dc) => (
            <PreferenceToggle
              key={dc.channel}
              label={dc.label}
              description={dc.description}
              enabled={dc.alwaysOn || isChannelEnabled(dc.channel)}
              onChange={(enabled) => handleChannelToggle(dc.channel, enabled)}
              disabled={dc.alwaysOn}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
