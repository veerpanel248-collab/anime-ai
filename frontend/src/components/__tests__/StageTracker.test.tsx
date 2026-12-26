import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StageTracker } from "../StageTracker";

describe("StageTracker", () => {
  it("renders all 9 processing stages", () => {
    render(<StageTracker currentStage={4} status="processing" />);
    expect(screen.getByText("Stage 1/9")).toBeInTheDocument();
    expect(screen.getByText("Stage 9/9")).toBeInTheDocument();
    expect(screen.getByText("Applying anime transformation")).toBeInTheDocument();
    expect(screen.getByText("AI upscaling to selected resolution")).toBeInTheDocument();
    expect(screen.getByText("Download ready")).toBeInTheDocument();
  });

  it("highlights failed stage distinctly", () => {
    const { container } = render(<StageTracker currentStage={3} status="failed" />);
    expect(container.innerHTML).toContain("border-rose-500/50");
  });

  it("marks all stages completed when status is completed", () => {
    const { container } = render(<StageTracker currentStage={9} status="completed" />);
    const emeraldCards = container.querySelectorAll(".border-emerald-500\\/35");
    expect(emeraldCards.length).toBe(9);
  });
});
