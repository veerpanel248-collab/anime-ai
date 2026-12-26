import type { AnimeStyle, ProcessingStageSpec, ResolutionSpec } from "./types";

export const FALLBACK_STYLES: AnimeStyle[] = [
  {
    id: "japanese-anime",
    name: "Japanese Anime",
    tagline: "Classic crisp cel-shading & expressive eyes",
    description:
      "Modern broadcast-quality Japanese animation aesthetic with clean linework, vibrant skies, and smooth shading.",
    default_prompt:
      "Convert this video into a beautiful Japanese anime with detailed backgrounds, cinematic lighting, expressive eyes, and smooth animation.",
    accent_from: "#7C3AED",
    accent_to: "#2563EB",
    tags: ["Cel-Shaded", "Crisp Lines", "Popular"],
    recommended_for: "Vlogs, portraits, street scenes",
  },
  {
    id: "studio-ghibli",
    name: "Studio Ghibli-Inspired",
    tagline: "Warm hand-painted pastoral charm",
    description:
      "Soft painterly brushwork inspired by classic theatrical hand-drawn animation with lush nature and golden sunlight.",
    default_prompt:
      "Hand-painted whimsical theatrical anime aesthetic, soft watercolor skies, lush greenery, warm sunlight, expressive faces.",
    accent_from: "#10B981",
    accent_to: "#3B82F6",
    tags: ["Painterly", "Warm", "Nature"],
    recommended_for: "Travel, nature, slow-motion clips",
  },
  {
    id: "3d-anime",
    name: "3D Anime",
    tagline: "Stylized CGI depth & volumetric lighting",
    description:
      "Stylized 3D anime rendering combining clean anime facial proportions with global illumination and rim highlights.",
    default_prompt:
      "High-end 3D anime film style, stylized cel-lit CGI characters, volumetric rim lighting, crisp textures, smooth motion.",
    accent_from: "#6366F1",
    accent_to: "#06B6D4",
    tags: ["CGI", "Volumetric", "Sharp"],
    recommended_for: "Action, dance, product shots",
  },
  {
    id: "realistic-anime",
    name: "Realistic Anime",
    tagline: "Semi-realistic lighting & fine detail",
    description:
      "Bridges cinematic film lighting with refined anime facial design, natural hair strands, and atmospheric haze.",
    default_prompt:
      "Semi-realistic cinematic anime illustration, finely rendered hair and fabric, dramatic light reflections, expressive eyes.",
    accent_from: "#8B5CF6",
    accent_to: "#0EA5E9",
    tags: ["Cinematic", "Detailed", "Film"],
    recommended_for: "Fashion, portraits, music videos",
  },
  {
    id: "manga-style",
    name: "Manga Style",
    tagline: "High-contrast ink & screentone drama",
    description:
      "Monochrome Japanese comic ink aesthetic with sharp line contours, cross-hatching shadows, and dramatic contrast.",
    default_prompt:
      "Black and white Japanese manga panel style, sharp ink lineart, classic screentone shading, high contrast dramatic shadows.",
    accent_from: "#94A3B8",
    accent_to: "#475569",
    tags: ["Monochrome", "Ink", "Comic"],
    recommended_for: "Sports, dialogue, dramatic edits",
  },
  {
    id: "cartoon-anime",
    name: "Cartoon Anime",
    tagline: "Playful bold lines & vivid color blocks",
    description:
      "Energetic hybrid anime-cartoon aesthetic with thick smooth outlines, vibrant palettes, and bouncy charm.",
    default_prompt:
      "Vibrant cartoon anime style, bold clean outlines, bright color palette, simplified cel shading, playful expressive animation.",
    accent_from: "#F59E0B",
    accent_to: "#8B5CF6",
    tags: ["Vibrant", "Bold Lines", "Fun"],
    recommended_for: "Pets, comedy, reels & shorts",
  },
  {
    id: "cyberpunk-anime",
    name: "Cyberpunk Anime",
    tagline: "Neon-soaked rain, cyan & magenta glow",
    description:
      "Futuristic night-city anime inspired by sci-fi OVAs with glowing cyan and magenta reflections and bokeh.",
    default_prompt:
      "Cyberpunk anime night aesthetic, glowing neon blue and purple reflections, futuristic light bloom, sleek high-contrast animation.",
    accent_from: "#EC4899",
    accent_to: "#06B6D4",
    tags: ["Neon", "Sci-Fi", "Night"],
    recommended_for: "Night drives, city walks, EDM",
  },
  {
    id: "dark-anime",
    name: "Dark Anime",
    tagline: "Moody seinen shadows & intense crimson",
    description:
      "Gritty theatrical seinen tone with deep ink shadows, steel blues, sharp specular highlights, and dramatic tension.",
    default_prompt:
      "Dark seinen anime style, moody low-key lighting, deep ink shadows, sharp edge highlights, intense dramatic atmosphere.",
    accent_from: "#EF4444",
    accent_to: "#4C1D95",
    tags: ["Moody", "Contrast", "Seinen"],
    recommended_for: "Fitness, storytelling, edits",
  },
  {
    id: "watercolor-anime",
    name: "Watercolor Anime",
    tagline: "Delicate pigment bleeds & dreamy light",
    description:
      "Airy illustrated watercolor look with translucent washes, sunlit blooms, and delicate colored-ink outlines.",
    default_prompt:
      "Delicate watercolor anime illustration, translucent pigment washes, soft luminous highlights, fine sketched ink contours.",
    accent_from: "#38BDF8",
    accent_to: "#A78BFA",
    tags: ["Soft", "Dreamy", "Artistic"],
    recommended_for: "Weddings, memories, acoustic",
  },
  {
    id: "fantasy-anime",
    name: "Fantasy Anime",
    tagline: "Luminous magic particles & epic vistas",
    description:
      "High-fantasy adventure anime with ethereal god rays, sparkling floating particles, and ornate painterly costumes.",
    default_prompt:
      "Epic high-fantasy anime style, luminous golden god rays, magical floating light particles, richly detailed backgrounds.",
    accent_from: "#A855F7",
    accent_to: "#3B82F6",
    tags: ["Magical", "Epic", "Luminous"],
    recommended_for: "Cosplay, landscapes, stories",
  },
];

