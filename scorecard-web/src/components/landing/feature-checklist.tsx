type ChecklistVariant = "light" | "dark";

const variantStyles: Record<ChecklistVariant, { text: string; badge: string }> = {
  light: { text: "text-gray-700", badge: "bg-electric-blue text-white" },
  dark: { text: "text-white/80", badge: "bg-cyan-accent text-navy" },
};

interface FeatureChecklistProps {
  items: string[];
  variant: ChecklistVariant;
}

export default function FeatureChecklist({ items, variant }: FeatureChecklistProps) {
  const styles = variantStyles[variant];
  return (
    <ul className="space-y-3">
      {items.map((item) => (
        <li key={item} className={`flex items-center gap-2 text-sm ${styles.text}`}>
          <span
            className={`flex h-5 w-5 items-center justify-center rounded-full text-xs ${styles.badge}`}
          >
            &#10003;
          </span>
          {item}
        </li>
      ))}
    </ul>
  );
}
