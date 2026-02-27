export type DotVariant = "filled" | "progress" | "empty";

export interface TimelineItemData {
  id: string;
  label: string;
  description?: string;
  dotVariant: DotVariant;
  dotColor: string;
  timestamp?: string;
  terminal?: boolean;
}
