import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Developer Info — Scorecard",
  description: "TheHobbyHamster Co. developer information for Scorecard.",
};

export default function DeveloperPage() {
  return (
    <main className="min-h-screen bg-[#0a0a0a] text-white flex items-center justify-center px-6 py-20">
      <div className="max-w-lg w-full space-y-8">
        <h1 className="text-3xl font-semibold tracking-tight">
          TheHobbyHamster Co.
        </h1>

        <p className="text-zinc-400 leading-relaxed">
          Scorecard is a consumer credit improvement platform that helps users
          understand, simulate, and improve their credit scores through
          personalized action plans and product recommendations.
        </p>

        <dl className="space-y-4 text-sm">
          <div>
            <dt className="text-zinc-500 uppercase tracking-wider text-xs">
              Address
            </dt>
            <dd className="mt-1 text-zinc-300">
              6011 Hendrix Lane, Mableton, GA 30126
            </dd>
          </div>

          <div>
            <dt className="text-zinc-500 uppercase tracking-wider text-xs">
              Contact
            </dt>
            <dd className="mt-1">
              <a
                href="mailto:molatunji@scorecard.credit"
                className="text-zinc-300 underline underline-offset-2 hover:text-white transition-colors"
              >
                molatunji@scorecard.credit
              </a>
            </dd>
          </div>

          <div>
            <dt className="text-zinc-500 uppercase tracking-wider text-xs">
              Admin Contact
            </dt>
            <dd className="mt-1 space-y-1">
              <a
                href="mailto:molatunji@scorecard.credit"
                className="text-zinc-300 underline underline-offset-2 hover:text-white transition-colors block"
              >
                molatunji@scorecard.credit
              </a>
              <a
                href="mailto:michaelolatunji23@icloud.com"
                className="text-zinc-300 underline underline-offset-2 hover:text-white transition-colors block"
              >
                michaelolatunji23@icloud.com
              </a>
            </dd>
          </div>

          <div>
            <dt className="text-zinc-500 uppercase tracking-wider text-xs">
              D-U-N-S Number
            </dt>
            <dd className="mt-1 text-zinc-300 font-mono">137503607</dd>
          </div>
        </dl>
      </div>
    </main>
  );
}
