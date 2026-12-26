import base64
from pathlib import Path
import time

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import Settings
from app.styles import AnimeStyle


class AIProviderError(RuntimeError):
    """Raised when an upstream video-to-video or upscaler AI API fails."""


class AIProviderClient:
    """
    Server-side adapter for real AI video-to-video stylization & Real-ESRGAN video upscaling.
    API keys stay strictly on the backend and are never returned to clients.

    Supported real providers:
      - fal.ai:   fal-ai/animatediff-v2v  +  fal-ai/video-upscaler (Real-ESRGAN)
      - Replicate: philz1337x/video-style-transfer  +  lucataco/real-esrgan-video
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=15), reraise=True)
    def stylize_segment(
        self,
        *,
        provider: str,
        segment_url: str | None,
        segment_path: Path,
        style: AnimeStyle,
        prompt: str,
        seed: int,
        target_fps: float,
        output_path: Path,
    ) -> Path:
        full_prompt = prompt.strip() or style.default_prompt
        if provider == "fal":
            return self._fal_stylize(
                segment_url=segment_url,
                segment_path=segment_path,
                style=style,
                prompt=full_prompt,
                seed=seed,
                output_path=output_path,
            )
        if provider == "replicate":
            return self._replicate_stylize(
                segment_url=segment_url,
                segment_path=segment_path,
                style=style,
                prompt=full_prompt,
                target_fps=target_fps,
                output_path=output_path,
            )
        raise AIProviderError(f"Unsupported AI provider for stylization: {provider}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=15), reraise=True)
    def upscale_video(
        self,
        *,
        provider: str,
        video_url: str | None,
        video_path: Path,
        scale_factor: float,
        target_label: str,
        output_path: Path,
    ) -> Path:
        if provider == "fal":
            return self._fal_upscale(
                video_url=video_url,
                video_path=video_path,
                scale_factor=max(1.0, min(4.0, round(scale_factor, 2))),
                output_path=output_path,
            )
        if provider == "replicate":
            return self._replicate_upscale(
                video_url=video_url,
                video_path=video_path,
                target_label=target_label,
                output_path=output_path,
            )
        raise AIProviderError(f"Unsupported AI provider for upscaling: {provider}")

    # ── fal.ai queue helpers ──────────────────────────────────────────────────
    def _file_to_data_uri(self, path: Path, mime: str = "video/mp4") -> str:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    def _fal_run_queue(self, model_id: str, payload: dict) -> dict:
        if not self.settings.fal_key:
            raise AIProviderError("FAL_KEY is not configured on the backend.")
        headers = {
            "Authorization": f"Key {self.settings.fal_key}",
            "Content-Type": "application/json",
        }
        submit_url = f"https://queue.fal.run/{model_id}"
        with httpx.Client(timeout=60.0) as client:
            submit_resp = client.post(submit_url, headers=headers, json=payload)
            if submit_resp.status_code >= 400:
                raise AIProviderError(f"fal.ai submit failed ({submit_resp.status_code}): {submit_resp.text[:400]}")
            ticket = submit_resp.json()
            status_url = ticket["status_url"]
            response_url = ticket["response_url"]

            deadline = time.monotonic() + 900  # 15 min per segment
            while time.monotonic() < deadline:
                time.sleep(3.0)
                st = client.get(status_url, headers=headers)
                if st.status_code >= 400:
                    raise AIProviderError(f"fal.ai status check failed: {st.text[:300]}")
                status_data = st.json()
                state = status_data.get("status")
                if state == "COMPLETED":
                    res = client.get(response_url, headers=headers)
                    if res.status_code >= 400:
                        raise AIProviderError(f"fal.ai result fetch failed: {res.text[:300]}")
                    return res.json()
                if state in ("FAILED", "ERROR", "CANCELLED"):
                    raise AIProviderError(f"fal.ai job {state}: {status_data}")
        raise AIProviderError("fal.ai job timed out while processing segment.")

    def _fal_stylize(
        self,
        *,
        segment_url: str | None,
        segment_path: Path,
        style: AnimeStyle,
        prompt: str,
        seed: int,
        output_path: Path,
    ) -> Path:
        video_ref = segment_url or self._file_to_data_uri(segment_path)
        payload = {
            "video_url": video_ref,
            "prompt": prompt,
            "negative_prompt": style.negative_prompt,
            "base_model": style.fal_base_model,
            "num_inference_steps": 25,
            "guidance_scale": 7.0,
            "select_every_nth_frame": 1,
            "seed": seed,
        }
        result = self._fal_run_queue(self.settings.fal_v2v_model, payload)
        out_url = result.get("video", {}).get("url")
        if not out_url:
            raise AIProviderError(f"fal.ai returned no video URL: {result}")
        return self._download_file(out_url, output_path)

    def _fal_upscale(
        self,
        *,
        video_url: str | None,
        video_path: Path,
        scale_factor: float,
        output_path: Path,
    ) -> Path:
        video_ref = video_url or self._file_to_data_uri(video_path)
        payload = {
            "video_url": video_ref,
            "scale": scale_factor,
            "enable_safety_checker": True,
        }
        result = self._fal_run_queue(self.settings.fal_upscaler_model, payload)
        out_url = result.get("video", {}).get("url")
        if not out_url:
            raise AIProviderError(f"fal.ai upscaler returned no video URL: {result}")
        return self._download_file(out_url, output_path)

    # ── Replicate helpers ─────────────────────────────────────────────────────
    def _replicate_upload_file(self, path: Path) -> str:
        assert self.settings.replicate_api_token
        headers = {"Authorization": f"Bearer {self.settings.replicate_api_token}"}
        with httpx.Client(timeout=120.0) as client, path.open("rb") as fh:
            resp = client.post(
                "https://api.replicate.com/v1/files",
                headers=headers,
                files={"content": (path.name, fh, "video/mp4")},
            )
            if resp.status_code >= 400:
                raise AIProviderError(f"Replicate file upload failed ({resp.status_code}): {resp.text[:300]}")
            return resp.json()["urls"]["get"]

    def _replicate_run(self, version_or_model: str, model_input: dict) -> str:
        if not self.settings.replicate_api_token:
            raise AIProviderError("REPLICATE_API_TOKEN is not configured on the backend.")
        headers = {
            "Authorization": f"Bearer {self.settings.replicate_api_token}",
            "Content-Type": "application/json",
        }
        if ":" in version_or_model:
            _, version_hash = version_or_model.split(":", 1)
            endpoint = "https://api.replicate.com/v1/predictions"
            body = {"version": version_hash, "input": model_input}
        else:
            endpoint = f"https://api.replicate.com/v1/models/{version_or_model}/predictions"
            body = {"input": model_input}

        with httpx.Client(timeout=60.0) as client:
            resp = client.post(endpoint, headers=headers, json=body)
            if resp.status_code >= 400:
                raise AIProviderError(f"Replicate prediction failed ({resp.status_code}): {resp.text[:400]}")
            pred = resp.json()
            poll_url = pred["urls"]["get"]

            deadline = time.monotonic() + 900
            while time.monotonic() < deadline:
                if pred["status"] == "succeeded":
                    output = pred.get("output")
                    if isinstance(output, str):
                        return output
                    if isinstance(output, list) and output:
                        return str(output[0])
                    raise AIProviderError(f"Replicate succeeded with unexpected output: {output}")
                if pred["status"] in ("failed", "canceled"):
                    raise AIProviderError(f"Replicate prediction {pred['status']}: {pred.get('error')}")
                time.sleep(3.0)
                poll = client.get(poll_url, headers=headers)
                if poll.status_code >= 400:
                    raise AIProviderError(f"Replicate poll error: {poll.text[:300]}")
                pred = poll.json()
        raise AIProviderError("Replicate prediction timed out.")

    def _replicate_stylize(
        self,
        *,
        segment_url: str | None,
        segment_path: Path,
        style: AnimeStyle,
        prompt: str,
        target_fps: float,
        output_path: Path,
    ) -> Path:
        video_ref = segment_url or self._replicate_upload_file(segment_path)
        out_url = self._replicate_run(
            self.settings.replicate_v2v_version,
            {
                "video": video_ref,
                "prompt": prompt,
                "negative_prompt": style.negative_prompt,
                "target_fps": max(12, min(60, int(round(target_fps)))),
                "cfg_scale": 5.0,
                "num_inference_steps": 18,
                "animatediff_batch_size": 24,
                "animatediff_stride": 16,
            },
        )
        return self._download_file(out_url, output_path)

    def _replicate_upscale(
        self,
        *,
        video_url: str | None,
        video_path: Path,
        target_label: str,
        output_path: Path,
    ) -> Path:
        video_ref = video_url or self._replicate_upload_file(video_path)
        replicate_res = "4K" if target_label == "2160p" else ("2K" if target_label == "1440p" else "FHD")
        out_url = self._replicate_run(
            self.settings.replicate_upscaler_version,
            {
                "model": "RealESRGAN_x4plus",
                "resolution": replicate_res,
                "video_path": video_ref,
            },
        )
        return self._download_file(out_url, output_path)

    def _download_file(self, url: str, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(timeout=300.0, follow_redirects=True) as client:
            with client.stream("GET", url) as resp:
                resp.raise_for_status()
                with dest.open("wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                        fh.write(chunk)
        return dest
