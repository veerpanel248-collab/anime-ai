import { describe, expect, it } from "vitest";
import {
  FALLBACK_RESOLUTIONS,
  FALLBACK_STYLES,
  PROCESSING_STAGES,
  formatBytes,
  formatDuration,
} from "../styles";

describe("styles and formatting helpers", () => {
  it("contains all 10 anime presets with unique ids", () => {
    expect(FALLBACK_STYLES).toHaveLength(10);
    const ids = new Set(FALLBACK_STYLES.map((s) => s.id));
    expect(ids.size).toBe(10);
    expect(ids.has("japanese-anime")).toBe(true);
    expect(ids.has("studio-ghibli")).toBe(true);
    expect(ids.has("cyberpunk-anime")).toBe(true);
  });

  it("gates 1440p and 2160p 4K behind Premium", () => {
    const byId = Object.fromEntries(FALLBACK_RESOLUTIONS.map((r) => [r.id, r]));
    expect(byId["720p"].premium).toBe(false);
    expect(byId["1080p"].premium).toBe(false);
    expect(byId["1440p"].premium).toBe(true);
    expect(byId["2160p"].premium).toBe(true);
    expect(byId["2160p"].width).toBe(3840);
    expect(byId["2160p"].height).toBe(2160);
  });

  it("defines 9 sequential processing stages", () => {
    expect(PROCESSING_STAGES).toHaveLength(9);
    expect(PROCESSING_STAGES.map((s) => s.index)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(PROCESSING_STAGES[8].label).toBe("Download ready");
  });

  it("formats byte sizes cleanly", () => {
    expect(formatBytes(0)).toBe("0 MB");
    expect(formatBytes(null)).toBe("0 MB");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(1024 * 1024 * 12.5)).toBe("12.5 MB");
  });

  it("formats durations as m:ss", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(65)).toBe("1:05");
    expect(formatDuration(125.9)).toBe("2:05");
    expect(formatDuration(null)).toBe("0:00");
  });
});
