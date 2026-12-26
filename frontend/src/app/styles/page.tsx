"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import {
  AlertCircle,
  Check,
  Crown,
  Sparkles,
  Volume2,
  Wand2,
} from "lucide-react";
import { DemoBanner } from "@/components/DemoBanner";
import { api, getStoredToken } from "@/lib/api";
import { FALLBACK_RESOLUTIONS, FALLBACK_STYLES, formatDuration } from "@/lib/styles";
import type {
  AnimeStyle,
  AppCapabilities,
  ResolutionOption,
  User,
  VideoAsset,
} from "@/lib/types";

function StylesContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const videoIdParam = searchParams.get("videoId");
  const initialStyle = searchParams.get("style") || "japanese-anime";
  const trimStartParam = Number(searchParams.get("trimStart") || 0);
  const trimEndParam = searchParams.get("trimEnd");

  const [styles, setStyles] = useState<AnimeStyle[]>(FALLBACK_STYLES);
  const [caps, setCaps] = useState<AppCapabilities | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [video, setVideo] = useState<VideoAsset | null>(null);

  const [selectedStyleId, setSelectedStyleId] = useState(initialStyle);
  const [prompt, setPrompt] = useState("");
  const [resolution, setResolution] = useState<ResolutionOption>("1080p");
  const [preserveAudio, setPreserveAudio] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getStyles().then(setStyles).catch(() => {});
    api.getCapabilities().then(setCaps).catch(() => {});
    if (getStoredToken()) {
      api.me().then(setUser).catch(() => {});
      if (videoIdParam) {
        api.getVideo(videoIdParam).then(setVideo).catch(() => {});
      }
    }
  }, [videoIdParam]);

  const selectedStyle = styles.find((s) => s.id === selectedStyleId) || styles[0];
  const resolutions = caps?.supported_resolutions || FALLBACK_RESOLUTIONS;
  const selectedRes = resolutions.find((r) => r.id === resolution) || resolutions[1];

  const effectiveDuration = video
    ? Math.max(
        0.5,
        (trimEndParam ? Number(trimEndParam) : video.duration_seconds) - trimStartParam
      )
    : 10;
  const estimatedCredits = Math.ceil(
    Math.max(5, Math.ceil(effectiveDuration) * 2) * selectedRes.credit_multiplier
  );
  const isResLocked = selectedRes.premium && user?.plan !== "premium";

  async function handleStartConversion() {
    setError(null);
    if (!getStoredToken()) {
      router.push(`/auth?next=${encodeURIComponent(`/styles?${searchParams.toString()}`)}`);
      return;
    }
    if (!videoIdParam) {
      router.push("/upload");
      return;
    }
    if (isResLocked) {
      setError(`${resolution} export requires a Premium plan. Choose 720p/1080p or upgrade.`);
      return;
    }

    setSubmitting(true);
    try {
      const job = await api.createJob({
        video_id: videoIdParam,
        style_id: selectedStyleId,
        prompt: prompt.trim() || selectedStyle.default_prompt,
        target_resolution: resolution,
        preserve_audio: preserveAudio,
        trim_start: Number.isFinite(trimStartParam) ? trimStartParam : 0,
        trim_end: trimEndParam ? Number(trimEndParam) : null,
      });
      router.push(`/jobs/${job.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start conversion.");
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-violet-400">
            Step 2 of 3
          </p>
          <h1 className="mt-1 text-3xl font-bold text-white">Select Anime Style &amp; Quality</h1>
          <p className="mt-1 text-sm text-slate-400">
            Choose from 10 curated anime presets, optionally add a custom prompt, and select your target output resolution.
          </p>
        </div>
        {video && (
          <div className="rounded-xl border border-violet-400/40 bg-violet-500/10 px-4 py-2 text-xs text-violet-100">
            <span className="font-semibold">Clip ready:</span> {video.original_filename} (
            {formatDuration(effectiveDuration)})
          </div>
        )}
      </div>

      {caps?.is_demo_mode && (
        <div className="mb-6">
          <DemoBanner message={caps.demo_banner} />
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {styles.map((style) => {
          const active = style.id === selectedStyleId;
          return (
            <button
              key={style.id}
              type="button"
              onClick={() => setSelectedStyleId(style.id)}
              className={`relative rounded-2xl border p-3.5 text-left transition ${
                active
                  ? "border-violet-400 bg-violet-500/15 shadow-glow"
                  : "border-border/80 bg-surface/75 hover:border-violet-400/45"
              }`}
            >
              <div
                className="relative mb-3 flex h-24 items-end justify-between rounded-xl p-2.5"
                style={{
                  background: `linear-gradient(135deg, ${style.accent_from}, ${style.accent_to})`,
                }}
              >
                <div className="absolute inset-0 rounded-xl bg-[radial-gradient(circle_at_30%_20%,rgba(255,255,255,0.28),transparent_60%)]" />
                <span className="relative rounded-md bg-black/50 px-2 py-0.5 text-[10px] font-semibold uppercase text-white backdrop-blur">
                  {style.tags[0]}
                </span>
                {active && (
                  <span className="relative flex h-6 w-6 items-center justify-center rounded-full bg-white text-violet-700 shadow">
                    <Check className="h-4 w-4" />
                  </span>
                )}
              </div>
              <h3 className="text-sm font-semibold text-white">{style.name}</h3>
              <p className="mt-1 line-clamp-2 text-xs text-slate-400">{style.tagline}</p>
            </button>
          );
        })}
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-3">
        <div className="glass-card p-6 lg:col-span-2">
          <div className="flex items-center gap-2">
            <Wand2 className="h-4 w-4 text-violet-400" />
            <h2 className="text-lg font-semibold text-white">
              Optional Style Prompt — {selectedStyle.name}
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {selectedStyle.description} Recommended for: {selectedStyle.recommended_for}.
          </p>

          <textarea
            rows={4}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder={
              selectedStyle.default_prompt ||
              "Convert this video into a beautiful Japanese anime with detailed backgrounds, cinematic lighting, expressive eyes, and smooth animation."
            }
            className="input-field mt-4 resize-none py-3"
          />

          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() =>
                setPrompt(
                  "Convert this video into a beautiful Japanese anime with detailed backgrounds, cinematic lighting, expressive eyes, and smooth animation."
                )
              }
              className="rounded-lg border border-border bg-obsidian/70 px-3 py-1.5 text-xs text-slate-300 hover:border-violet-400/50 hover:text-white"
            >
              Use Example Prompt
            </button>
            <button
              type="button"
              onClick={() => setPrompt(selectedStyle.default_prompt)}
              className="rounded-lg border border-border bg-obsidian/70 px-3 py-1.5 text-xs text-slate-300 hover:border-violet-400/50 hover:text-white"
            >
              Load Preset Prompt
            </button>
          </div>

          <div className="mt-6 flex items-center justify-between rounded-xl border border-border/80 bg-obsidian/60 px-4 py-3.5">
            <div className="flex items-center gap-3">
              <Volume2 className="h-5 w-5 text-violet-400" />
              <div>
                <p className="text-sm font-medium text-white">Preserve Original Audio</p>
                <p className="text-xs text-slate-400">
                  Keeps dialogue &amp; background music synced. An audio-free MP4 is also generated.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setPreserveAudio((v) => !v)}
              aria-pressed={preserveAudio}
              className={`relative h-7 w-12 rounded-full transition ${
                preserveAudio ? "bg-violet-600" : "bg-slate-700"
              }`}
            >
              <span
                className={`absolute top-1 h-5 w-5 rounded-full bg-white transition ${
                  preserveAudio ? "left-6" : "left-1"
                }`}
              />
            </button>
          </div>
        </div>

        <div className="glass-card flex flex-col justify-between p-6">
          <div>
            <h2 className="text-lg font-semibold text-white">Output Resolution</h2>
            <p className="mt-1 text-xs text-slate-400">
              Uses Real-ESRGAN AI upscaling when input resolution is lower than selected target.
            </p>

            <div className="mt-4 space-y-2.5">
              {resolutions.map((r) => {
                const active = r.id === resolution;
                const locked = r.premium && user?.plan !== "premium";
                return (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => setResolution(r.id)}
                    className={`flex w-full items-center justify-between rounded-xl border px-4 py-3 text-left transition ${
                      active
                        ? "border-violet-400 bg-violet-500/15"
                        : "border-border bg-obsidian/50 hover:border-violet-400/40"
                    }`}
                  >
                    <div>
                      <p className="flex items-center gap-2 text-sm font-semibold text-white">
                        <span>{r.label}</span>
                        {r.premium && (
                          <span className="inline-flex items-center gap-1 rounded-md bg-amber-500/20 px-1.5 py-0.5 text-[10px] uppercase text-amber-300">
                            <Crown className="h-3 w-3" />
                            Pro
                          </span>
                        )}
                      </p>
                      <p className="text-xs text-slate-400">
                        {r.width} × {r.height} • {r.credit_multiplier}× credits
                      </p>
                    </div>
                    {locked ? (
                      <span className="text-[11px] text-amber-300">Premium</span>
                    ) : active ? (
                      <Check className="h-4 w-4 text-violet-300" />
                    ) : null}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="mt-6 space-y-3 border-t border-border/70 pt-4">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-400">Estimated Cost</span>
              <span className="font-semibold text-white">{estimatedCredits} credits</span>
            </div>
            {!videoIdParam ? (
              <Link href="/upload" className="btn-primary w-full py-3.5">
                Upload a Video First
              </Link>
            ) : (
              <button
                type="button"
                disabled={submitting}
                onClick={handleStartConversion}
                className="btn-primary w-full py-3.5 text-base"
              >
                <Sparkles className="h-5 w-5" />
                {submitting
                  ? "Launching Job…"
                  : isResLocked
                    ? "Upgrade for 1440p / 4K"
                    : "Start Anime Conversion"}
              </button>
            )}
            {error && (
              <div className="flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function StylesPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-6xl px-4 py-16 text-center text-sm text-slate-400">
          Loading anime styles…
        </div>
      }
    >
      <StylesContent />
    </Suspense>
  );
}
