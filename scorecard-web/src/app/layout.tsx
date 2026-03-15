import type { Metadata } from "next";
import { ClerkProvider } from "@clerk/nextjs";
import { Inter, Playfair_Display } from "next/font/google";
import { Toaster } from "sonner";
import QueryProvider from "@/lib/query-provider";
import { AuthTokenProvider } from "@/components/auth-token-provider";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
  variable: "--font-inter",
});
const playfair = Playfair_Display({
  subsets: ["latin"],
  weight: ["400", "700", "800", "900"],
  variable: "--font-playfair",
});

export const metadata: Metadata = {
  title: "Scorecard",
  description: "Credit profile management and improvement",
};

/**
 * Root layout wraps the entire app in ClerkProvider for auth context.
 * ClerkProvider is conditionally rendered: during static build (no keys),
 * children render without Clerk wrapper to prevent prerender errors on
 * special pages like _not-found. At runtime, real keys are always present.
 */
export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  // Clerk validates key format strictly — skip wrapping if no valid key at build time
  const hasClerkKey = !!process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY?.startsWith("pk_");

  const content = (
    <html lang="en">
      <body
        className={`${inter.variable} ${playfair.variable} antialiased font-body`}
      >
        <QueryProvider>{children}</QueryProvider>
        <Toaster richColors />
      </body>
    </html>
  );

  // At runtime, ClerkProvider is always present. Only skip during static prerender.
  if (!hasClerkKey) {
    return content;
  }

  return (
    <ClerkProvider
      signInUrl="/sign-in"
      signUpUrl="/sign-up"
      afterSignOutUrl="/"
      signInFallbackRedirectUrl="/home"
      signUpFallbackRedirectUrl="/home"
    >
      <AuthTokenProvider>{content}</AuthTokenProvider>
    </ClerkProvider>
  );
}
