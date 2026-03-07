"use client";

interface ApprovalBadgeProps {
  level: "Outstanding" | "Very Good" | "Good" | "Fair" | "Low Match";
}

const badgeStyles: Record<string, string> = {
  Outstanding: "bg-green-500 text-white",
  "Very Good": "bg-electric-blue text-white",
  Good: "bg-amber-gold text-white",
  Fair: "bg-gray-400 text-white",
  "Low Match": "bg-red-400 text-white",
};

export function ApprovalBadge({ level }: ApprovalBadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide ${badgeStyles[level] ?? "bg-gray-400 text-white"}`}
      aria-label={`Approval level: ${level}`}
    >
      {level}
    </span>
  );
}
