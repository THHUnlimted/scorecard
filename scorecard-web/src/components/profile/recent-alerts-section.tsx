import type { NotificationResponse } from "@/lib/api-client";
import { getNotificationTypeColor } from "@/lib/notification-helpers";
import { timeAgo } from "@/lib/format";

interface RecentAlertsSectionProps {
  notifications: NotificationResponse[];
  isLoading: boolean;
}

function getIcon(type: string) {
  const { bg, text } = getNotificationTypeColor(type);
  let path: string;
  switch (type) {
    case "path_progress":
      path = "M5 13l4 4L19 7"; // checkmark
      break;
    case "recalculation_alert":
      path = "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"; // check-circle
      break;
    case "approval_threshold":
    case "payment_reminder":
      path = "M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4.5c-.77-.833-2.694-.833-3.464 0L3.34 16.5c-.77.833.192 2.5 1.732 2.5z"; // alert
      break;
    default:
      path = "M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"; // info
      break;
  }

  return (
    <div className={`w-9 h-9 rounded-[10px] ${bg} flex items-center justify-center flex-shrink-0`}>
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" className={text}>
        <path d={path} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
}

export function RecentAlertsSection({
  notifications,
  isLoading,
}: RecentAlertsSectionProps) {
  if (isLoading) {
    return (
      <div>
        <div className="animate-pulse h-7 w-36 bg-gray-200 rounded mt-6 mb-3.5" />
        {[0, 1, 2].map((i) => (
          <div key={i} className="animate-pulse h-16 bg-gray-100 rounded-2xl mb-2.5" />
        ))}
      </div>
    );
  }

  return (
    <div>
      <h2 className="font-display font-[800] text-[24px] mt-6 mb-3.5">
        Recent Alerts
      </h2>
      {notifications.length === 0 ? (
        <p className="text-sm text-[#888]">No recent alerts</p>
      ) : (
        <div>
          {notifications.map((n) => {
            const isUnread = !n.read_at;
            return (
              <div
                key={n.id}
                className={`rounded-2xl p-4 mb-2.5 flex gap-3 items-start ${
                  isUnread
                    ? "border-l-[3px] border-l-electric-blue bg-[#f0f4ff]"
                    : "bg-[#FAFAFA]"
                }`}
              >
                {getIcon(n.notification_type)}
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-semibold text-[#111]">{n.title}</div>
                  <div className="text-xs text-[#888] truncate">{n.body}</div>
                </div>
                <span className="text-[11px] text-[#bbb] flex-shrink-0">
                  {timeAgo(n.created_at)}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
