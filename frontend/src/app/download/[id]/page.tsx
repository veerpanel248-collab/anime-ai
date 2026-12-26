"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Columns2,
  Download,
  Film,
  HardDrive,
  Volume2,
  VolumeX,
  Clock,
} from "lucide-react";
import { DemoBanner } from "@/components/DemoBanner";
import { api, getStoredToken } from "@/lib/api";
import { formatBytes, formatDuration } from "@/lib/styles";
import type { ConversionJob } from "@/lib/types";

export default function DownloadPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [job, setJob] = useState<ConversionJob | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getStoredToken()) {
      router.push(`/auth?next=${encodeURIComponent(`/download/${params.id}`)}`);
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
      <div className="mx-auto max-w-4xl px-4 py-16 text-center text-sm text-slate-400">
        Preparing download options…
      </div>
    );
  }

  const mainUrl = job.download_urls?.main;
  const mutedUrl = job.download_urls?.no_audio;
  const alt1080pUrl = job.download_urls?.["1080p"];

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5" />
            <span>{job.is_demo_mode ? "Demo Preview Ready" : "Conversion Ready"}</span>
          </div>
          <h1 className="mt-2 text-3xl font-bold text-white">Download Your Anime Video</h1>
          <p className="mt-1 text-sm text-slate-400">
            Style: {job.style_name} • Output format: MP4 (H.264 / AAC)
          </p>
        </div>
        <Link href={`/compare/${job.id}`} className="btn-secondary">
          <Columns2 className="h-4 w-4" />
          Compare Before / After
        </Link>
      </div>

      {job.is_demo_mode && (
        <div className="mb-6">
          <DemoBanner />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="glass-card p-4 lg:col-span-2">
          {job.anime_video_url ? (
            <video
              src={job.anime_video_url}
              poster={job.preview_anime_url || undefined}
              controls
              playsInline
              className="aspect-video w-full rounded-xl bg-black object-contain"
            />
          ) : (
            <div className="flex aspect-video items-center justify-center rounded-xl bg-black/60 text-sm text-slate-400">
              Preview unavailable or expired.
            </div>
          )}

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-border bg-obsidian/60 p-3">
              <p className="flex items-center gap-1 text-[11px] text-slate-400">
                <Film className="h-3.5 w-3.5 text-violet-400" />
                Resolution
              </p>
              <p className="mt-1 text-sm font-semibold text-white">
                {job.output_width}×{job.output_height}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-obsidian/60 p-3">
              <p className="flex items-center gap-1 text-[11px] text-slate-400">
                <HardDrive className="h-3.5 w-3.5 text-violet-400" />
                File Size
              </p>
              <p className="mt-1 text-sm font-semibold text-white">
                {formatBytes(job.output_file_size_bytes)}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-obsidian/60 p-3">
              <p className="flex items-center gap-1 text-[11px] text-slate-400">
                <Clock className="h-3.5 w-3.5 text-violet-400" />
                Duration
              </p>
              <p className="mt-1 text-sm font-semibold text-white">
                {formatDuration(job.output_duration_seconds)}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-obsidian/60 p-3">
              <p className="text-[11px] text-slate-400">Frame Rate / Upscale</p>
              <p className="mt-1 text-sm font-semibold text-white">
                {job.output_fps ? `${Math.round(job.output_fps)} fps` : "—"} ·{" "}
                {job.upscaled_with_ai ? "Real-ESRGAN" : "Lanczos"}
              </p>
            </div>
          </div>
        </div>

        <div className="glass-card flex flex-col justify-between p-6">
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-white">Export Options</h2>

            {mainUrl && (
              <a
                href={mainUrl}
                download
                className="flex items-center justify-between rounded-xl border border-violet-400/50 bg-brand-gradient p-4 text-white shadow-glow transition hover:brightness-110"
              >
                <div>
                  <p className="flex items-center gap-2 text-sm font-bold">
                    <Volume2 className="h-4 w-4" />
                    {job.target_resolution} MP4 (With Audio)
                  </p>
                  <p className="mt-0.5 text-xs text-white/80">
                    {formatBytes(job.output_file_size_bytes)} • Original audio preserved
                  </p>
                </div>
                <Download className="h-5 w-5 shrink-0" />
              </a>
            )}

            {alt1080pUrl && (
              <a
                href={alt1080pUrl}
                download
                className="flex items-center justify-between rounded-xl border border-border bg-obsidian/70 p-4 text-slate-100 transition hover:border-violet-400/50"
              >
                <div>
                  <p className="text-sm font-semibold">1080p Full HD MP4</p>
                  <p className="mt-0.5 text-xs text-slate-400">
                    {formatBytes(job.output_1080p_size_bytes)} • Smaller mobile download
                  </p>
                </div>
                <Download className="h-4 w-4 text-violet-300" />
              </a>
            )}

            {mutedUrl && (
              <a
                href={mutedUrl}
                download
                className="flex items-center justify-between rounded-xl border border-border bg-obsidian/70 p-4 text-slate-100 transition hover:border-violet-400/50"
              >
                <div>
                  <p className="flex items-center gap-2 text-sm font-semibold">
                    <VolumeX className="h-4 w-4 text-slate-400" />
                    {job.target_resolution} MP4 (No Audio)
                  </p>
                  <p className="mt-0.5 text-xs text-slate-400">
                    {formatBytes(job.output_muted_size_bytes)} • Silent track
                  </p>
                </div>
                <Download className="h-4 w-4 text-slate-300" />
              </a>
            )}
          </div>

          <div className="mt-6 border-t border-border/70 pt-4 text-xs text-slate-400">
            {job.expires_at && (
              <p>
                Secure link retention expires:{" "}
                <span className="text-slate-200">
                  {new Date(job.expires_at).toLocaleString()}
                </span>
              </p>
            )}
            <Link href="/upload" className="btn-secondary mt-4 w-full">
              Convert Another Video
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
