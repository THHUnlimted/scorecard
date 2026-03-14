"use client";

const DIGIT_HEIGHT_PX = 64; // Must match h-16 (4rem at 16px base)

interface ComboScoreProps {
  digits: number[];
  triggered: boolean;
}

export default function ComboScore({ digits, triggered }: ComboScoreProps) {
  return (
    <div className="flex overflow-hidden" aria-label={`Score: ${digits.join("")}`}>
      {digits.map((digit, i) => (
        <div key={i} className="h-16 w-12 overflow-hidden">
          <div
            className="flex flex-col items-center transition-transform duration-700 ease-out"
            style={{
              transform: triggered
                ? `translateY(-${digit * DIGIT_HEIGHT_PX}px)`
                : "translateY(0)",
              transitionDelay: `${i * 200}ms`,
            }}
          >
            {Array.from({ length: 10 }, (_, n) => (
              <span
                key={n}
                className="flex h-16 w-12 items-center justify-center text-4xl font-bold text-black"
              >
                {n}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
