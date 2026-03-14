"use client";

import { useEffect, useRef, type RefObject } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useReducedMotion } from "./use-reduced-motion";

gsap.registerPlugin(ScrollTrigger);

/**
 * Manages a GSAP context scoped to a ref element.
 * Handles reduced-motion detection, context creation, and cleanup.
 *
 * @param scopeRef - Element ref to scope GSAP selectors to
 * @param setup - Animation setup function (runs inside gsap.context)
 * @param onReducedMotion - Optional fallback when reduced motion is active
 */
export function useGsapContext(
  scopeRef: RefObject<HTMLElement | null>,
  setup: () => void,
  onReducedMotion?: () => void,
) {
  const reducedMotion = useReducedMotion();
  const setupRef = useRef(setup);
  setupRef.current = setup;
  const fallbackRef = useRef(onReducedMotion);
  fallbackRef.current = onReducedMotion;

  useEffect(() => {
    if (reducedMotion) {
      fallbackRef.current?.();
      return;
    }
    const ctx = gsap.context(() => setupRef.current(), scopeRef);
    return () => ctx.revert();
  }, [reducedMotion, scopeRef]);
}
