/**
 * Public route group layout.
 * No tabbar, no header, no OnboardingGuard — just the raw page content.
 */
export default function PublicLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <>{children}</>;
}
