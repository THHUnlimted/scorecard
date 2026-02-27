import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RecalculationBanner } from "../recalculation-banner";

const mockRecalculation = {
  id: "recalc-1",
  user_id: "user-1",
  trigger_type: "score_change",
  trigger_data: null,
  status: "completed",
  diff_summary: { summary: "Score improved by 10 points" },
  new_path_id: "new-path-1",
  old_path_id: "old-path-1",
  error_message: null,
  created_at: "2024-06-01T00:00:00Z",
};

// Mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: vi.fn((key: string) => store[key] ?? null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value; }),
    removeItem: vi.fn((key: string) => { delete store[key]; }),
    clear: vi.fn(() => { store = {}; }),
    get length() { return Object.keys(store).length; },
    key: vi.fn((index: number) => Object.keys(store)[index] ?? null),
  };
})();

Object.defineProperty(globalThis, "localStorage", { value: localStorageMock, writable: true });

beforeEach(() => {
  localStorageMock.clear();
  vi.clearAllMocks();
});

describe("RecalculationBanner", () => {
  it("shows banner when not dismissed in localStorage", () => {
    render(
      <RecalculationBanner recalculation={mockRecalculation} pathId="path-1" />
    );
    expect(screen.getByText("Your path was updated")).toBeInTheDocument();
    expect(screen.getByText("Score improved by 10 points")).toBeInTheDocument();
  });

  it("hides banner when dismissed in localStorage", () => {
    localStorageMock.getItem.mockReturnValueOnce("true");
    render(
      <RecalculationBanner recalculation={mockRecalculation} pathId="path-1" />
    );
    expect(screen.queryByText("Your path was updated")).not.toBeInTheDocument();
  });

  it("dismisses banner on button click", async () => {
    const user = userEvent.setup();
    render(
      <RecalculationBanner recalculation={mockRecalculation} pathId="path-1" />
    );
    const dismissBtn = screen.getByRole("button", { name: /dismiss/i });
    await user.click(dismissBtn);
    expect(screen.queryByText("Your path was updated")).not.toBeInTheDocument();
    expect(localStorageMock.setItem).toHaveBeenCalledWith(
      "recalc-dismissed-path-1-recalc-1",
      "true"
    );
  });
});
