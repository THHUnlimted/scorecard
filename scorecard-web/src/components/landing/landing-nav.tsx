"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { scrollToSection } from "@/lib/scroll-utils";
import { SECTION_IDS } from "./landing-constants";

const sections = [
  { label: "Diagnostic", id: SECTION_IDS.DIAGNOSTIC },
  { label: "Simulator", id: SECTION_IDS.SIMULATOR },
  { label: "Disputes", id: SECTION_IDS.DISPUTES },
  { label: "Cards", id: SECTION_IDS.CARDS },
];

export default function LandingNav() {
  const [visible, setVisible] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);
  const lastScrollY = useRef(0);
  const rafId = useRef(0);

  useEffect(() => {
    const onScroll = () => {
      cancelAnimationFrame(rafId.current);
      rafId.current = requestAnimationFrame(() => {
        const y = window.scrollY;
        setVisible(y < 50 || y < lastScrollY.current);
        lastScrollY.current = y;
      });
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      cancelAnimationFrame(rafId.current);
    };
  }, []);

  return (
    <nav
      className={`
        fixed top-0 left-0 right-0 z-50
        transition-transform duration-300
        ${visible ? "translate-y-0" : "-translate-y-full"}
      `}
    >
      <div className="mx-3 mt-3 rounded-2xl border border-white/20 bg-white/70 px-6 py-3 shadow-lg backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <span className="text-lg font-bold text-black font-display">
            Scorecard
          </span>

          <div className="hidden items-center gap-6 md:flex">
            {sections.map((s) => (
              <button
                key={s.id}
                onClick={() => scrollToSection(s.id)}
                className="text-sm font-medium text-gray-600 transition-colors hover:text-black"
              >
                {s.label}
              </button>
            ))}
            <Link
              href="/sign-in"
              className="text-sm font-medium text-gray-600 transition-colors hover:text-black"
            >
              Log In
            </Link>
            <button
              onClick={() => scrollToSection(SECTION_IDS.CTA)}
              className="rounded-full bg-electric-blue px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-electric-blue-light"
            >
              Get Started
            </button>
          </div>

          <button
            className="flex flex-col gap-1 md:hidden"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-expanded={menuOpen}
            aria-label="Toggle menu"
          >
            <span className="block h-0.5 w-5 bg-black" />
            <span className="block h-0.5 w-5 bg-black" />
            <span className="block h-0.5 w-5 bg-black" />
          </button>
        </div>
      </div>

      {menuOpen && (
        <div className="mx-3 mt-1 rounded-2xl border border-white/20 bg-white/90 p-4 shadow-lg backdrop-blur-xl md:hidden">
          {sections.map((s) => (
            <button
              key={s.id}
              onClick={() => {
                scrollToSection(s.id);
                setMenuOpen(false);
              }}
              className="block w-full py-2 text-left text-sm font-medium text-gray-600"
            >
              {s.label}
            </button>
          ))}
          <Link
            href="/sign-in"
            className="block w-full py-2 text-left text-sm font-medium text-gray-600"
          >
            Log In
          </Link>
          <button
            onClick={() => {
              scrollToSection(SECTION_IDS.CTA);
              setMenuOpen(false);
            }}
            className="mt-2 w-full rounded-full bg-electric-blue py-2 text-sm font-semibold text-white"
          >
            Get Started
          </button>
        </div>
      )}
    </nav>
  );
}
