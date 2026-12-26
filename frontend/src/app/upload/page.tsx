"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Scissors,
  Smartphone,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { DemoBanner } from "@/components/DemoBanner";
import { VideoMetaCard } from "@/components/VideoMetaCard";
import { api, getStoredToken } from "@/lib/api";
import { formatDuration } from "@/lib/styles";
import type { AppCapabilities } from "@/lib/types";

const ACCEPTED_EXT = [".mp4", ".mov", ".webm"];

export default function UploadPage() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);

  const [caps, setCaps] = useState<AppCapabilities | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  const [duration, setDuration] = useState(0);
  const [width, setWidth] = useState(0);
  const [height, setHeight] = useState(0);
  const [trimStart, setTrimStart] = useState(0);
  const [trimEnd, setTrimEnd] = useState(0);

  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getCapabilities().then(setCaps).catch(() => {});
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function handleSelectFile(chosen: File | null) {
    setError(null);
    if (!chosen) return;

    const lower = chosen.name.toLowerCase();
    if (!ACCEPTED_EXT.some((ext) => lower.endsWith(ext))) {
      setError("Please select an MP4, MOV, or WebM video file.");
      return;
    }

    const maxBytes = (caps?.max_upload_mb ?? 500) * 1024 * 1024;
    if (chosen.size > maxBytes) {
      setError(`File exceeds the ${caps?.max_upload_mb ?? 500} MB upload limit.`);
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(chosen);
    setPreviewUrl(URL.createObjectURL(chosen));
    setDuration(0);
    setWidth(0);
    setHeight(0);
    setTrimStart(0);
    setTrimEnd(0);
    setUploadProgress(0);
  }

  function handleLoadedMetadata() {
    const v = videoRef.current;
    if (!v) return;
    const dur = Number.isFinite(v.duration) ? v.duration : 0;
    setDuration(dur);
    setWidth(v.videoWidth);
    setHeight(v.videoHeight);
    setTrimStart(0);
    setTrimEnd(dur);
  }

  function clearFile() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setDuration(0);
    setWidth(0);
    setHeight(0);
    setTrimStart(0);
    setTrimEnd(0);
    setUploadProgress(0);
    setError(null);
    if (inputRef.current) inputRef.current.value = "";
  }

  async function handleUploadAndContinue() {
    if (!file) return;
    if (!getStoredToken()) {
      router.push("/auth?next=/upload");
      return;
    }

    setUploading(true);
    setError(null);
    try {
      const asset = await api.uploadVideoWithProgress(file, setUploadProgress);
      const safeStart = Math.max(0, Math.min(trimStart, asset.duration_seconds - 0.5));
      const safeEnd = Math.min(asset.duration_seconds, Math.max(safeStart + 0.5, trimEnd || asset.duration_seconds));
      const params = new URLSearchParams({
        videoId: asset.id,
        trimStart: safeStart.toFixed(2),
        trimEnd: safeEnd.toFixed(2),
      });
      router.push(`/styles?${params.toString()}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed. Please try again.");
      setUploading(false);
    }
  }

  const trimmedLen = Math.max(0, trimEnd - trimStart);

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6">
        <p className="text-xs font-semibold uppercase tracking-widest text-violet-400">
          Step 1 of 3
        </p>
        <h1 className="mt-1 text-3xl font-bold text-white">Upload Your Video</h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload from your mobile gallery or computer, preview it, and optionally trim the clip before AI conversion.
        </p>
      </div>

      {caps?.is_demo_mode && (
        <div className="mb-6">
          <DemoBanner message={caps.demo_banner} />
        </div>
      )}

      {!file ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            const dropped = e.dataTransfer.files?.[0] || null;
            handleSelectFile(dropped);
          }}
          className={`glass-card flex cursor-pointer flex-col items-center justify-center border-2 border-dashed px-6 py-16 text-center transition ${
            dragActive
              ? "border-violet-400 bg-violet-500/15"
              : "border-border hover:border-violet-400/60"
          }`}
          onClick={() => inputRef.current?.click()}
        >
          <input
            ref={inputRef}
            type="file"
            accept="video/mp4,video/quicktime,video/webm"
            className="hidden"
            onChange={(e) => handleSelectFile(e.target.files?.[0] || null)}
          />
          <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-gradient shadow-glow">
            <UploadCloud className="h-8 w-8 text-white" />
          </div>
          <h2 className="text-xl font-semibold text-white">
            Drag &amp; drop your video here
          </h2>
          <p className="mt-2 max-w-md text-sm text-slate-400">
            Supports MP4, MOV, and WebM up to {caps?.max_upload_mb ?? 500} MB. Original frame
            rate and audio track are preserved automatically.
          </p>

          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              inputRef.current?.click();
            }}
            className="btn-primary mt-6 w-full max-w-xs px-6 py-3.5 text-base"
          >
            <Smartphone className="h-5 w-5" />
            Choose From Gallery / Computer
          </button>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="glass-card overflow-hidden p-4 sm:p-6">
            <div className="mb-3 flex items-center justify-between gap-3">
              <p className="truncate text-sm font-semibold text-white">{file.name}</p>
              <button
                type="button"
                onClick={clearFile}
                disabled={uploading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs text-slate-300 hover:border-rose-400/50 hover:text-rose-300 disabled:opacity-50"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Change Video
              </button>
            </div>

            {previewUrl && (
              <video
                ref={videoRef}
                src={previewUrl}
                controls
                playsInline
                onLoadedMetadata={handleLoadedMetadata}
                className="aspect-video w-full rounded-xl bg-black object-contain"
              />
            )}

            <div className="mt-4">
              <VideoMetaCard
                duration={duration}
                width={width}
                height={height}
                sizeBytes={file.size}
              />
            </div>
          </div>

          {duration > 1 && (
            <div className="glass-card p-5 sm:p-6">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Scissors className="h-4 w-4 text-violet-400" />
                  <h3 className="text-base font-semibold text-white">Trim Before Processing</h3>
                </div>
                <span className="rounded-lg bg-violet-500/20 px-2.5 py-1 text-xs font-semibold text-violet-200">
                  Selected: {formatDuration(trimmedLen)} ({trimmedLen.toFixed(1)}s)
                </span>
              </div>

              <div className="mt-5 grid gap-5 sm:grid-cols-2">
                <div>
                  <div className="mb-1.5 flex justify-between text-xs text-slate-400">
                    <span>Start Time</span>
                    <span className="font-medium text-white">{trimStart.toFixed(1)}s</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={Math.max(0, duration - 0.5)}
                    step={0.1}
                    value={trimStart}
                    onChange={(e) => {
                      const val = Number(e.target.value);
                      setTrimStart(val);
                      if (trimEnd < val + 0.5) setTrimEnd(Math.min(duration, val + 0.5));
                      if (videoRef.current) videoRef.current.currentTime = val;
                    }}
                    className="h-2 w-full cursor-pointer appearance-none rounded-full bg-border accent-violet-500"
                  />
                </div>

                <div>
                  <div className="mb-1.5 flex justify-between text-xs text-slate-400">
                    <span>End Time</span>
                    <span className="font-medium text-white">{trimEnd.toFixed(1)}s</span>
                  </div>
                  <input
                    type="range"
                    min={Math.min(duration, trimStart + 0.5)}
                    max={duration}
                    step={0.1}
                    value={trimEnd}
                    onChange={(e) => {
                      const val = Number(e.target.value);
                      setTrimEnd(val);
                      if (videoRef.current) videoRef.current.currentTime = val;
                    }}
                    className="h-2 w-full cursor-pointer appearance-none rounded-full bg-border accent-blue-500"
                  />
                </div>
              </div>
              <p className="mt-3 text-xs text-slate-500">
                Tip: Free plan supports clips up to 30 seconds; Premium supports up to 5 minutes.
              </p>
            </div>
          )}

          {uploading && (
            <div className="glass-card p-5">
              <div className="mb-2 flex justify-between text-xs font-medium">
                <span className="text-violet-200">Uploading video securely…</span>
                <span className="text-white">{uploadProgress}%</span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-obsidian">
                <div
                  className="h-full rounded-full bg-brand-gradient transition-all duration-150"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <Link href="/" className="btn-secondary">
              Back Home
            </Link>
            <button
              type="button"
              disabled={uploading}
              onClick={handleUploadAndContinue}
              className="btn-primary px-7 py-3 text-base"
            >
              {uploading ? `Uploading (${uploadProgress}%)…` : "Upload & Choose Anime Style"}
              {!uploading && <ArrowRight className="h-4 w-4" />}
            </button>
          </div>
        </div>
      )}

      {error && (
        <div className="mt-5 flex items-center gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
