"use client";

import type { ReactNode, Ref } from "react";

type Variant = "light" | "dark" | "gray";

const variantStyles: Record<Variant, string> = {
  light: "bg-white text-black",
  dark: "bg-navy text-white",
  gray: "bg-gray-1 text-black",
};

interface CurvedSectionProps {
  ref?: Ref<HTMLElement>;
  variant: Variant;
  id?: string;
  children: ReactNode;
  className?: string;
}

export default function CurvedSection({
  ref,
  variant,
  id,
  children,
  className = "",
}: CurvedSectionProps) {
  return (
    <section
      ref={ref}
      id={id}
      className={`
        mx-3 -mt-5 overflow-hidden
        rounded-section md:rounded-section-md sm:rounded-section-sm
        shadow-lg
        ${variantStyles[variant]}
        ${className}
      `}
    >
      <div className="mx-auto max-w-6xl px-6 py-20 md:px-10 lg:px-16">
        {children}
      </div>
    </section>
  );
}
