"use client";

import styles from "@/styles/vortex.module.css";

interface VortexCardProps {
  variant: "blue" | "amber" | "purple" | "navy";
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
}

export function VortexCard({
  variant,
  children,
  className,
  onClick,
}: VortexCardProps) {
  return (
    <div
      className={`${styles.vortexCard} ${styles[variant]} ${className ?? ""}`}
      onClick={onClick}
      role={onClick ? "button" : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={
        onClick
          ? (e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onClick();
              }
            }
          : undefined
      }
    >
      <div className={styles.cardBg} aria-hidden="true" />
      <div className={styles.cardContent}>{children}</div>
    </div>
  );
}
