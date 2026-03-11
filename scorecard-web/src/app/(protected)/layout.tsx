import { currentUser } from "@clerk/nextjs/server";
import { redirect } from "next/navigation";
import { OnboardingGuard } from "@/components/onboarding/onboarding-guard";
import { AppHeader } from "@/components/navigation/app-header";
import { GlassmorphismTabbar } from "@/components/navigation/glassmorphism-tabbar";

// Force dynamic rendering — 2FA gate requires runtime auth check
export const dynamic = "force-dynamic";

/**
 * Protected layout — wraps all authenticated app routes (/home, etc.).
 *
 * SECURITY: This is the second-layer 2FA gate. Clerk dashboard enforcement
 * alone is not sufficient. This layout checks the user's twoFactorEnabled
 * flag on every request. If 2FA is not enrolled, the user is redirected
 * to /setup-2fa before they can access any protected content.
 *
 * /setup-2fa is NOT inside this route group, so it's exempt from this gate.
 * This prevents redirect loops (user needs to reach setup-2fa to enable 2FA).
 */
export default async function ProtectedLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const user = await currentUser();

  // Should not happen (middleware protects these routes), but defense in depth
  if (!user) {
    redirect("/sign-in");
  }

  // 2FA gate: redirect to setup if user hasn't enabled two-factor auth
  if (!user.twoFactorEnabled) {
    redirect("/setup-2fa");
  }

  return (
    <OnboardingGuard>
      <AppHeader />
      <div className="pb-24">{children}</div>
      <GlassmorphismTabbar />
    </OnboardingGuard>
  );
}
