import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { PreferenceToggle } from "../preference-toggle";

describe("PreferenceToggle", () => {
  it("renders label and description", () => {
    render(
      <PreferenceToggle
        label="Test Label"
        description="Test description"
        enabled={false}
        onChange={() => {}}
      />
    );
    expect(screen.getByText("Test Label")).toBeInTheDocument();
    expect(screen.getByText("Test description")).toBeInTheDocument();
  });

  it("shows on state with aria-checked=true", () => {
    render(
      <PreferenceToggle label="Toggle" enabled={true} onChange={() => {}} />
    );
    const toggle = screen.getByRole("switch");
    expect(toggle).toHaveAttribute("aria-checked", "true");
  });

  it("shows off state with aria-checked=false", () => {
    render(
      <PreferenceToggle label="Toggle" enabled={false} onChange={() => {}} />
    );
    const toggle = screen.getByRole("switch");
    expect(toggle).toHaveAttribute("aria-checked", "false");
  });

  it("calls onChange with toggled value on click", async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(
      <PreferenceToggle label="Toggle" enabled={false} onChange={onChange} />
    );
    await user.click(screen.getByRole("switch"));
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it("does not call onChange when disabled", async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(
      <PreferenceToggle
        label="Toggle"
        enabled={true}
        onChange={onChange}
        disabled={true}
      />
    );
    await user.click(screen.getByRole("switch"));
    expect(onChange).not.toHaveBeenCalled();
  });
});
