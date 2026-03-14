"use client";

import { forwardRef } from "react";

type CardVariant = "light" | "dark" | "blue";

const variantStyles: Record<
  CardVariant,
  { card: string; dot: string; pill: string; label: string }
> = {
  light: {
    card: "bg-white text-black border border-gray-200",
    dot: "bg-gray-300",
    pill: "bg-gray-100 text-black",
    label: "text-gray-400",
  },
  dark: {
    card: "bg-slate-600 text-white",
    dot: "bg-white/30",
    pill: "bg-white/20 text-white",
    label: "text-white/50",
  },
  blue: {
    card: "bg-electric-blue text-white",
    dot: "bg-white/30",
    pill: "bg-white/20 text-white",
    label: "text-white/50",
  },
};

interface FloatingCreditCardProps {
  variant?: CardVariant;
  score?: number;
  label?: string;
  className?: string;
}

const FloatingCreditCard = forwardRef<HTMLDivElement, FloatingCreditCardProps>(
  ({ variant = "light", score, label, className = "" }, ref) => {
    const styles = variantStyles[variant];
    return (
      <div
        ref={ref}
        className={`w-48 rounded-2xl p-4 shadow-xl ${styles.card} ${className}`}
        aria-hidden="true"
      >
        {/* Chip */}
        <div className="mb-3 h-6 w-8 rounded bg-amber-gold/80" />

        {/* Dots row */}
        <div className="mb-3 flex gap-1">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className={`h-1.5 w-1.5 rounded-full ${styles.dot}`} />
          ))}
        </div>

        {/* Score pill */}
        {score != null && (
          <div
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${styles.pill}`}
          >
            <span className="h-1.5 w-1.5 rounded-full bg-green-400" />
            {score}
          </div>
        )}

        {/* Label */}
        {label && (
          <p className={`mt-2 text-[10px] font-medium uppercase tracking-wider ${styles.label}`}>
            {label}
          </p>
        )}
      </div>
    );
  }
);

FloatingCreditCard.displayName = "FloatingCreditCard";

export default FloatingCreditCard;
