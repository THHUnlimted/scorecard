"use client";

import { useRef, useEffect } from "react";
import gsap from "gsap";
import { useReducedMotion } from "@/hooks/use-reduced-motion";

const screens = [
  { label: "Payment History", value: "98%", color: "bg-green-400" },
  { label: "Credit Utilization", value: "12%", color: "bg-electric-blue" },
  { label: "Credit Age", value: "7.2 yrs", color: "bg-amber-gold" },
  { label: "Credit Mix", value: "Good", color: "bg-purple-400" },
  { label: "New Inquiries", value: "2", color: "bg-cyan-accent" },
];

interface SimulatorPhoneProps {
  active?: boolean;
}

export default function SimulatorPhone({ active = false }: SimulatorPhoneProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const tlRef = useRef<gsap.core.Timeline | null>(null);
  const reducedMotion = useReducedMotion();

  useEffect(() => {
    if (!active || !scrollRef.current || reducedMotion) return;

    const ctx = gsap.context(() => {
      tlRef.current = gsap.timeline({ repeat: -1, yoyo: true, delay: 0.5 });
      tlRef.current.to(scrollRef.current, {
        y: -(screens.length - 2) * 80,
        duration: screens.length * 1.5,
        ease: "power1.inOut",
      });
    }, scrollRef);

    return () => {
      ctx.revert();
      tlRef.current = null;
    };
  }, [active, reducedMotion]);

  return (
    <div className="mx-auto w-[260px] rounded-[36px] border-4 border-gray-800 bg-black p-2 shadow-2xl">
      {/* Notch */}
      <div className="mx-auto mb-2 h-5 w-24 rounded-b-xl bg-gray-800" />

      {/* Screen */}
      <div className="h-[360px] overflow-hidden rounded-[28px] bg-gray-900 p-4">
        <p className="mb-3 text-xs font-semibold text-white/60">
          Score Simulator
        </p>
        <div ref={scrollRef}>
          {screens.map((s, i) => (
            <div key={i} className="mb-3 rounded-xl bg-white/10 p-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-white/80">{s.label}</span>
                <span className="text-sm font-bold text-white">{s.value}</span>
              </div>
              <div className="mt-2 h-1.5 rounded-full bg-white/10">
                <div className={`h-1.5 w-2/3 rounded-full ${s.color}`} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
