"use client";

interface ApprovalBadgeProps {
  level: "Outstanding" | "Very Good" | "Good" | "Fair" | "Low Match";
}

const badgeStyles: Record<string, string> = {
  Outstanding:
    "bg-gradient-to-r from-emerald-500 to-emerald-400 text-white shadow-sm shadow-emerald-500/25",
  "Very Good":
    "bg-gradient-to-r from-electric-blue to-electric-blue-light text-white shadow-sm shadow-electric-blue/25",
  Good: "bg-gradient-to-r from-amber-gold to-amber-gold-light text-white shadow-sm shadow-amber-gold/25",
  Fair: "bg-gradient-to-r from-gray-400 to-gray-350 text-white shadow-sm",
  "Low Match":
    "bg-gradient-to-r from-red-500 to-red-400 text-white shadow-sm shadow-red-500/25",
};

export function ApprovalBadge({ level }: ApprovalBadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-wider ${badgeStyles[level] ?? "bg-gray-400 text-white"}`}
      aria-label={`Approval level: ${level}`}
    >
      {level}
    </span>
  );
}
