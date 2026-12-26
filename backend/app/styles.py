from dataclasses import dataclass


@dataclass(frozen=True)
class AnimeStyle:
    id: str
    name: str
    tagline: str
    description: str
    default_prompt: str
    negative_prompt: str
    fal_base_model: str
    accent_from: str
    accent_to: str
    tags: list[str]
    recommended_for: str
    # Used ONLY in clearly labeled Demo Mode via FFmpeg preview filters
    demo_eq: str
    demo_hue: str


ANIME_STYLES: dict[str, AnimeStyle] = {
    "japanese-anime": AnimeStyle(
        id="japanese-anime",
        name="Japanese Anime",
        tagline="Classic crisp cel-shading & expressive eyes",
        description=(
            "Modern broadcast-quality Japanese animation aesthetic with clean linework, "
            "vibrant sky gradients, expressive eyes, and smooth character shading."
        ),
        default_prompt=(
            "Convert this video into a beautiful Japanese anime with detailed backgrounds, "
            "cinematic lighting, expressive eyes, clean cel-shading, and smooth animation."
        ),
        negative_prompt="blurry, distorted face, extra limbs, flicker, lowres, watermark, photorealistic skin pores",
        fal_base_model="cardosAnimev20",
        accent_from="#7C3AED",
        accent_to="#2563EB",
        tags=["Cel-Shaded", "Crisp Lines", "Popular"],
        recommended_for="Vlogs, portraits, street scenes",
        demo_eq="contrast=1.18:saturation=1.42:brightness=0.03",
        demo_hue="h=0:s=1.12",
    ),
    "studio-ghibli": AnimeStyle(
        id="studio-ghibli",
        name="Studio Ghibli-Inspired",
        tagline="Warm hand-painted pastoral charm",
        description=(
            "Soft painterly brushwork inspired by classic theatrical hand-drawn animation: "
            "lush greenery, warm golden clouds, gentle contrast, and nostalgic atmosphere."
        ),
        default_prompt=(
            "Hand-painted whimsical theatrical anime aesthetic inspired by classic Japanese pastoral "
            "films, soft watercolor skies, lush nature, warm sunlight, gentle expressive faces."
        ),
        negative_prompt="neon, harsh black ink, 3d render, plastic skin, flicker, distorted eyes, dark horror",
        fal_base_model="cardosAnimev20",
        accent_from="#10B981",
        accent_to="#3B82F6",
        tags=["Painterly", "Warm", "Nature"],
        recommended_for="Travel, nature, slow-motion clips",
        demo_eq="contrast=1.06:saturation=1.30:brightness=0.05:gamma=1.08",
        demo_hue="h=6:s=1.08",
    ),
    "3d-anime": AnimeStyle(
        id="3d-anime",
        name="3D Anime",
        tagline="Stylized CGI depth & volumetric lighting",
        description=(
            "Next-gen stylized 3D anime rendering combining clean anime facial proportions "
            "with rich global illumination, rim highlights, and cinematic depth of field."
        ),
        default_prompt=(
            "High-end 3D anime film style, stylized cel-lit CGI characters, global illumination, "
            "volumetric rim lighting, crisp textures, smooth theatrical motion."
        ),
        negative_prompt="2d flat sketch, rough paper grain, uncanny photorealism, flicker, blurry",
        fal_base_model="darkSushiMixMix_colorful",
        accent_from="#6366F1",
        accent_to="#06B6D4",
        tags=["CGI", "Volumetric", "Sharp"],
        recommended_for="Action, dance, product shots",
        demo_eq="contrast=1.24:saturation=1.28:brightness=0.02",
        demo_hue="h=-4:s=1.05",
    ),
    "realistic-anime": AnimeStyle(
        id="realistic-anime",
        name="Realistic Anime",
        tagline="Semi-realistic lighting & fine detail",
        description=(
            "Bridges cinematic film lighting with refined anime facial design, natural hair "
            "strands, subtle atmospheric haze, and richly detailed urban or indoor environments."
        ),
        default_prompt=(
            "Semi-realistic cinematic anime illustration, finely rendered hair and fabric, "
            "dramatic sunlight reflections, expressive natural eyes, rich atmospheric depth."
        ),
        negative_prompt="chibi, flat cartoon, thick comic outline, blurry, warped hands, flicker",
        fal_base_model="darkSushiMixMix_colorful",
        accent_from="#8B5CF6",
        accent_to="#0EA5E9",
        tags=["Cinematic", "Detailed", "Film"],
        recommended_for="Fashion, portraits, music videos",
        demo_eq="contrast=1.15:saturation=1.18:brightness=0.01",
        demo_hue="h=0:s=1.02",
    ),
    "manga-style": AnimeStyle(
        id="manga-style",
        name="Manga Style",
        tagline="High-contrast ink & screentone drama",
        description=(
            "Monochrome Japanese comic ink aesthetic with crisp line contours, dramatic "
            "cross-hatching shadows, paper texture highlights, and speed-line energy."
        ),
        default_prompt=(
            "Black and white Japanese manga panel style, sharp ink lineart, classic screentone "
            "shading, high contrast dramatic shadows, expressive comic faces."
        ),
        negative_prompt="color saturation, blurry grey wash, 3d render, photorealistic, muddy shadows",
        fal_base_model="cardosAnimev20",
        accent_from="#94A3B8",
        accent_to="#475569",
        tags=["Monochrome", "Ink", "Comic"],
        recommended_for="Sports, dramatic dialogue, edits",
        demo_eq="contrast=1.55:saturation=0.0:brightness=0.04",
        demo_hue="s=0",
    ),
    "cartoon-anime": AnimeStyle(
        id="cartoon-anime",
        name="Cartoon Anime",
        tagline="Playful bold lines & vivid color blocks",
        description=(
            "Energetic hybrid anime-cartoon aesthetic with thick smooth outlines, vibrant "
            "saturated palettes, clean flat color blocks, and bouncy expressive charm."
        ),
        default_prompt=(
            "Vibrant cartoon anime style, bold clean outlines, bright joyful color palette, "
            "simplified cel shading, playful expressive animation, clean studio finish."
        ),
        negative_prompt="dark horror, muted grey, photorealistic, heavy grain, messy lines",
        fal_base_model="cardosAnimev20",
        accent_from="#F59E0B",
        accent_to="#8B5CF6",
        tags=["Vibrant", "Bold Lines", "Fun"],
        recommended_for="Pets, comedy, reels & shorts",
        demo_eq="contrast=1.28:saturation=1.68:brightness=0.05",
        demo_hue="h=2:s=1.20",
    ),
    "cyberpunk-anime": AnimeStyle(
        id="cyberpunk-anime",
        name="Cyberpunk Anime",
        tagline="Neon-soaked rain, cyan & magenta glow",
        description=(
            "Futuristic night-city anime inspired by high-budget sci-fi OVAs: glowing cyan "
            "and magenta reflections, wet asphalt bokeh, holographic accents, and sharp silhouettes."
        ),
        default_prompt=(
            "Cyberpunk anime night aesthetic, glowing neon blue and purple reflections, "
            "futuristic city light bloom, dramatic rim lighting, sleek high-contrast animation."
        ),
        negative_prompt="pastoral daylight, sepia vintage, flat pastel, blurry, distorted anatomy",
        fal_base_model="darkSushiMixMix_colorful",
        accent_from="#EC4899",
        accent_to="#06B6D4",
        tags=["Neon", "Sci-Fi", "Night"],
        recommended_for="Night drives, city walks, EDM edits",
        demo_eq="contrast=1.35:saturation=1.60:brightness=-0.02",
        demo_hue="h=-18:s=1.35",
    ),
    "dark-anime": AnimeStyle(
        id="dark-anime",
        name="Dark Anime",
        tagline="Moody seinen shadows & intense crimson",
        description=(
            "Gritty theatrical seinen tone with deep ink shadows, desaturated steel blues, "
            "sharp specular rim highlights, and atmospheric gothic tension."
        ),
        default_prompt=(
            "Dark seinen anime style, moody low-key lighting, deep ink shadows, sharp edge "
            "highlights, intense dramatic atmosphere, refined mature character art."
        ),
        negative_prompt="bright pastel, chibi, cheerful sparkles, washed out highlights, lowres",
        fal_base_model="darkSushiMixMix_colorful",
        accent_from="#EF4444",
        accent_to="#4C1D95",
        tags=["Moody", "High Contrast", "Seinen"],
        recommended_for="Fitness, storytelling, cinematic edits",
        demo_eq="contrast=1.42:saturation=0.72:brightness=-0.08:gamma=0.92",
        demo_hue="h=-8:s=0.80",
    ),
    "watercolor-anime": AnimeStyle(
        id="watercolor-anime",
        name="Watercolor Anime",
        tagline="Delicate pigment bleeds & dreamy light",
        description=(
            "Airy illustrated watercolor look with translucent washes, soft sunlit blooms, "
            "textured cold-press paper feel, and delicate colored-ink character outlines."
        ),
        default_prompt=(
            "Delicate watercolor anime illustration, translucent pigment washes, soft luminous "
            "highlights, fine sketched ink contours, poetic dreamy atmosphere."
        ),
        negative_prompt="heavy black shadows, neon cyberpunk, metallic 3d cgi, harsh sharpening",
        fal_base_model="cardosAnimev20",
        accent_from="#38BDF8",
        accent_to="#A78BFA",
        tags=["Soft", "Dreamy", "Artistic"],
        recommended_for="Weddings, memories, acoustic music",
        demo_eq="contrast=0.95:saturation=1.22:brightness=0.07:gamma=1.12",
        demo_hue="h=10:s=1.10",
    ),
    "fantasy-anime": AnimeStyle(
        id="fantasy-anime",
        name="Fantasy Anime",
        tagline="Luminous magic particles & epic vistas",
        description=(
            "High-fantasy adventure anime brimming with ethereal light rays, sparkling ambient "
            "dust motes, dramatic skyscapes, and ornate painterly costumes."
        ),
        default_prompt=(
            "Epic high-fantasy anime style, luminous golden god rays, magical floating light "
            "particles, richly detailed backgrounds, expressive hero lighting, vibrant theatrical look."
        ),
        negative_prompt="mundane flat office, washed grey, distorted faces, flicker, low quality",
        fal_base_model="darkSushiMixMix_colorful",
        accent_from="#A855F7",
        accent_to="#3B82F6",
        tags=["Magical", "Epic", "Luminous"],
        recommended_for="Cosplay, landscapes, creative stories",
        demo_eq="contrast=1.18:saturation=1.48:brightness=0.04:gamma=1.05",
        demo_hue="h=-10:s=1.22",
    ),
}


