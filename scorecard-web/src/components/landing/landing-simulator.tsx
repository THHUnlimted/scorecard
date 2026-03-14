"use client";

import { useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGsapContext } from "@/hooks/use-gsap-context";
import CurvedSection from "./curved-section";
import SimulatorPhone from "./simulator-phone";
import FeatureChecklist from "./feature-checklist";
import { SECTION_IDS } from "./landing-constants";

const chips = [
  { label: "+23 pts", x: "left-0", y: "top-8" },
  { label: "Pay Down $500", x: "right-0", y: "top-20" },
  { label: "Remove Inquiry", x: "left-4", y: "top-40" },
  { label: "Open New Card", x: "right-4", y: "top-52" },
  { label: "Utilization 8%", x: "left-0", y: "bottom-20" },
  { label: "Score: 760", x: "right-0", y: "bottom-8" },
];

export default function LandingSimulator() {
  const sectionRef = useRef<HTMLElement>(null);
  const chipRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const [phoneActive, setPhoneActive] = useState(false);

  useGsapContext(
    sectionRef,
    () => {
      ScrollTrigger.create({
        trigger: sectionRef.current,
        start: "top 80%",
        once: true,
        onEnter: () => setPhoneActive(true),
      });

      const validChips = chipRefs.current.filter(Boolean);
      gsap.set(validChips, { opacity: 0, y: 20 });
      validChips.forEach((chip, i) => {
        gsap.to(chip, {
          opacity: 1,
          y: (i % 2 === 0 ? -15 : -25),
          scrollTrigger: {
            trigger: sectionRef.current,
            start: "top 80%",
            end: "bottom top",
            scrub: 2,
          },
        });
      });
    },
    () => setPhoneActive(true),
  );

  return (
    <CurvedSection ref={sectionRef} variant="dark" id={SECTION_IDS.SIMULATOR}>
      <div className="grid items-center gap-12 md:grid-cols-2">
        {/* Copy */}
        <div>
          <h2 className="mb-4 text-3xl font-bold text-white md:text-4xl font-display">
            Simulate Before You Act
          </h2>
          <p className="mb-6 text-white/70">
            See exactly how each action impacts your score before you commit.
            Test payment strategies, debt payoff, and new credit scenarios.
          </p>
          <FeatureChecklist
            variant="dark"
            items={["What-if score modeling", "Payment impact preview", "Optimal action sequencing"]}
          />
        </div>

        {/* Phone visual */}
        <div className="relative flex justify-center">
          <SimulatorPhone active={phoneActive} />
          {chips.map((chip, i) => (
            <span
              key={i}
              ref={(el) => { chipRefs.current[i] = el; }}
              className={`absolute ${chip.x} ${chip.y} hidden rounded-full bg-white/10 px-3 py-1 text-xs text-white/70 backdrop-blur-sm lg:inline-block`}
            >
              {chip.label}
            </span>
          ))}
        </div>
      </div>
    </CurvedSection>
  );
}
