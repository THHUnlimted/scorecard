import type { ReactNode } from "react";
import type { DotVariant } from "./types";
import { TimelineDot } from "./timeline-dot";
import { TimelineConnector } from "./timeline-connector";

interface TimelineItemProps {
  dotVariant: DotVariant;
  dotColor: string;
  pulsing?: boolean;
  /** Whether to show the connector line below this item */
  showConnector?: boolean;
  children: ReactNode;
}

/**
 * Single timeline item wrapper: dot + optional connector + content slot.
 */
export function TimelineItem({
  dotVariant,
  dotColor,
  pulsing,
  showConnector = true,
  children,
}: TimelineItemProps) {
  return (
    <li className="relative pb-6 last:pb-0">
      {showConnector && <TimelineConnector />}
      <div className="flex items-start gap-3">
        <TimelineDot variant={dotVariant} colorClass={dotColor} pulsing={pulsing} />
        <div className="flex-1 min-w-0">{children}</div>
      </div>
    </li>
  );
}
