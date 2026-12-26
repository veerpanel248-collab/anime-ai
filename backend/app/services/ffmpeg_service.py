from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import subprocess

from app.styles import AnimeStyle


class FFmpegError(RuntimeError):
    """Raised when ffprobe or ffmpeg returns a non-zero exit status."""


@dataclass
class VideoMetadata:
    duration_seconds: float
    width: int
    height: int
    fps: float
    has_audio: bool
    codec: str


def _run(cmd: list[str], timeout: int = 1800) -> str:
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise FFmpegError(f"FFmpeg command failed: {' '.join(cmd[:6])} ... {proc.stderr[-600:]}")
    return proc.stdout


def probe_video(path: Path) -> VideoMetadata:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    raw = _run(cmd, timeout=60)
    data = json.loads(raw)
    streams = data.get("streams", [])
    fmt = data.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video_stream:
        raise FFmpegError("Uploaded file does not contain a readable video track.")

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    width = int(video_stream.get("width") or 0)
    height = int(video_stream.get("height") or 0)
    if width <= 0 or height <= 0:
        raise FFmpegError("Invalid video dimensions detected.")

    fps_raw = video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "24/1"
    try:
        fps = float(Fraction(fps_raw))
        if fps <= 0 or fps > 240:
            fps = 24.0
    except (ValueError, ZeroDivisionError):
        fps = 24.0

    duration = float(fmt.get("duration") or video_stream.get("duration") or 0.0)
    if duration <= 0:
        raise FFmpegError("Could not determine video duration.")

    codec = str(video_stream.get("codec_name") or "unknown")
    return VideoMetadata(
        duration_seconds=round(duration, 3),
        width=width,
        height=height,
        fps=round(fps, 3),
        has_audio=audio_stream is not None,
        codec=codec,
    )


def trim_video(src: Path, dest: Path, start: float, end: float | None) -> Path:
    cmd = ["ffmpeg", "-y", "-ss", f"{start:.3f}", "-i", str(src)]
    if end is not None and end > start:
        cmd.extend(["-t", f"{end - start:.3f}"])
    cmd.extend([
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(dest),
    ])
    _run(cmd)
    return dest


def extract_audio(src: Path, dest: Path) -> Path | None:
    meta = probe_video(src)
    if not meta.has_audio:
        return None
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vn", "-c:a", "aac", "-b:a", "192k",
        str(dest),
    ]
    _run(cmd)
    return dest


def split_into_segments(src: Path, out_dir: Path, segment_seconds: int = 6) -> list[Path]:
    """Split video into manageable overlapping-safe GOP-aligned segments for V2V processing."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = str(out_dir / "seg_%04d.mp4")
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-force_key_frames", f"expr:gte(t,n_forced*{segment_seconds})",
        "-an",
        "-f", "segment",
        "-segment_time", str(segment_seconds),
        "-reset_timestamps", "1",
        pattern,
    ]
    _run(cmd)
    return sorted(out_dir.glob("seg_*.mp4"))


def apply_demo_style_filter(
    src: Path,
    dest: Path,
    style: AnimeStyle,
    fps: float,
) -> Path:
    """
    DEMO MODE ONLY: Applies deterministic FFmpeg stylization filters (smoothing,
    palette tuning, subtle sharpening) plus an unmistakable DEMO PREVIEW badge.
    Never represented as a real AI video-to-video conversion.
    """
    vf_parts = [
        "hqdn3d=3:2:6:4",
        style.demo_eq,
        f"hue={style.demo_hue}",
        "unsharp=5:5:0.85:5:5:0.0",
        f"fps={fps:.3f}",
        "format=yuv420p",
    ]
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)
    if font_path:
        vf_parts.append(
            f"drawtext=fontfile={font_path}:text='DEMO PREVIEW - NOT AI CONVERSION':"
            "x=18:y=h-th-18:fontsize=max(14\\,h/38):fontcolor=white:"
            "box=1:boxcolor=0x4c1d95@0.82:boxborderw=8"
        )

    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vf", ",".join(vf_parts),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-an",
        "-movflags", "+faststart",
        str(dest),
    ]
    _run(cmd)
    return dest


def concat_segments(segments: list[Path], dest: Path, target_fps: float) -> Path:
    """Concatenate processed segments smoothly while normalizing frame rate and reducing flicker."""
    if len(segments) == 1:
        cmd = [
            "ffmpeg", "-y", "-i", str(segments[0]),
            "-vf", f"deflicker=mode=pm:size=5,fps={target_fps:.3f},format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-an", "-movflags", "+faststart",
            str(dest),
        ]
        _run(cmd)
        return dest

    list_file = dest.parent / "concat_list.txt"
    with list_file.open("w", encoding="utf-8") as fh:
        for seg in segments:
            safe_path = str(seg.resolve()).replace("'", "'\\''")
            fh.write(f"file '{safe_path}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-vf", f"deflicker=mode=pm:size=5,fps={target_fps:.3f},format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-an", "-movflags", "+faststart",
        str(dest),
    ]
    _run(cmd)
    return dest


def scale_with_aspect_preservation(
    src: Path,
    dest: Path,
    max_width: int,
    max_height: int,
    target_fps: float,
) -> Path:
    scale_filter = (
        f"scale='min({max_width},iw)':'min({max_height},ih)':"
        "force_original_aspect_ratio=decrease:flags=lanczos,"
        "pad=ceil(iw/2)*2:ceil(ih/2)*2,"
        f"fps={target_fps:.3f},format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vf", scale_filter,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-an", "-movflags", "+faststart",
        str(dest),
    ]
    _run(cmd)
    return dest


def upscale_fallback_demo_preserve_aspect(
    src: Path,
    dest: Path,
    target_width: int,
    target_height: int,
    target_fps: float,
) -> Path:
    scale_filter = (
        f"scale={target_width}:{target_height}:force_original_aspect_ratio=decrease:flags=lanczos,"
        "pad=ceil(iw/2)*2:ceil(ih/2)*2,"
        "unsharp=3:3:0.5:3:3:0.0,"
        f"fps={target_fps:.3f},format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vf", scale_filter,
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-an", "-movflags", "+faststart",
        str(dest),
    ]
    _run(cmd)
    return dest


def mux_audio(video_src: Path, audio_src: Path | None, dest: Path) -> Path:
    if audio_src is None or not audio_src.exists():
        cmd = [
            "ffmpeg", "-y", "-i", str(video_src),
            "-c:v", "copy", "-an",
            "-movflags", "+faststart",
            str(dest),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_src),
            "-i", str(audio_src),
            "-map", "0:v:0",
            "-map", "1:a:0?",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(dest),
        ]
    _run(cmd)
    return dest


def extract_preview_frame(src: Path, dest: Path, at_seconds: float = 0.5) -> Path:
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{max(0.0, at_seconds):.3f}",
        "-i", str(src),
        "-frames:v", "1",
        "-q:v", "2",
        str(dest),
    ]
    _run(cmd, timeout=60)
    return dest
