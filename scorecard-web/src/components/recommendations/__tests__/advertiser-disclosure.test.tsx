import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { AdvertiserDisclosure } from "../advertiser-disclosure";

describe("AdvertiserDisclosure", () => {
  it("renders disclosure header text", () => {
    render(<AdvertiserDisclosure />);
    expect(screen.getByText("Advertiser Disclosure")).toBeInTheDocument();
  });

  it("body text is visible by default (expanded)", () => {
    render(<AdvertiserDisclosure />);
    expect(
      screen.getByText(/Some of the card offers/i)
    ).toBeInTheDocument();
  });

  it("toggles collapse on click", () => {
    render(<AdvertiserDisclosure />);
    const toggle = screen.getByRole("button");
    fireEvent.click(toggle);
    expect(screen.queryByText(/Some of the card offers/i)).not.toBeInTheDocument();
    fireEvent.click(toggle);
    expect(screen.getByText(/Some of the card offers/i)).toBeInTheDocument();
  });
});
