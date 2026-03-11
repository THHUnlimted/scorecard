"use client";

import { usePathname } from "next/navigation";
import { useOnboardingStore } from "@/stores/use-onboarding-store";
import { NotificationBadge } from "@/components/notifications/notification-badge";

const HEADER_TITLES: Record<string, string> = {
  "/profile": "Scorecard",
  "/home": "Scorecard",
  "/auto": "Auto Center",
  "/cards": "Offers",
  "/loans": "Credit Report",
  "/credit-builder": "Credit Builder",
  "/disputes": "Disputes",
  "/notifications": "Notifications",
  "/scores": "Score Sources",
};

function getTitleForPath(pathname: string): string {
  // Try exact match first, then prefix match (longest prefix wins)
  const sorted = Object.keys(HEADER_TITLES).sort(
    (a, b) => b.length - a.length
  );
  for (const prefix of sorted) {
    if (pathname.startsWith(prefix)) {
      return HEADER_TITLES[prefix];
    }
  }
  return "Scorecard";
}

export function AppHeader() {
  const pathname = usePathname();
  const onboardingComplete = useOnboardingStore((s) => s.onboardingComplete);

  if (!onboardingComplete || pathname.startsWith("/onboarding")) {
    return null;
  }

  const title = getTitleForPath(pathname);

  return (
    <header
      className="sticky top-0 z-50 flex items-center justify-between px-5 py-3"
      style={{
        backdropFilter: "blur(20px)",
        WebkitBackdropFilter: "blur(20px)",
        background: "rgba(255, 255, 255, 0.92)",
      }}
    >
      <h1 className="font-display text-lg font-bold text-navy">{title}</h1>
      <NotificationBadge />
    </header>
  );
}
