import { currentUser } from "@clerk/nextjs/server";
import { redirect } from "next/navigation";
import { SignOutButton } from "@clerk/nextjs";

// Force dynamic rendering — Clerk auth requires runtime context
export const dynamic = "force-dynamic";

/**
 * Protected home page — the main landing after sign-in + 2FA verification.
 * Displays basic user info to prove authentication is working end-to-end.
 * This page is only reachable if:
 *   1. Middleware confirms the user is signed in
 *   2. Protected layout confirms 2FA is enabled
 */
export default async function HomePage() {
  const user = await currentUser();

  if (!user) {
    redirect("/sign-in");
  }

  const primaryEmail = user.emailAddresses.find(
    (e) => e.id === user.primaryEmailAddressId
  );

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#E8E8EA] p-8">
      <div className="w-full max-w-md rounded-[22px] bg-white p-[22px] shadow-lg">
        <h1 className="mb-4 text-2xl font-bold text-black">
          Welcome to Scorecard
        </h1>

        <div className="mb-6 space-y-2 text-sm text-gray-700">
          <p>
            <span className="font-semibold">Name:</span>{" "}
            {user.firstName} {user.lastName}
          </p>
          <p>
            <span className="font-semibold">Email:</span>{" "}
            {primaryEmail?.emailAddress ?? "N/A"}
          </p>
          <p>
            <span className="font-semibold">2FA Enabled:</span>{" "}
            <span className="text-green-600">Yes</span>
          </p>
        </div>

        <p className="mb-6 text-xs text-gray-500">
          Auth is working. Middleware protects this route. 2FA gate verified.
        </p>

        <SignOutButton>
          <button className="w-full rounded-full bg-black px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-gray-800">
            Sign Out
          </button>
        </SignOutButton>
      </div>
    </div>
  );
}
