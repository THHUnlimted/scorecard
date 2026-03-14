"use client";

import { useRef } from "react";
import gsap from "gsap";
import { useGsapContext } from "@/hooks/use-gsap-context";
import CurvedSection from "./curved-section";
import { SECTION_IDS } from "./landing-constants";

const stats = [
  { target: 47, suffix: "pt", label: "Avg. score increase", accent: true },
  { target: 87, suffix: "%", label: "Dispute success rate", accent: true },
  { target: 12, suffix: "min", label: "Average setup time", accent: false },
  { target: 3, suffix: "x", label: "Faster than manual", accent: false },
];

export default function LandingStats() {
  const sectionRef = useRef<HTMLElement>(null);
  const valueRefs = useRef<(HTMLSpanElement | null)[]>([]);

  useGsapContext(
    sectionRef,
    () => {
      stats.forEach((stat, i) => {
        const el = valueRefs.current[i];
        if (!el) return;

        const proxy = { v: 0 };
        gsap.to(proxy, {
          v: stat.target,
          duration: 2,
          ease: "power2.out",
          scrollTrigger: {
            trigger: sectionRef.current,
            start: "top 88%",
            once: true,
          },
          onUpdate: () => {
            el.textContent = `${Math.round(proxy.v)}${stat.suffix}`;
          },
        });
      });
    },
    () => {
      valueRefs.current.forEach((el, i) => {
        if (el) el.textContent = `${stats[i].target}${stats[i].suffix}`;
      });
    },
  );

  return (
    <CurvedSection ref={sectionRef} variant="gray" id={SECTION_IDS.STATS}>
      <div className="text-center">
        <h2 className="mb-12 text-3xl font-bold text-black md:text-4xl font-display">
          The Numbers Speak
        </h2>
        <div className="grid grid-cols-2 gap-8 md:grid-cols-4">
          {stats.map((stat, i) => (
            <div key={i} className="flex flex-col items-center">
              <span
                ref={(el) => { valueRefs.current[i] = el; }}
                className={`text-4xl font-bold md:text-5xl ${
                  stat.accent ? "text-electric-blue" : "text-black"
                }`}
              >
                0{stat.suffix}
              </span>
              <span className="mt-2 text-sm text-gray-500">{stat.label}</span>
            </div>
          ))}
        </div>
      </div>
    </CurvedSection>
  );
}
