import { UserProfile } from "@clerk/nextjs";
import { auth } from "@clerk/nextjs/server";
import { redirect } from "next/navigation";

// Force dynamic rendering — Clerk auth requires runtime context
export const dynamic = "force-dynamic";

/**
 * 2FA enrollment page. Users land here after first sign-in if they
 * haven't enabled two-factor authentication yet.
 *
 * Renders Clerk's UserProfile focused on the security section so users
 * can enable TOTP (authenticator app) and backup codes.
 *
 * Once 2FA is enabled, user clicks "Continue" to proceed to /home.
 * The protected layout will re-check twoFactorEnabled and allow access.
 */
export default async function Setup2FAPage() {
  // Ensure user is authenticated before showing this page
  const { userId } = await auth();
  if (!userId) {
    redirect("/sign-in");
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#E8E8EA] p-4">
      <div className="mb-6 max-w-lg text-center">
        <h1 className="mb-2 text-2xl font-bold text-black">
          Secure Your Account
        </h1>
        <p className="text-gray-600">
          Scorecard requires two-factor authentication for all accounts.
          Please enable an authenticator app in the Security section below,
          then click &quot;Continue to Scorecard&quot;.
        </p>
      </div>

      {/* Clerk UserProfile component — user enables TOTP + backup codes here */}
      <UserProfile
        routing="hash"
        appearance={{
          elements: {
            rootBox: "mx-auto",
            card: "shadow-lg",
          },
        }}
      />

      <div className="mt-6">
        <a
          href="/home"
          className="rounded-full bg-[#0040FF] px-8 py-3 text-sm font-semibold text-white transition-colors hover:bg-[#0055FF]"
        >
          Continue to Scorecard
        </a>
      </div>
    </div>
  );
}
