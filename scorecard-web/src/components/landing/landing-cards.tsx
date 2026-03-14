"use client";

import { useRef } from "react";
import gsap from "gsap";
import { useGsapContext } from "@/hooks/use-gsap-context";
import CurvedSection from "./curved-section";
import FeatureChecklist from "./feature-checklist";
import { SECTION_IDS } from "./landing-constants";

const creditCards = [
  { name: "Sapphire Reserve", match: "92%", color: "from-blue-800 to-blue-600" },
  { name: "Gold Rewards", match: "87%", color: "from-amber-700 to-amber-500" },
  { name: "Cash Back Plus", match: "78%", color: "from-green-700 to-green-500" },
  { name: "Platinum Elite", match: "73%", color: "from-gray-700 to-gray-500" },
  { name: "Starter Card", match: "95%", color: "from-purple-700 to-purple-500" },
];

export default function LandingCards() {
  const sectionRef = useRef<HTMLElement>(null);
  const cardRefs = useRef<(HTMLDivElement | null)[]>([]);

  useGsapContext(sectionRef, () => {
    const validCards = cardRefs.current.filter(Boolean);
    gsap.set(validCards, { opacity: 0, y: 30 });

    validCards.forEach((card, i) => {
      gsap.to(card, {
        opacity: 1,
        y: (i % 2 === 0 ? -20 : -40),
        scrollTrigger: {
          trigger: sectionRef.current,
          start: "top 88%",
          end: "bottom top",
          scrub: 2,
        },
      });
    });
  });

  return (
    <CurvedSection ref={sectionRef} variant="dark" id={SECTION_IDS.CARDS}>
      <div className="grid items-center gap-12 md:grid-cols-2">
        {/* Copy */}
        <div>
          <h2 className="mb-4 text-3xl font-bold text-white md:text-4xl font-display">
            Smart Card Matching
          </h2>
          <p className="mb-6 text-white/70">
            Get personalized card recommendations based on your exact credit
            profile. See your approval odds before you apply.
          </p>
          <FeatureChecklist
            variant="dark"
            items={["Approval likelihood scoring", "Profile-based matching", "Pre-qualified offers"]}
          />
        </div>

        {/* Cards visual */}
        <div className="flex flex-wrap justify-center gap-4">
          {creditCards.map((card, i) => (
            <div
              key={i}
              ref={(el) => { cardRefs.current[i] = el; }}
              className={`w-40 rounded-xl bg-gradient-to-br ${card.color} p-4 shadow-lg`}
            >
              {/* Scanlines */}
              <div className="mb-3 space-y-0.5 opacity-20">
                <div className="h-px w-full bg-white" />
                <div className="h-px w-3/4 bg-white" />
                <div className="h-px w-1/2 bg-white" />
              </div>
              <p className="text-xs font-bold text-white">{card.name}</p>
              <div className="mt-2 inline-block rounded-full bg-white/20 px-2 py-0.5 text-[10px] font-semibold text-white">
                {card.match} Match
              </div>
            </div>
          ))}
        </div>
      </div>
    </CurvedSection>
  );
}
