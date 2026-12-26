import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DemoBanner } from "../DemoBanner";

describe("DemoBanner", () => {
  it("renders clear non-AI disclosure with default message", () => {
    render(<DemoBanner />);
    expect(screen.getByText(/Demo Mode Active — Not Real AI Conversion/i)).toBeInTheDocument();
    expect(screen.getByText(/FAL_KEY/i)).toBeInTheDocument();
  });

  it("renders custom backend banner copy when provided", () => {
    render(<DemoBanner message="Custom preview warning copy." />);
    expect(screen.getByText("Custom preview warning copy.")).toBeInTheDocument();
  });
});
