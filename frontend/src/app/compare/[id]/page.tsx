"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Columns2, Download, SlidersHorizontal, ArrowLeft } from "lucide-react";
import { ComparisonSlider } from "@/components/ComparisonSlider";
import { DemoBanner } from "@/components/DemoBanner";
import { api, getStoredToken } from "@/lib/api";
import { formatBytes, formatDuration } from "@/lib/styles";
import type { ConversionJob } from "@/lib/types";

export default function ComparePage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [job, setJob] = useState<ConversionJob | null>(null);
  const [mode, setMode] = useState<"slider" | "side-by-side">("slider");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getStoredToken()) {
      router.push(`/auth?next=${encodeURIComponent(`/compare/${params.id}`)}`);
      return;
    }
    api
      .getJob(params.id)
      .then(setJob)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load job."));
  }, [params.id, router]);

  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <div className="glass-card p-8 text-sm text-rose-200">{error}</div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 text-center text-sm text-slate-400">
        Loading comparison studio…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <Link
            href={`/jobs/${job.id}`}
            className="mb-2 inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-violet-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Processing Job
          </Link>
          <h1 className="text-3xl font-bold text-white">Before &amp; After Comparison</h1>
          <p className="mt-1 text-sm text-slate-400">
            {job.style_name} • {job.output_width}×{job.output_height} •{" "}
            {formatDuration(job.output_duration_seconds)} • {formatBytes(job.output_file_size_bytes)}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-xl border border-border bg-obsidian p-1">
            <button
              type="button"
              onClick={() => setMode("slider")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                mode === "slider" ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Slider
            </button>
            <button
              type="button"
              onClick={() => setMode("side-by-side")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                mode === "side-by-side"
                  ? "bg-violet-600 text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              <Columns2 className="h-3.5 w-3.5" />
              Side by Side
            </button>
          </div>
          <Link href={`/download/${job.id}`} className="btn-primary min-h-[38px] py-2">
            <Download className="h-4 w-4" />
            Download
          </Link>
        </div>
      </div>

      {job.is_demo_mode && (
        <div className="mb-6">
          <DemoBanner />
        </div>
      )}

      <div className="glass-card p-4 sm:p-6">
        <ComparisonSlider
          originalUrl={job.original_video_url}
          animeUrl={job.anime_video_url}
          originalPoster={job.preview_original_url}
          animePoster={job.preview_anime_url}
          isDemoMode={job.is_demo_mode}
          mode={mode}
        />
      </div>
    </div>
  );
}
