import type { ReactNode } from "react";

interface TimelineContainerProps {
  "aria-label": string;
  className?: string;
  children: ReactNode;
}

/**
 * Ordered list wrapper for timeline items with aria-label for accessibility.
 */
export function TimelineContainer({
  "aria-label": ariaLabel,
  className,
  children,
}: TimelineContainerProps) {
  return (
    <ol className={className ?? "relative ml-1.5"} role="list" aria-label={ariaLabel}>
      {children}
    </ol>
  );
}
