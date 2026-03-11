interface CreditFactorRowProps {
  name: string;
  impact: "high" | "medium" | "low";
  grade: "A" | "B" | "C" | "D" | "F";
}

const impactStyles: Record<string, string> = {
  high: "bg-[#d4edda] text-[#155724]",
  medium: "bg-[#fff3cd] text-[#856404]",
  low: "bg-[#d1ecf1] text-[#0c5460]",
};

const gradeColors: Record<string, string> = {
  A: "text-[#22AA44]",
  B: "text-[#88CC44]",
  C: "text-[#DDAA00]",
  D: "text-[#DD8800]",
  F: "text-[#DD4444]",
};

export function CreditFactorRow({ name, impact, grade }: CreditFactorRowProps) {
  return (
    <div className="flex items-center gap-3 py-3.5 border-b border-[#f0f0f0]">
      <span className="text-sm text-[#333] flex-1">{name}</span>
      <span
        className={`text-[11px] font-bold tracking-[0.5px] px-2.5 py-[3px] rounded-[10px] ${impactStyles[impact]}`}
      >
        {impact.toUpperCase()}
      </span>
      <span
        className={`font-display font-[800] text-lg w-7 text-center ${gradeColors[grade]}`}
      >
        {grade}
      </span>
    </div>
  );
}
