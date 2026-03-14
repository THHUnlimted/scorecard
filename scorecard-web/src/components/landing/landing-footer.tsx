import Link from "next/link";

const links = [
  { label: "Privacy", href: "/legal/privacy" },
  { label: "Terms", href: "/legal/terms" },
  { label: "Contact", href: "/legal/contact" },
  { label: "Sign In", href: "/sign-in" },
];

export default function LandingFooter() {
  return (
    <footer className="mx-3 -mt-5 rounded-t-[40px] bg-black px-6 pb-8 pt-12 text-white">
      <div className="mx-auto flex max-w-6xl flex-col items-center gap-6">
        <span className="text-xl font-bold font-display">Scorecard</span>
        <div className="flex gap-6">
          {links.map((l) => (
            <Link
              key={l.label}
              href={l.href}
              className="text-sm text-white/60 transition-colors hover:text-white"
            >
              {l.label}
            </Link>
          ))}
        </div>
        <p className="max-w-lg text-center text-xs text-white/40">
          Scorecard is a credit education tool. We are not a credit repair
          organization, nor do we provide financial advice. Results may vary.
        </p>
        <p className="text-xs text-white/30">
          &copy; {new Date().getFullYear()} Scorecard. All rights reserved.
        </p>
      </div>
    </footer>
  );
}
