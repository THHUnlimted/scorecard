interface TimelineConnectorProps {
  className?: string;
}

/**
 * Vertical connector line between timeline items.
 * Defaults to the same styling used in the dispute timeline.
 */
export function TimelineConnector({ className }: TimelineConnectorProps) {
  return (
    <div
      className={className ?? "absolute left-[6px] top-5 bottom-0 w-0.5 bg-gray-200"}
      aria-hidden="true"
    />
  );
}
