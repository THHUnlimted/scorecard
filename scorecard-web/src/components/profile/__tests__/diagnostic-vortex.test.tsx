import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { DiagnosticVortex } from "../diagnostic-vortex";

vi.mock("next/navigation", () => ({
  useRouter: vi.fn(() => ({ push: vi.fn() })),
}));

describe("DiagnosticVortex", () => {
  it("renders score arrow with current and potential", () => {
    renderWithProviders(
      <DiagnosticVortex
        currentScore={680}
        scorePotential={745}
        isLoading={false}
      />
    );

    expect(screen.getByText("Credit Diagnostic")).toBeInTheDocument();
    expect(screen.getByText("680")).toBeInTheDocument();
    expect(screen.getByText("745")).toBeInTheDocument();
    expect(screen.getByText(/dragging your score down/)).toBeInTheDocument();
  });
});
