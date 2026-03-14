"use client";

import { useRef } from "react";
import gsap from "gsap";
import { useGsapContext } from "@/hooks/use-gsap-context";
import CurvedSection from "./curved-section";
import FeatureChecklist from "./feature-checklist";
import { SECTION_IDS } from "./landing-constants";

const disputeCards = [
  {
    bureau: "Equifax",
    item: "Late Payment — Chase Sapphire",
    status: "Letter Sent",
    color: "border-l-red-400",
  },
  {
    bureau: "TransUnion",
    item: "Collection — Medical Debt",
    status: "Under Review",
    color: "border-l-amber-gold",
  },
  {
    bureau: "Experian",
    item: "Hard Inquiry — Auto Loan",
    status: "Resolved",
    color: "border-l-green-400",
  },
];

export default function LandingDisputes() {
  const sectionRef = useRef<HTMLElement>(null);
  const cardRefs = useRef<(HTMLDivElement | null)[]>([]);

  useGsapContext(sectionRef, () => {
    const validCards = cardRefs.current.filter(Boolean);
    gsap.set(validCards, { opacity: 0, y: 40, rotation: 0 });

    validCards.forEach((card, i) => {
      gsap.to(card, {
        opacity: 1,
        y: i * -8,
        rotation: (i - 1) * 3,
        scrollTrigger: {
          trigger: sectionRef.current,
          start: "top 88%",
          end: "center center",
          scrub: 1,
        },
      });
    });
  });

  return (
    <CurvedSection ref={sectionRef} variant="light" id={SECTION_IDS.DISPUTES}>
      <div className="grid items-center gap-12 md:grid-cols-2">
        {/* Visual */}
        <div className="relative flex flex-col items-center gap-4">
          {disputeCards.map((card, i) => (
            <div
              key={i}
              ref={(el) => { cardRefs.current[i] = el; }}
              className={`w-full max-w-sm rounded-xl border-l-4 bg-white p-4 shadow-md ${card.color}`}
            >
              <p className="text-xs font-medium text-gray-400">{card.bureau}</p>
              <p className="mt-1 text-sm font-semibold text-black">
                {card.item}
              </p>
              <p className="mt-1 text-xs text-gray-500">{card.status}</p>
            </div>
          ))}
        </div>

        {/* Copy */}
        <div>
          <h2 className="mb-4 text-3xl font-bold text-black md:text-4xl font-display">
            Automated Dispute Engine
          </h2>
          <p className="mb-6 text-gray-600">
            Generate FCRA-compliant dispute letters, track responses across all
            three bureaus, and stay ahead of deadlines — automatically.
          </p>
          <FeatureChecklist
            variant="light"
            items={["FCRA-compliant letter generation", "Bureau response tracking", "30-day deadline alerts"]}
          />
        </div>
      </div>
    </CurvedSection>
  );
}
