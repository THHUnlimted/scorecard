"use client";

export default function CreditBuilderLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return <div className="min-h-screen bg-scorecard-bg">{children}</div>;
}
