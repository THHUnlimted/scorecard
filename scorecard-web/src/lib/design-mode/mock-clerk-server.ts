/**
 * Mock @clerk/nextjs/server for design mode.
 * Replaces server-side Clerk functions with stubs returning mock data.
 */
import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// ─── Mock user (mirrors mock-clerk.tsx) ─────────────────────────

const MOCK_USER = {
  id: "design_user_001",
  firstName: "Alex",
  lastName: "Morgan",
  fullName: "Alex Morgan",
  username: "alexmorgan",
  primaryEmailAddress: { emailAddress: "alex.morgan@demo.com" },
  emailAddresses: [{ emailAddress: "alex.morgan@demo.com" }],
  twoFactorEnabled: true,
  imageUrl: "",
  hasImage: false,
  createdAt: new Date("2025-06-15"),
  updatedAt: new Date("2026-03-01"),
};

// ─── Server functions ───────────────────────────────────────────

export async function currentUser() {
  return MOCK_USER;
}

export function auth() {
  const authObj = {
    userId: MOCK_USER.id,
    sessionId: "design_session_001",
    orgId: null,
    orgRole: null,
    protect: async () => authObj,
    has: () => true,
    redirectToSignIn: () => NextResponse.redirect(new URL("/sign-in", "http://localhost:3000")),
  };
  return authObj;
}

// ─── Middleware ──────────────────────────────────────────────────

export function clerkMiddleware(
  handler?: (auth: ReturnType<typeof auth>, request: NextRequest) => void | Response | Promise<void | Response>
) {
  // Return a no-op middleware that passes everything through
  return async (_request: NextRequest) => {
    return NextResponse.next();
  };
}

export function createRouteMatcher(_routes: string[]) {
  // All routes are "public" in design mode
  return () => false;
}

// ─── Clerk client (server-side) ─────────────────────────────────

export function clerkClient() {
  return {
    users: {
      getUser: async () => MOCK_USER,
      getUserList: async () => [MOCK_USER],
    },
  };
}
