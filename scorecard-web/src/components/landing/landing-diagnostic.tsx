"use client";

import { useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGsapContext } from "@/hooks/use-gsap-context";
import CurvedSection from "./curved-section";
import GaugeRing from "./gauge-ring";
import ComboScore from "./combo-score";
import FeatureChecklist from "./feature-checklist";
import { SECTION_IDS } from "./landing-constants";

const factors = [
  { label: "Payment History", color: "bg-green-400" },
  { label: "Utilization", color: "bg-electric-blue" },
  { label: "Credit Age", color: "bg-amber-gold" },
  { label: "Credit Mix", color: "bg-purple-400" },
  { label: "Inquiries", color: "bg-cyan-accent" },
];

export default function LandingDiagnostic() {
  const sectionRef = useRef<HTMLElement>(null);
  const badgeRefs = useRef<(HTMLDivElement | null)[]>([]);
  const [triggered, setTriggered] = useState(false);

  useGsapContext(
    sectionRef,
    () => {
      ScrollTrigger.create({
        trigger: sectionRef.current,
        start: "top 88%",
        once: true,
        onEnter: () => setTriggered(true),
      });

      const validBadges = badgeRefs.current.filter(Boolean);
      gsap.set(validBadges, { opacity: 0, y: 30 });
      validBadges.forEach((badge, i) => {
        const angle = (i / factors.length) * Math.PI * 2;
        gsap.to(badge, {
          opacity: 1,
          y: 0,
          x: Math.sin(angle) * 10,
          scrollTrigger: {
            trigger: sectionRef.current,
            start: "top 88%",
            end: "bottom top",
            scrub: 2,
          },
        });
      });
    },
    () => setTriggered(true),
  );

  return (
    <CurvedSection ref={sectionRef} variant="gray" id={SECTION_IDS.DIAGNOSTIC}>
      <div className="grid items-center gap-12 md:grid-cols-2">
        {/* Visual */}
        <div className="flex flex-col items-center gap-6">
          <div className="relative">
            <GaugeRing percentage={78} triggered={triggered} />
            <div className="absolute inset-0 flex items-center justify-center">
              <ComboScore digits={[7, 4, 2]} triggered={triggered} />
            </div>
          </div>
          <div className="flex flex-wrap justify-center gap-2">
            {factors.map((f, i) => (
              <div
                key={f.label}
                ref={(el) => { badgeRefs.current[i] = el; }}
                className="flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 text-xs font-medium text-gray-700 shadow-sm"
              >
                <span className={`h-2 w-2 rounded-full ${f.color}`} />
                {f.label}
              </div>
            ))}
          </div>
        </div>

        {/* Copy */}
        <div>
          <h2 className="mb-4 text-3xl font-bold text-black md:text-4xl font-display">
            Instant Credit Diagnostic
          </h2>
          <p className="mb-6 text-gray-600">
            Get a comprehensive breakdown of every factor affecting your score.
            Our AI pinpoints exactly what to fix first for maximum impact.
          </p>
          <FeatureChecklist
            variant="light"
            items={["5-factor deep analysis", "Personalized action plan", "Real-time score tracking"]}
          />
        </div>
      </div>
    </CurvedSection>
  );
}
