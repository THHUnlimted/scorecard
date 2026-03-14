"use client";

import { useRef } from "react";
import gsap from "gsap";
import { useGsapContext } from "@/hooks/use-gsap-context";
import CurvedSection from "./curved-section";
import { SECTION_IDS } from "./landing-constants";
import Link from "next/link";

export default function LandingCTA() {
  const sectionRef = useRef<HTMLElement>(null);
  const rectRefs = useRef<(HTMLDivElement | null)[]>([]);

  useGsapContext(sectionRef, () => {
    const validRects = rectRefs.current.filter(Boolean);
    validRects.forEach((rect, i) => {
      gsap.to(rect, {
        y: (i % 2 === 0 ? -30 : -50),
        rotation: (i - 1.5) * 5,
        scrollTrigger: {
          trigger: sectionRef.current,
          start: "top bottom",
          end: "bottom top",
          scrub: 2,
        },
      });
    });
  });

  return (
    <CurvedSection ref={sectionRef} variant="light" id={SECTION_IDS.CTA}>
      <div className="relative flex flex-col items-center py-12 text-center">
        {/* Floating decorative rectangles */}
        {[0, 1, 2, 3].map((i) => (
          <div
            key={i}
            ref={(el) => { rectRefs.current[i] = el; }}
            className="absolute h-16 w-24 rounded-2xl bg-electric-blue/5"
            style={{
              top: `${15 + i * 20}%`,
              left: i % 2 === 0 ? "5%" : undefined,
              right: i % 2 === 1 ? "5%" : undefined,
            }}
            aria-hidden="true"
          />
        ))}

        <h2 className="relative mb-4 text-3xl font-bold text-black md:text-5xl font-display">
          Ready to take control?
        </h2>
        <p className="relative mb-8 max-w-md text-gray-600">
          Join thousands building better credit with AI-powered tools. Free to
          start, no credit card required.
        </p>
        <Link
          href="/sign-up"
          className="relative rounded-full bg-electric-blue px-10 py-4 text-base font-semibold text-white shadow-lg transition-colors hover:bg-electric-blue-light"
        >
          Start Building
        </Link>
      </div>
    </CurvedSection>
  );
}
