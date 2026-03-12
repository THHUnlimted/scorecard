"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useUserProfile } from "@/hooks/use-users";
import { useOnboardingStore } from "@/stores/use-onboarding-store";
import { LoadingSpinner } from "@/components/ui/loading-spinner";

function FullPageSpinner() {
  return (
    <div className="flex min-h-screen items-center justify-center">
      <LoadingSpinner size="md" />
    </div>
  );
}

export function OnboardingGuard({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const profileQuery = useUserProfile();
  const onboardingComplete = useOnboardingStore((s) => s.onboardingComplete);

  const isOnboardingRoute = pathname.startsWith("/onboarding");
  const hasProfile = !!profileQuery.data;
  const isLoading = profileQuery.isLoading;

  // Resync zustand flag when API confirms profile exists but localStorage was lost
  useEffect(() => {
    if (hasProfile && !onboardingComplete) {
      useOnboardingStore.setState({ onboardingComplete: true });
    }
  }, [hasProfile, onboardingComplete]);

  useEffect(() => {
    if (isOnboardingRoute || isLoading || hasProfile || onboardingComplete) return;
    router.replace("/onboarding");
  }, [isOnboardingRoute, isLoading, hasProfile, onboardingComplete, router]);

  if (isOnboardingRoute) return <>{children}</>;
  if (isLoading) return <FullPageSpinner />;
  if (hasProfile || onboardingComplete) return <>{children}</>;
  return <FullPageSpinner />;
}
