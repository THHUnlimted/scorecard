"use client";

/**
 * Mock @clerk/nextjs for design mode.
 * Webpack alias replaces the real Clerk module with this file
 * when NEXT_PUBLIC_DESIGN_MODE=true, so all components get
 * realistic mock data without hitting Clerk's servers.
 */
import React from "react";

// ─── Mock user data ─────────────────────────────────────────────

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

// ─── Provider ───────────────────────────────────────────────────

// Clear onboarding flag BEFORE any component renders / Zustand hydrates.
// This runs at module evaluation time (webpack import), which is before
// React mounts, so Zustand's persist middleware will read the cleared value.
if (typeof window !== "undefined") {
  window.localStorage.removeItem("scorecard-onboarding");
}

export function ClerkProvider({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

// ─── Hooks ──────────────────────────────────────────────────────

export function useAuth() {
  return {
    isLoaded: true,
    isSignedIn: true,
    userId: MOCK_USER.id,
    sessionId: "design_session_001",
    orgId: null,
    orgRole: null,
    orgSlug: null,
    getToken: async () => "design-mode-mock-jwt",
    has: () => true,
    signOut: async () => {},
  };
}

export function useUser() {
  return {
    isLoaded: true,
    isSignedIn: true,
    user: MOCK_USER,
  };
}

export function useClerk() {
  return {
    signOut: async () => {},
    openUserProfile: () => {},
    openSignIn: () => {},
    openSignUp: () => {},
    session: { id: "design_session_001" },
    user: MOCK_USER,
  };
}

export function useSession() {
  return {
    isLoaded: true,
    isSignedIn: true,
    session: { id: "design_session_001" },
  };
}

export function useSignIn() {
  return { isLoaded: true, signIn: null, setActive: async () => {} };
}

export function useSignUp() {
  return { isLoaded: true, signUp: null, setActive: async () => {} };
}

// ─── Components ─────────────────────────────────────────────────

export function SignIn() {
  return <div className="p-8 text-center text-gray-400">Sign In (Design Mode)</div>;
}

export function SignUp() {
  return <div className="p-8 text-center text-gray-400">Sign Up (Design Mode)</div>;
}

export function UserProfile() {
  return <div className="p-8 text-center text-gray-400">User Profile (Design Mode)</div>;
}

export function UserButton() {
  return (
    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white text-xs font-bold">
      AM
    </div>
  );
}

export function SignedIn({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}

export function SignedOut({ children }: { children: React.ReactNode }) {
  return null;
}

export function RedirectToSignIn() {
  return null;
}

export function RedirectToSignUp() {
  return null;
}

export function SignInButton({ children }: { children?: React.ReactNode }) {
  return <>{children ?? <button>Sign In</button>}</>;
}

export function SignUpButton({ children }: { children?: React.ReactNode }) {
  return <>{children ?? <button>Sign Up</button>}</>;
}
