"use client";

import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { ScrollToPlugin } from "gsap/ScrollToPlugin";
import LandingNav from "./landing-nav";
import LandingHero from "./landing-hero";
import LandingDiagnostic from "./landing-diagnostic";
import LandingSimulator from "./landing-simulator";
import LandingDisputes from "./landing-disputes";
import LandingCards from "./landing-cards";
import LandingStats from "./landing-stats";
import LandingCTA from "./landing-cta";
import LandingFooter from "./landing-footer";

// Central GSAP plugin registration
gsap.registerPlugin(ScrollTrigger, ScrollToPlugin);

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gray-1">
      <LandingNav />
      <LandingHero />
      <LandingDiagnostic />
      <LandingSimulator />
      <LandingDisputes />
      <LandingCards />
      <LandingStats />
      <LandingCTA />
      <LandingFooter />
    </div>
  );
}