RESOLUTION_MAP: dict[str, dict] = {
    "720p": {"label": "720p HD", "width": 1280, "height": 720, "premium": False, "credit_multiplier": 1.0},
    "1080p": {"label": "1080p Full HD", "width": 1920, "height": 1080, "premium": False, "credit_multiplier": 1.5},
    "1440p": {"label": "1440p 2K QHD", "width": 2560, "height": 1440, "premium": True, "credit_multiplier": 2.4},
    "2160p": {"label": "2160p 4K UHD", "width": 3840, "height": 2160, "premium": True, "credit_multiplier": 4.0},
}

PROCESSING_STAGES: list[dict] = [
    {"index": 1, "key": "uploading", "label": "Uploading video"},
    {"index": 2, "key": "extracting", "label": "Extracting video frames"},
    {"index": 3, "key": "analyzing", "label": "Analyzing video content"},
    {"index": 4, "key": "transforming", "label": "Applying anime transformation"},
    {"index": 5, "key": "consistency", "label": "Maintaining frame consistency"},
    {"index": 6, "key": "audio", "label": "Restoring original audio"},
    {"index": 7, "key": "upscaling", "label": "AI upscaling to selected resolution"},
    {"index": 8, "key": "rendering", "label": "Rendering final video"},
    {"index": 9, "key": "ready", "label": "Download ready"},
]


def get_style(style_id: str) -> AnimeStyle | None:
    return ANIME_STYLES.get(style_id)


def list_styles() -> list[AnimeStyle]:
    return list(ANIME_STYLES.values())
