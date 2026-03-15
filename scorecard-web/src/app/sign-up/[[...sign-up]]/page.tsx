import { SignUp } from "@clerk/nextjs";

/**
 * Sign-up page using Clerk's prebuilt SignUp component.
 * Catch-all route handles Clerk's multi-step registration flows.
 * After sign-up, user lands on /home where the 2FA gate will intercept
 * and redirect to /setup-2fa if 2FA is not yet enrolled.
 */
export default function SignUpPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#E8E8EA]">
      <SignUp
        routing="path"
        path="/sign-up"
        signInUrl="/sign-in"
        fallbackRedirectUrl="/home"
      />
    </div>
  );
}
