from unittest.mock import MagicMock, patch

import pytest

from app.config import Settings
from app.services.ai_providers import AIProviderClient, AIProviderError
from app.styles import get_style


def _mock_stream_response(payload: bytes):
    cm = MagicMock()
    cm.__enter__.return_value.raise_for_status.return_value = None
    cm.__enter__.return_value.iter_bytes.return_value = [payload]
    return cm


def test_fal_stylize_and_upscale_payload_shape(tmp_path):
    settings = Settings(
        fal_key="fal_test_secret",
        ai_provider="fal",
    )
    client = AIProviderClient(settings)
    src = tmp_path / "seg.mp4"
    src.write_bytes(b"seg")
    out = tmp_path / "out.mp4"
    style = get_style("japanese-anime")

    mock_http = MagicMock()
    mock_http.__enter__.return_value = mock_http
    submit_resp = MagicMock(status_code=200)
    submit_resp.json.return_value = {
        "status_url": "https://queue.fal.run/status/1",
        "response_url": "https://queue.fal.run/result/1",
    }
    status_resp = MagicMock(status_code=200)
    status_resp.json.return_value = {"status": "COMPLETED"}
    result_resp = MagicMock(status_code=200)
    result_resp.json.return_value = {"video": {"url": "https://cdn.example/out.mp4"}}

    mock_http.post.return_value = submit_resp
    mock_http.get.side_effect = [status_resp, result_resp]
    mock_http.stream.return_value = _mock_stream_response(b"anime-mp4")

    with (
        patch("app.services.ai_providers.httpx.Client", return_value=mock_http),
        patch("app.services.ai_providers.time.sleep"),
    ):
        client.stylize_segment(
            provider="fal",
            segment_url="https://s3.example/seg.mp4",
            segment_path=src,
            style=style,
            prompt="Expressive eyes",
            seed=1234,
            target_fps=24.0,
            output_path=out,
        )

    assert out.read_bytes() == b"anime-mp4"
    post_call = mock_http.post.call_args
    assert "fal-ai/animatediff-v2v" in post_call.args[0]
    assert post_call.kwargs["headers"]["Authorization"] == "Key fal_test_secret"
    assert post_call.kwargs["json"]["seed"] == 1234
    assert post_call.kwargs["json"]["video_url"] == "https://s3.example/seg.mp4"


def test_replicate_upscale_maps_4k_resolution(tmp_path):
    settings = Settings(
        replicate_api_token="r8_test_secret",
        ai_provider="replicate",
    )
    client = AIProviderClient(settings)
    src = tmp_path / "stitched.mp4"
    src.write_bytes(b"video")
    out = tmp_path / "upscaled.mp4"

    mock_http = MagicMock()
    mock_http.__enter__.return_value = mock_http
    create_resp = MagicMock(status_code=201)
    create_resp.json.return_value = {
        "status": "succeeded",
        "output": "https://replicate.delivery/upscaled.mp4",
        "urls": {"get": "https://api.replicate.com/v1/predictions/abc"},
    }
    mock_http.post.return_value = create_resp
    mock_http.stream.return_value = _mock_stream_response(b"4k-mp4")

    with patch("app.services.ai_providers.httpx.Client", return_value=mock_http):
        client.upscale_video(
            provider="replicate",
            video_url="https://s3.example/stitched.mp4",
            video_path=src,
            scale_factor=2.0,
            target_label="2160p",
            output_path=out,
        )

    assert out.read_bytes() == b"4k-mp4"
    body = mock_http.post.call_args.kwargs["json"]
    assert body["input"]["resolution"] == "4K"
    assert body["input"]["model"] == "RealESRGAN_x4plus"


def test_unsupported_provider_raises(tmp_path):
    client = AIProviderClient(Settings())
    with pytest.raises(AIProviderError):
        client.stylize_segment(
            provider="unknown",
            segment_url="https://example.com/a.mp4",
            segment_path=tmp_path / "a.mp4",
            style=get_style("japanese-anime"),
            prompt="test",
            seed=1,
            target_fps=24.0,
            output_path=tmp_path / "b.mp4",
        )
