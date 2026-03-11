"use client";

import { useRouter } from "next/navigation";
import { toast } from "sonner";

const chips = [
  { label: "Calendar", action: "toast" as const },
  { label: "Goals", action: "nav" as const, href: "/credit-builder/diagnostic" },
  { label: "Simulator", action: "nav" as const, href: "/credit-builder/paths" },
  { label: "Upgrade", action: "toast" as const },
];

export function CreditManagerChips() {
  const router = useRouter();

  return (
    <div>
      <h2 className="font-display font-[800] text-[20px] mb-3">Credit Manager</h2>
      <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide" style={{ scrollbarWidth: "none" }}>
        {chips.map((chip, i) => (
          <button
            key={chip.label}
            onClick={() => {
              if (chip.action === "nav" && chip.href) {
                router.push(chip.href);
              } else {
                toast("Coming soon");
              }
            }}
            className={`px-4 py-2 rounded-[20px] text-[13px] font-medium whitespace-nowrap border-[1.5px] transition-colors ${
              i === 0
                ? "bg-black text-white border-black"
                : "bg-transparent text-[#333] border-[#ccc] hover:border-[#999]"
            }`}
          >
            {chip.label}
          </button>
        ))}
      </div>
    </div>
  );
}
