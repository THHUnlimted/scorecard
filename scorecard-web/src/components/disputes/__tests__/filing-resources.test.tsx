import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect } from "vitest";
import { FilingResources } from "../filing-resources";

describe("FilingResources", () => {
  it("renders collapsed by default", () => {
    render(<FilingResources />);
    expect(screen.getByText("Filing Resources")).toBeInTheDocument();
    expect(screen.queryByText("File Online")).not.toBeInTheDocument();
  });

  it("expands on click to show bureau links", async () => {
    const user = userEvent.setup();
    render(<FilingResources />);
    await user.click(screen.getByText("Filing Resources"));
    const fileOnlineLinks = screen.getAllByText("File Online");
    expect(fileOnlineLinks).toHaveLength(3);
  });

  it("renders external links with correct attributes", async () => {
    const user = userEvent.setup();
    render(<FilingResources />);
    await user.click(screen.getByText("Filing Resources"));
    const fileOnlineLinks = screen.getAllByText("File Online");
    for (const link of fileOnlineLinks) {
      expect(link).toHaveAttribute("target", "_blank");
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  });
});
