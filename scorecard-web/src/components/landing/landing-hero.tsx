"use client";

import { useRef } from "react";
import gsap from "gsap";
import { useGsapContext } from "@/hooks/use-gsap-context";
import FloatingCreditCard from "./floating-credit-card";
import { scrollToSection } from "@/lib/scroll-utils";
import { SECTION_IDS } from "./landing-constants";
import Link from "next/link";

const cards = [
  { variant: "light" as const, score: 742, label: "Excellent", className: "top-20 left-[5%]" },
  { variant: "dark" as const, score: 680, label: "Good", className: "top-40 left-[15%]" },
  { variant: "blue" as const, score: 710, label: "Very Good", className: "top-16 right-[15%]" },
  { variant: "light" as const, score: 695, label: "Good", className: "top-48 right-[5%]" },
  { variant: "dark" as const, score: 758, label: "Excellent", className: "bottom-32 left-[8%] hidden lg:block" },
  { variant: "blue" as const, score: 720, label: "Very Good", className: "bottom-24 right-[10%] hidden lg:block" },
];

export default function LandingHero() {
  const sectionRef = useRef<HTMLElement>(null);
  const cardRefs = useRef<(HTMLDivElement | null)[]>([]);

  useGsapContext(sectionRef, () => {
    const validCards = cardRefs.current.filter(Boolean);
    gsap.set(validCards, { opacity: 0, y: 40 });
    gsap.to(validCards, {
      opacity: 1,
      y: 0,
      duration: 0.8,
      stagger: 0.15,
      ease: "power2.out",
      delay: 0.3,
    });

    validCards.forEach((card, i) => {
      gsap.to(card, {
        y: (i % 2 === 0 ? -80 : -120),
        ease: "none",
        scrollTrigger: {
          trigger: sectionRef.current,
          start: "top top",
          end: "bottom top",
          scrub: 1.5,
        },
      });
    });
  });

  return (
    <section
      ref={sectionRef}
      id={SECTION_IDS.HERO}
      className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-6 pt-24 pb-16"
    >
      {cards.map((card, i) => (
        <FloatingCreditCard
          key={i}
          ref={(el) => { cardRefs.current[i] = el; }}
          variant={card.variant}
          score={card.score}
          label={card.label}
          className={`absolute ${card.className}`}
        />
      ))}

      <div className="relative z-10 text-center">
        <h1 className="mb-4 text-5xl font-bold leading-tight text-black md:text-6xl lg:text-7xl font-display">
          Your score.
          <br />
          <span className="text-electric-blue">Decoded.</span>
        </h1>
        <p className="mx-auto mb-8 max-w-lg text-lg text-gray-600">
          AI-powered credit diagnostics, personalized improvement paths, and
          real-time score simulation — all in one place.
        </p>
        <div className="flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          <Link
            href="/sign-up"
            className="rounded-full bg-electric-blue px-8 py-3 text-sm font-semibold text-white shadow-lg transition-colors hover:bg-electric-blue-light"
          >
            Start Free
          </Link>
          <button
            onClick={() => scrollToSection(SECTION_IDS.DIAGNOSTIC)}
            className="rounded-full border border-black/10 bg-white px-8 py-3 text-sm font-semibold text-black transition-colors hover:bg-gray-50"
          >
            See It Work
          </button>
        </div>
      </div>
    </section>
  );
}
