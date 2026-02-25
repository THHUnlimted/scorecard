import { auth } from "@clerk/nextjs/server";
import { redirect } from "next/navigation";
import Link from "next/link";

// Force dynamic rendering — Clerk auth requires runtime context, not static prerendering
export const dynamic = "force-dynamic";

/**
 * Public landing page at /.
 * If the user is already signed in, redirect them to /home immediately.
 * Otherwise show a minimal landing with sign-in/sign-up links.
 */
export default async function LandingPage() {
  const { userId } = await auth();

  // Signed-in users skip the landing and go straight to the app
  if (userId) {
    redirect("/home");
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#E8E8EA] p-8">
      <h1 className="mb-4 text-4xl font-bold text-black">Scorecard</h1>
      <p className="mb-8 max-w-md text-center text-gray-600">
        Take control of your credit profile with automated disputes,
        personalized credit building strategies, and ongoing maintenance.
      </p>
      <div className="flex gap-4">
        <Link
          href="/sign-in"
          className="rounded-full bg-[#0040FF] px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-[#0055FF]"
        >
          Sign In
        </Link>
        <Link
          href="/sign-up"
          className="rounded-full border border-black/10 bg-white px-6 py-3 text-sm font-semibold text-black transition-colors hover:bg-gray-50"
        >
          Sign Up
        </Link>
      </div>
    </div>
  );
}
