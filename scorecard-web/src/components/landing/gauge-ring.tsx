"use client";

import { useId } from "react";

interface GaugeRingProps {
  percentage: number;
  triggered: boolean;
  size?: number;
  strokeWidth?: number;
}

export default function GaugeRing({
  percentage,
  triggered,
  size = 200,
  strokeWidth = 12,
}: GaugeRingProps) {
  const gradientId = useId();
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (percentage / 100) * circumference;

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      className="rotate-[-90deg]"
      role="img"
      aria-label={`Score gauge at ${percentage}%`}
    >
      <defs>
        <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#0040FF" />
          <stop offset="100%" stopColor="#00D4FF" />
        </linearGradient>
      </defs>

      {/* Background track */}
      <circle
        cx={size / 2}
        cy={size / 2}
        r={radius}
        fill="none"
        stroke="#E8E8EA"
        strokeWidth={strokeWidth}
      />

      {/* Filled arc */}
      <circle
        cx={size / 2}
        cy={size / 2}
        r={radius}
        fill="none"
        stroke={`url(#${gradientId})`}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={triggered ? offset : circumference}
        style={{
          transition: "stroke-dashoffset 1.5s ease-out",
        }}
      />
    </svg>
  );
}
