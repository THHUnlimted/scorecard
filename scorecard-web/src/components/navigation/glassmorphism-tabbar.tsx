"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useOnboardingStore } from "@/stores/use-onboarding-store";
import styles from "@/styles/tabbar.module.css";

const TABS = [
  {
    label: "Profile",
    href: "/profile",
    icon: (
      <svg viewBox="0 0 24 24">
        <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" />
        <circle cx="12" cy="7" r="4" />
      </svg>
    ),
  },
  {
    label: "Home",
    href: "/home",
    icon: (
      <svg viewBox="0 0 24 24">
        <path d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
        <polyline points="9 22 9 12 15 12 15 22" />
      </svg>
    ),
  },
  {
    label: "Auto",
    href: "/auto",
    icon: (
      <svg viewBox="0 0 24 24">
        <path d="M5 17h14M5 17a2 2 0 01-2-2V9l2.5-5h13L21 9v6a2 2 0 01-2 2M5 17a2 2 0 002 2h1a2 2 0 002-2M14 17a2 2 0 002 2h1a2 2 0 002-2" />
      </svg>
    ),
  },
  {
    label: "Cards",
    href: "/cards/recommendations",
    icon: (
      <svg viewBox="0 0 24 24">
        <rect x="1" y="4" width="22" height="16" rx="2" ry="2" />
        <line x1="1" y1="10" x2="23" y2="10" />
      </svg>
    ),
  },
  {
    label: "Loans",
    href: "/loans",
    icon: (
      <svg viewBox="0 0 24 24">
        <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="16" y1="13" x2="8" y2="13" />
        <line x1="16" y1="17" x2="8" y2="17" />
      </svg>
    ),
  },
] as const;

function isTabActive(pathname: string, tabHref: string): boolean {
  if (tabHref === "/cards/recommendations") {
    return pathname.startsWith("/cards");
  }
  return pathname.startsWith(tabHref);
}

export function GlassmorphismTabbar() {
  const pathname = usePathname();
  const onboardingComplete = useOnboardingStore((s) => s.onboardingComplete);

  if (!onboardingComplete || pathname.startsWith("/onboarding")) {
    return null;
  }

  return (
    <nav className={styles.glassTabbar} aria-label="Main navigation">
      {TABS.map((tab) => {
        const active = isTabActive(pathname, tab.href);
        return (
          <Link
            key={tab.label}
            href={tab.href}
            className={`${styles.tabIcon} ${active ? styles.active : ""}`}
            aria-current={active ? "page" : undefined}
          >
            {tab.icon}
            <span className={styles.tabLabel}>{tab.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
