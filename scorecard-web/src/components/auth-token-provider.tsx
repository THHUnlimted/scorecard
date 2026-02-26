"use client";

import { useEffect } from "react";
import { useAuth } from "@clerk/nextjs";
import { setAuthTokenProvider } from "@/lib/api-client";

/**
 * Registers Clerk's getToken() so the API client automatically
 * attaches Authorization headers to every request.
 *
 * Mount once inside a layout that has ClerkProvider above it.
 */
export function AuthTokenProvider({ children }: { children: React.ReactNode }) {
  const { getToken } = useAuth();

  useEffect(() => {
    setAuthTokenProvider(() => getToken());
  }, [getToken]);

  return <>{children}</>;
}
