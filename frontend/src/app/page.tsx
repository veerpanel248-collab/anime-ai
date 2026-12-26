"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  AudioLines,
  Check,
  Film,
  Layers,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Upload,
  Wand2,
} from "lucide-react";
import { DemoBanner } from "@/components/DemoBanner";
import { api } from "@/lib/api";
import { FALLBACK_STYLES, PROCESSING_STAGES } from "@/lib/styles";
import type { AnimeStyle, AppCapabilities } from "@/lib/types";

export default function HomePage() {
  const [styles, setStyles] = useState<AnimeStyle[]>(FALLBACK_STYLES);
  const [caps, setCaps] = useState<AppCapabilities | null>(null);

  useEffect(() => {
    api.getStyles().then(setStyles).catch(() => {});
    api.getCapabilities().then(setCaps).catch(() => {});
  }, []);

  const features = [
    {
      icon: AudioLines,
      title: "Original Audio & Sync",
      text: "Extracts your voice, music, and ambient audio cleanly and remuxes it frame-locked to the anime output.",
    },
    {
      icon: Film,
      title: "Motion & Face Consistency",
      text: "Segmented video-to-video processing locks seeds, frame rate, and temporal deflicker across the full clip.",
    },
    {
      icon: Layers,
      title: "Genuine 4K AI Upscaling",
      text: "Runs Real-ESRGAN frame upscaling when source resolution is below 1440p or 2160p — never naive stretching.",
    },
    {
      icon: Smartphone,
      title: "100% Mobile Browser Ready",
      text: "Upload directly from your phone gallery, trim clips with touch sliders, track progress, and download MP4s.",
    },
    {
      icon: ShieldCheck,
      title: "Private & Auto-Expiring",
      text: "AI API keys stay strictly server-side. Signed storage links and hourly cleanup tasks protect your media.",
    },
    {
      icon: Wand2,
      title: "10 Styles + Custom Prompt",
      text: "Choose classic Japanese anime, Ghibli-inspired, 3D, Cyberpunk, Manga, Watercolor, and refine with text prompts.",
    },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 pb-12 pt-10 sm:px-6 lg:px-8">
      {caps?.is_demo_mode && (
        <div className="mb-8">
          <DemoBanner message={caps.demo_banner} />
        </div>
      )}

      <section className="relative overflow-hidden rounded-3xl border border-border/80 bg-surface/65 px-6 py-14 text-center shadow-2xl shadow-black/40 sm:px-10 sm:py-20">
        <div className="pointer-events-none absolute inset-0 bg-hero-radial" />
        <div className="relative mx-auto max-w-3xl">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-violet-400/35 bg-violet-500/15 px-3.5 py-1 text-xs font-medium text-violet-200">
            <Sparkles className="h-3.5 w-3.5" />
            <span>AI Video-to-Anime Studio • Up to 4K UHD</span>
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-6xl">
            Turn Any Video Into{" "}
            <span className="bg-brand-gradient bg-clip-text text-transparent">
              Cinematic Anime
            </span>
          </h1>

          <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Preserve your original duration, audio, camera motion, expressions, and frame rate
            while transforming footage into 10 studio-grade anime styles — right from your phone
            or desktop browser.
          </p>

          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link href="/upload" className="btn-primary w-full px-7 py-3.5 text-base sm:w-auto">
              <Upload className="h-5 w-5" />
              Upload Video Now
            </Link>
            <Link href="/styles" className="btn-secondary w-full px-7 py-3.5 text-base sm:w-auto">
              Explore 10 Styles
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <p className="mt-4 text-xs text-slate-400">
            Supports MP4, MOV &amp; WebM • No app install required • Trim before processing
          </p>
        </div>
      </section>

      <section className="mt-16">
        <div className="mb-8 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-2xl font-bold text-white sm:text-3xl">
              Built for Quality, Consistency &amp; Speed
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Scalable FFmpeg + Redis/Celery + Real-ESRGAN architecture behind a simple mobile UI.
            </p>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((f) => (
            <div
              key={f.title}
              className="glass-card p-6 transition hover:border-violet-400/50"
            >
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-brand-gradient/20 text-violet-300 ring-1 ring-violet-400/30">
                <f.icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-white">{f.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-16">
        <div className="mb-8 flex items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-white sm:text-3xl">
              10 Signature Anime Aesthetics
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Pick a preset and customize every detail with an optional creative prompt.
            </p>
          </div>
          <Link href="/styles" className="hidden text-sm font-medium text-violet-300 hover:underline sm:inline">
            See all styles →
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {styles.map((style) => (
            <Link
              key={style.id}
              href={`/styles?style=${style.id}`}
              className="glass-card group overflow-hidden p-3 transition hover:-translate-y-0.5 hover:border-violet-400/60"
            >
              <div
                className="relative mb-3 flex h-24 items-end rounded-xl p-3"
                style={{
                  background: `linear-gradient(135deg, ${style.accent_from}, ${style.accent_to})`,
                }}
              >
                <div className="absolute inset-0 rounded-xl bg-[radial-gradient(circle_at_25%_25%,rgba(255,255,255,0.28),transparent_55%)]" />
                <span className="relative rounded-md bg-black/45 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-white backdrop-blur">
                  {style.tags[0]}
                </span>
              </div>
              <h3 className="text-sm font-semibold text-white group-hover:text-violet-300">
                {style.name}
              </h3>
              <p className="mt-1 line-clamp-2 text-xs text-slate-400">{style.tagline}</p>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-16 glass-card p-6 sm:p-8">
        <h2 className="text-2xl font-bold text-white">9-Stage Transparent Processing Pipeline</h2>
        <p className="mt-1 text-sm text-slate-400">
          Jobs persist in PostgreSQL &amp; Redis — refresh your browser or lock your phone anytime without losing progress.
        </p>
        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {PROCESSING_STAGES.map((stage) => (
            <div
              key={stage.key}
              className="flex items-center gap-3 rounded-xl border border-border/70 bg-obsidian/60 px-4 py-3"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-violet-500/20 text-xs font-bold text-violet-300">
                {stage.index}
              </span>
              <span className="text-sm font-medium text-slate-200">{stage.label}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-16">
        <h2 className="text-center text-2xl font-bold text-white sm:text-3xl">
          Simple Plans Built for Creators
        </h2>
        <p className="mt-1.5 text-center text-sm text-slate-400">
          Start free with 1080p Full HD exports. Unlock genuine 4K AI upscaling with Premium.
        </p>

        <div className="mx-auto mt-8 grid max-w-4xl gap-5 md:grid-cols-2">
          <div className="glass-card p-7">
            <p className="text-sm font-semibold text-slate-300">Free Plan</p>
            <p className="mt-2 text-4xl font-extrabold text-white">
              $0<span className="text-sm font-normal text-slate-400"> / month</span>
            </p>
            <ul className="mt-6 space-y-2.5 text-sm text-slate-300">
              {[
                "720p & 1080p Full HD exports",
                "Clips up to 30 seconds",
                "5 conversions / month",
                "100 starter credits",
                "Original audio preserved",
                "24-hour secure retention",
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <Check className="h-4 w-4 text-emerald-400" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
            <Link href="/auth?mode=register" className="btn-secondary mt-7 w-full">
              Start Free
            </Link>
          </div>

          <div className="relative overflow-hidden rounded-2xl border border-violet-400/60 bg-gradient-to-b from-violet-600/20 via-surface to-surface p-7 shadow-glow">
            <span className="inline-flex rounded-full bg-brand-gradient px-3 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-white">
              4K UHD Export
            </span>
            <p className="mt-3 text-sm font-semibold text-violet-200">Premium Plan</p>
            <p className="mt-2 text-4xl font-extrabold text-white">
              $29<span className="text-sm font-normal text-slate-400"> / month</span>
            </p>
            <ul className="mt-6 space-y-2.5 text-sm text-slate-200">
              {[
                "Up to 2160p 4K Real-ESRGAN upscaling",
                "Clips up to 5 minutes long",
                "120 conversions / month",
                "2,000 monthly credits",
                "Priority GPU processing queue",
                "7-day secure retention",
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <Check className="h-4 w-4 text-violet-300" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
            <Link href="/dashboard" className="btn-primary mt-7 w-full">
              Upgrade to Premium
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
