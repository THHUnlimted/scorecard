import { SignIn } from "@clerk/nextjs";

/**
 * Sign-in page using Clerk's prebuilt SignIn component.
 * Catch-all route handles Clerk's multi-step auth flows (e.g. OAuth callbacks).
 * Supports Google OAuth and email one-time code as configured in Clerk dashboard.
 */
export default function SignInPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#E8E8EA]">
      <SignIn
        routing="path"
        path="/sign-in"
        signUpUrl="/sign-up"
        fallbackRedirectUrl="/home"
      />
    </div>
  );
}
