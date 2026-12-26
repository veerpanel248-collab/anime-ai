"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  AlertCircle,
  Clock,
  Columns2,
  Download,
  RefreshCw,
  Terminal,
} from "lucide-react";
import { DemoBanner } from "@/components/DemoBanner";
import { StageTracker } from "@/components/StageTracker";
import { api, getStoredToken } from "@/lib/api";
import { formatDuration } from "@/lib/styles";
import type { ConversionJob } from "@/lib/types";

export default function JobProcessingPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const jobId = params.id;

  const [job, setJob] = useState<ConversionJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [streamKey, setStreamKey] = useState(0);

  useEffect(() => {
    if (!getStoredToken()) {
      router.push(`/auth?next=${encodeURIComponent(`/jobs/${jobId}`)}`);
      return;
    }

    let cancelled = false;
    let pollTimer: ReturnType<typeof setInterval> | null = null;
    let es: EventSource | null = null;

    const loadInitial = async () => {
      try {
        const data = await api.getJob(jobId);
        if (!cancelled) setJob(data);
        if (["completed", "failed", "expired"].includes(data.status)) {
          return;
        }
        es = new EventSource(api.jobEventsUrl(jobId));
        es.addEventListener("update", (evt) => {
          try {
            const parsed = JSON.parse((evt as MessageEvent).data) as ConversionJob;
            if (!cancelled) setJob(parsed);
            if (["completed", "failed", "expired"].includes(parsed.status)) {
              es?.close();
            }
          } catch {
            // ignore malformed event
          }
        });
        es.onerror = () => {
          es?.close();
          if (!pollTimer && !cancelled) {
            pollTimer = setInterval(async () => {
              try {
                const latest = await api.getJob(jobId);
                if (!cancelled) setJob(latest);
                if (["completed", "failed", "expired"].includes(latest.status) && pollTimer) {
                  clearInterval(pollTimer);
                }
              } catch {
                // retry next tick
              }
            }, 2500);
          }
        };
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load job.");
        }
      }
    };

    loadInitial();
    return () => {
      cancelled = true;
      es?.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [jobId, router, streamKey]);

  async function handleRetry() {
    if (!job) return;
    setRetrying(true);
    setError(null);
    try {
      const updated = await api.retryJob(job.id);
      setJob(updated);
      setStreamKey((k) => k + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retry failed.");
    } finally {
      setRetrying(false);
    }
  }

  if (error && !job) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <div className="glass-card p-8">
          <AlertCircle className="mx-auto h-10 w-10 text-rose-400" />
          <h1 className="mt-4 text-xl font-bold text-white">Unable to Load Job</h1>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
          <Link href="/dashboard" className="btn-primary mt-6">
            Go to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 text-center text-sm text-slate-400">
        Restoring processing dashboard…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-violet-400">
            Job #{job.id.slice(0, 8)} • {job.style_name} • {job.target_resolution}
          </p>
          <h1 className="mt-1 text-3xl font-bold text-white">Video Processing Dashboard</h1>
          <p className="mt-1 text-sm text-slate-400">
            Current stage: <span className="text-violet-300">{job.stage_label}</span>
            {job.total_segments > 0 && (
              <>
                {" "}
                • Segments: {job.completed_segments}/{job.total_segments}
              </>
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {job.status === "completed" && (
            <>
              <Link href={`/compare/${job.id}`} className="btn-secondary">
                <Columns2 className="h-4 w-4" />
                Compare Before / After
              </Link>
              <Link href={`/download/${job.id}`} className="btn-primary">
                <Download className="h-4 w-4" />
                Download Video
              </Link>
            </>
          )}
          {job.status === "failed" && (
            <button onClick={handleRetry} disabled={retrying} className="btn-primary">
              <RefreshCw className={`h-4 w-4 ${retrying ? "animate-spin" : ""}`} />
              Retry Processing
            </button>
          )}
        </div>
      </div>

      {job.is_demo_mode && (
        <div className="mb-6">
          <DemoBanner />
        </div>
      )}

      <div className="glass-card mb-6 p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-wider text-slate-400">Overall Progress</p>
            <p className="mt-1 text-4xl font-extrabold text-white">{job.progress_percent}%</p>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-sm">
            <div className="rounded-xl border border-border bg-obsidian/60 px-4 py-2.5">
              <p className="text-[11px] text-slate-400">Status</p>
              <p className="font-semibold capitalize text-white">{job.status}</p>
            </div>
            <div className="rounded-xl border border-border bg-obsidian/60 px-4 py-2.5">
              <p className="flex items-center gap-1 text-[11px] text-slate-400">
                <Clock className="h-3 w-3" />
                Est. Remaining
              </p>
              <p className="font-semibold text-white">
                {job.status === "completed"
                  ? "Done"
                  : job.eta_seconds != null
                    ? formatDuration(job.eta_seconds)
                    : "Calculating…"}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-obsidian/60 px-4 py-2.5">
              <p className="text-[11px] text-slate-400">Engine</p>
              <p className="font-semibold uppercase text-white">{job.provider_used}</p>
            </div>
          </div>
        </div>

        <div className="mt-5 h-3 w-full overflow-hidden rounded-full bg-obsidian">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              job.status === "failed" ? "bg-rose-500" : "bg-brand-gradient"
            }`}
            style={{ width: `${job.progress_percent}%` }}
          />
        </div>

        {job.error_message && (
          <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-sm text-rose-200">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
            <div>
              <p className="font-semibold">Processing failed (credits automatically refunded)</p>
              <p className="mt-0.5 text-xs opacity-90">{job.error_message}</p>
            </div>
          </div>
        )}
      </div>

      <div className="mb-6">
        <StageTracker currentStage={job.stage_index} status={job.status} />
      </div>

      <div className="mb-6 grid gap-4 md:grid-cols-2">
        <div className="glass-card p-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
            Original Video Preview
          </p>
          {job.original_video_url ? (
            <video
              src={job.original_video_url}
              poster={job.preview_original_url || undefined}
              controls
              playsInline
              className="aspect-video w-full rounded-xl bg-black object-contain"
            />
          ) : (
            <div className="flex aspect-video items-center justify-center rounded-xl bg-black/60 text-sm text-slate-500">
              Preview unavailable
            </div>
          )}
        </div>

        <div className="glass-card p-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-violet-300">
            {job.is_demo_mode ? "Demo Preview Output" : "Anime Conversion Preview"}
          </p>
          {job.anime_video_url ? (
            <video
              src={job.anime_video_url}
              poster={job.preview_anime_url || undefined}
              controls
              playsInline
              className="aspect-video w-full rounded-xl bg-black object-contain"
            />
          ) : job.preview_anime_url ? (
            <img
              src={job.preview_anime_url}
              alt="Anime preview frame"
              className="aspect-video w-full rounded-xl bg-black object-contain"
            />
          ) : (
            <div className="flex aspect-video flex-col items-center justify-center gap-2 rounded-xl bg-black/60 text-center text-sm text-slate-400">
              <div className="h-8 w-8 animate-spin rounded-full border-2 border-violet-500 border-t-transparent" />
              <p>Generating {job.style_name} frames…</p>
            </div>
          )}
        </div>
      </div>

      <div className="glass-card p-5">
        <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
          <Terminal className="h-4 w-4 text-violet-400" />
          <span>Pipeline Logs</span>
        </div>
        <div className="max-h-60 space-y-1.5 overflow-y-auto rounded-xl bg-obsidian p-4 font-mono text-xs">
          {(job.logs || []).length === 0 ? (
            <p className="text-slate-500">Waiting for worker pickup…</p>
          ) : (
            job.logs.map((entry, idx) => (
              <div key={idx} className="flex gap-3 text-slate-300">
                <span className="shrink-0 text-slate-500">
                  [{new Date(entry.timestamp).toLocaleTimeString()}]
                </span>
                <span className="shrink-0 text-violet-400">S{entry.stage}</span>
                <span>{entry.message}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