export const FALLBACK_RESOLUTIONS: ResolutionSpec[] = [
  { id: "720p", label: "720p HD", width: 1280, height: 720, premium: false, credit_multiplier: 1.0 },
  { id: "1080p", label: "1080p Full HD", width: 1920, height: 1080, premium: false, credit_multiplier: 1.5 },
  { id: "1440p", label: "1440p 2K QHD", width: 2560, height: 1440, premium: true, credit_multiplier: 2.4 },
  { id: "2160p", label: "2160p 4K UHD", width: 3840, height: 2160, premium: true, credit_multiplier: 4.0 },
];

export const PROCESSING_STAGES: ProcessingStageSpec[] = [
  { index: 1, key: "uploading", label: "Uploading video" },
  { index: 2, key: "extracting", label: "Extracting video frames" },
  { index: 3, key: "analyzing", label: "Analyzing video content" },
  { index: 4, key: "transforming", label: "Applying anime transformation" },
  { index: 5, key: "consistency", label: "Maintaining frame consistency" },
  { index: 6, key: "audio", label: "Restoring original audio" },
  { index: 7, key: "upscaling", label: "AI upscaling to selected resolution" },
  { index: 8, key: "rendering", label: "Rendering final video" },
  { index: 9, key: "ready", label: "Download ready" },
];

export function formatBytes(bytes: number | null | undefined): string {
  if (!bytes || bytes <= 0) return "0 MB";
  const units = ["B", "KB", "MB", "GB"];
  let val = bytes;
  let i = 0;
  while (val >= 1024 && i < units.length - 1) {
    val /= 1024;
    i += 1;
  }
  return `${val.toFixed(i >= 2 ? 1 : 0)} ${units[i]}`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || Number.isNaN(seconds)) return "0:00";
  const total = Math.max(0, Math.floor(seconds));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}
