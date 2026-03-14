import { auth } from "@clerk/nextjs/server";
import { redirect } from "next/navigation";
import LandingPage from "@/components/landing/landing-page";

// Force dynamic rendering — Clerk auth requires runtime context, not static prerendering
export const dynamic = "force-dynamic";

/**
 * Public landing page at /.
 * If the user is already signed in, redirect them to /home immediately.
 * Otherwise render the full landing page experience.
 */
export default async function Page() {
  const { userId } = await auth();

  if (userId) {
    redirect("/home");
  }

  return <LandingPage />;
}
