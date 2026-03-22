import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";

/**
 * Public routes that do NOT require authentication.
 * Everything else is protected by default via auth.protect().
 * This is framework-level enforcement — no per-component hacks.
 */
const isPublicRoute = createRouteMatcher([
  "/",
  "/pricing",
  "/legal(.*)",
  "/sign-in(.*)",
  "/sign-up(.*)",
  "/setup-2fa(.*)",
  "/developer",
]);

export default clerkMiddleware(async (auth, request) => {
  // Allow public routes through without auth
  if (isPublicRoute(request)) {
    return;
  }

  // All other routes require authentication.
  // Unauthenticated users are automatically redirected to sign-in.
  await auth.protect();
});

export const config = {
  matcher: [
    // Skip Next.js internals and static assets
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    // Always enforce on API and tRPC routes
    "/(api|trpc)(.*)",
  ],
};
