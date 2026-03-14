import gsap from "gsap";
import { ScrollToPlugin } from "gsap/ScrollToPlugin";

gsap.registerPlugin(ScrollToPlugin);

export function scrollToSection(id: string) {
  const el = document.getElementById(id);
  if (!el) return;
  gsap.to(window, {
    duration: 1,
    scrollTo: { y: el, offsetY: 80 },
    ease: "power2.inOut",
  });
}
