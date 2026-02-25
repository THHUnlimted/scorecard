import { auth, currentUser } from "@clerk/nextjs/server";
import { NextResponse } from "next/server";

/**
 * Protected API route — proves server-side auth enforcement works.
 * Returns 401 for unauthenticated requests.
 * Returns basic user info for authenticated requests.
 *
 * SECURITY: auth() is checked server-side by Clerk. The middleware also
 * protects /api/* routes, so this is defense in depth. Both layers
 * must pass for data to be returned.
 */
export async function GET() {
  const { userId } = await auth();

  // Reject unauthenticated requests with 401
  if (!userId) {
    return NextResponse.json(
      { error: "Unauthorized", message: "Authentication required" },
      { status: 401 }
    );
  }

  const user = await currentUser();

  return NextResponse.json({
    userId: user?.id,
    email: user?.emailAddresses[0]?.emailAddress ?? null,
    twoFactorEnabled: user?.twoFactorEnabled ?? false,
  });
}
