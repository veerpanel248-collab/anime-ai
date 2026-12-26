"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { MoveHorizontal } from "lucide-react";

interface ComparisonSliderProps {
  originalUrl: string | null;
  animeUrl: string | null;
  originalPoster?: string | null;
  animePoster?: string | null;
  isDemoMode?: boolean;
  mode?: "slider" | "side-by-side";
}

export function ComparisonSlider({
  originalUrl,
  animeUrl,
  originalPoster,
  animePoster,
  isDemoMode = false,
  mode = "slider",
}: ComparisonSliderProps) {
  const [split, setSplit] = useState(50);
  const [dragging, setDragging] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const origVideoRef = useRef<HTMLVideoElement>(null);
  const animeVideoRef = useRef<HTMLVideoElement>(null);

  const syncPlay = useCallback(() => {
    const a = origVideoRef.current;
    const b = animeVideoRef.current;
    if (a && b) {
      b.currentTime = a.currentTime;
      if (!a.paused) {
        b.play().catch(() => {});
      }
    }
  }, []);

  const syncPause = useCallback(() => {
    animeVideoRef.current?.pause();
  }, []);

  const syncSeek = useCallback(() => {
    if (origVideoRef.current && animeVideoRef.current) {
      animeVideoRef.current.currentTime = origVideoRef.current.currentTime;
    }
  }, []);

  const updateFromClientX = useCallback((clientX: number) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setSplit(Math.max(0, Math.min(100, pct)));
  }, []);

  useEffect(() => {
    if (!dragging) return;
    const onMove = (e: MouseEvent | TouchEvent) => {
      const clientX = "touches" in e ? e.touches[0].clientX : e.clientX;
      updateFromClientX(clientX);
    };
    const onUp = () => setDragging(false);
    window.addEventListener("mousemove", onMove);
    window.addEventListener("touchmove", onMove, { passive: true });
    window.addEventListener("mouseup", onUp);
    window.addEventListener("touchend", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("touchmove", onMove);
      window.removeEventListener("mouseup", onUp);
      window.removeEventListener("touchend", onUp);
    };
  }, [dragging, updateFromClientX]);

  if (mode === "side-by-side") {
    return (
      <div className="grid gap-4 md:grid-cols-2">
        <div className="glass-card overflow-hidden p-3">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-300">
            <span>Original Video</span>
            <span className="rounded-md bg-slate-700/60 px-2 py-0.5">Source</span>
          </div>
          {originalUrl ? (
            <video
              ref={origVideoRef}
              src={originalUrl}
              poster={originalPoster || undefined}
              controls
              playsInline
              onPlay={syncPlay}
              onPause={syncPause}
              onSeeked={syncSeek}
              className="aspect-video w-full rounded-xl bg-black object-contain"
            />
          ) : (
            <div className="flex aspect-video items-center justify-center rounded-xl bg-black/60 text-sm text-slate-500">
              Original preview unavailable
            </div>
          )}
        </div>

        <div className="glass-card overflow-hidden p-3">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-300">
            <span>Anime Output</span>
            <span
              className={`rounded-md px-2 py-0.5 ${
                isDemoMode
                  ? "bg-amber-500/20 text-amber-200"
                  : "bg-violet-500/25 text-violet-200"
              }`}
            >
              {isDemoMode ? "Demo Filter" : "AI Anime"}
            </span>
          </div>
          {animeUrl ? (
            <video
              ref={animeVideoRef}
              src={animeUrl}
              poster={animePoster || undefined}
              controls
              muted
              playsInline
              className="aspect-video w-full rounded-xl bg-black object-contain"
            />
          ) : (
            <div className="flex aspect-video items-center justify-center rounded-xl bg-black/60 text-sm text-slate-500">
              Converted preview unavailable
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div
        ref={containerRef}
        className="relative aspect-video w-full select-none overflow-hidden rounded-2xl border border-border bg-black"
        onMouseDown={(e) => {
          setDragging(true);
          updateFromClientX(e.clientX);
        }}
        onTouchStart={(e) => {
          setDragging(true);
          updateFromClientX(e.touches[0].clientX);
        }}
      >
        {animeUrl ? (
          <video
            ref={animeVideoRef}
            src={animeUrl}
            poster={animePoster || undefined}
            muted
            loop
            playsInline
            className="absolute inset-0 h-full w-full object-contain"
          />
        ) : animePoster ? (
          <img
            src={animePoster}
            alt="Anime output frame"
            className="absolute inset-0 h-full w-full object-contain"
          />
        ) : null}

        <div
          className="absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}
        >
          {originalUrl ? (
            <video
              ref={origVideoRef}
              src={originalUrl}
              poster={originalPoster || undefined}
              loop
              playsInline
              onPlay={syncPlay}
              onPause={syncPause}
              onSeeked={syncSeek}
              className="absolute inset-0 h-full w-full object-contain"
            />
          ) : originalPoster ? (
            <img
              src={originalPoster}
              alt="Original frame"
              className="absolute inset-0 h-full w-full object-contain"
            />
          ) : null}
        </div>

        <span className="pointer-events-none absolute left-3 top-3 rounded-lg bg-black/65 px-2.5 py-1 text-xs font-semibold text-white backdrop-blur">
          Original
        </span>
        <span
          className={`pointer-events-none absolute right-3 top-3 rounded-lg px-2.5 py-1 text-xs font-semibold backdrop-blur ${
            isDemoMode
              ? "bg-amber-600/80 text-white"
              : "bg-violet-600/80 text-white"
          }`}
        >
          {isDemoMode ? "Demo Filter" : "Anime AI"}
        </span>

        <div
          className="pointer-events-none absolute inset-y-0 w-0.5 bg-white/90 shadow-lg"
          style={{ left: `${split}%` }}
        >
          <div className="absolute left-1/2 top-1/2 flex h-10 w-10 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-violet-600 text-white shadow-glow">
            <MoveHorizontal className="h-4 w-4" />
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 px-1">
        <button
          type="button"
          onClick={() => {
            const a = origVideoRef.current;
            const b = animeVideoRef.current;
            if (!a || !b) return;
            if (a.paused) {
              b.currentTime = a.currentTime;
              a.play().catch(() => {});
              b.play().catch(() => {});
            } else {
              a.pause();
              b.pause();
            }
          }}
          className="btn-secondary min-h-[38px] px-4 py-1.5 text-xs"
        >
          Play / Pause Both
        </button>

        <div className="flex min-w-[200px] flex-1 items-center gap-3 text-xs text-slate-400">
          <span>Original</span>
          <input
            type="range"
            min={0}
            max={100}
            value={Math.round(split)}
            onChange={(e) => setSplit(Number(e.target.value))}
            aria-label="Before and after comparison slider"
            className="h-2 flex-1 cursor-pointer appearance-none rounded-full bg-border accent-violet-500"
          />
          <span>Anime ({Math.round(split)}%)</span>
        </div>
      </div>
    </div>
  );
}
