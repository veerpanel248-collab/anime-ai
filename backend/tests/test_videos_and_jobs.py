from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from app.config import get_settings
from app.models import ConversionJob, User, VideoAsset
from app.services.ffmpeg_service import VideoMetadata
from app.services.pipeline import run_conversion_pipeline
from app.tasks.video_tasks import cleanup_expired_assets


def test_upload_validation_and_success(client, auth_headers):
    bad_ext = client.post(
        "/api/v1/videos/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers=auth_headers,
    )
    assert bad_ext.status_code == 400

    empty = client.post(
        "/api/v1/videos/upload",
        files={"file": ("empty.mp4", b"", "video/mp4")},
        headers=auth_headers,
    )
    assert empty.status_code == 400

    fake_meta = VideoMetadata(
        duration_seconds=8.5,
        width=1920,
        height=1080,
        fps=30.0,
        has_audio=True,
        codec="h264",
    )
    with patch("app.routers.videos.probe_video", return_value=fake_meta):
        ok = client.post(
            "/api/v1/videos/upload",
            files={"file": ("test.mp4", b"\x00\x00\x00\x18ftypmp42data", "video/mp4")},
            headers=auth_headers,
        )
    assert ok.status_code == 201, ok.text
    body = ok.json()
    assert body["width"] == 1920
    assert body["height"] == 1080
    assert body["has_audio"] is True
    assert body["preview_url"]


def test_free_plan_gates_4k_and_duration_limit(client, auth_headers, db_session, sample_video):
    res_4k = client.post(
        "/api/v1/jobs",
        json={
            "video_id": sample_video.id,
            "style_id": "japanese-anime",
            "target_resolution": "2160p",
        },
        headers=auth_headers,
    )
    assert res_4k.status_code == 402

    res_2k = client.post(
        "/api/v1/jobs",
        json={
            "video_id": sample_video.id,
            "style_id": "japanese-anime",
            "target_resolution": "1440p",
        },
        headers=auth_headers,
    )
    assert res_2k.status_code == 402

    sample_video.duration_seconds = 60.0
    db_session.commit()
    res_long = client.post(
        "/api/v1/jobs",
        json={
            "video_id": sample_video.id,
            "style_id": "studio-ghibli",
            "target_resolution": "1080p",
            "trim_start": 0,
            "trim_end": 45.0,
        },
        headers=auth_headers,
    )
    assert res_long.status_code == 400
    assert "30s" in res_long.json()["detail"]


def test_job_creation_premium_4k_and_cross_user_isolation(
    client,
    auth_headers,
    premium_user,
    sample_video,
):
    with patch("app.routers.jobs.run_conversion_pipeline") as mock_pipeline:
        created = client.post(
            "/api/v1/jobs",
            json={
                "video_id": sample_video.id,
                "style_id": "cyberpunk-anime",
                "prompt": "Neon rain night city",
                "target_resolution": "2160p",
                "preserve_audio": True,
                "trim_start": 0.0,
                "trim_end": 5.0,
            },
            headers=auth_headers,
        )
    assert created.status_code == 201, created.text
    job = created.json()
    assert job["is_demo_mode"] is True
    assert job["target_resolution"] == "2160p"
    assert job["credits_charged"] > 0
    assert mock_pipeline.call_count == 1

    other = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Other User",
            "email": "other@example.com",
            "password": "OtherPassword123!",
        },
    )
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    assert client.get(f"/api/v1/jobs/{job['id']}", headers=other_headers).status_code == 404
    assert client.delete(f"/api/v1/jobs/{job['id']}", headers=other_headers).status_code == 404


def test_pipeline_failure_auto_refunds_credits_and_supports_retry(
    client,
    auth_headers,
    db_session,
    registered_user,
    sample_video,
):
    initial_credits = registered_user["user"]["credits_balance"]

    with patch("app.routers.jobs.run_conversion_pipeline"):
        resp = client.post(
            "/api/v1/jobs",
            json={
                "video_id": sample_video.id,
                "style_id": "japanese-anime",
                "target_resolution": "720p",
                "trim_start": 0.0,
                "trim_end": 5.0,
            },
            headers=auth_headers,
        )
    assert resp.status_code == 201
    job_id = resp.json()["id"]

    with patch("app.services.pipeline.trim_video", side_effect=RuntimeError("ffmpeg boom")):
        try:
            run_conversion_pipeline(db_session, job_id)
        except RuntimeError:
            pass

    db_session.expire_all()
    job = db_session.get(ConversionJob, job_id)
    user = db_session.get(User, registered_user["user"]["id"])
    assert job.status == "failed"
    assert job.credits_charged == 0
    assert user.credits_balance == initial_credits
    assert "ffmpeg boom" in (job.error_message or "")

    with patch("app.routers.jobs.run_conversion_pipeline"):
        retried = client.post(f"/api/v1/jobs/{job_id}/retry", headers=auth_headers)
    assert retried.status_code == 200
    assert retried.json()["retry_count"] == 1
    assert retried.json()["status"] == "queued"


def test_cleanup_expired_assets_deletes_files(db_session, registered_user, sample_video):
    settings = get_settings()
    out_key = "outputs/expired_job/anime_1080p.mp4"
    out_path = Path(settings.local_storage_root) / out_key
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(b"output-bytes")

    expired_job = ConversionJob(
        id="job_expired_01",
        user_id=registered_user["user"]["id"],
        video_id=sample_video.id,
        style_id="japanese-anime",
        target_resolution="1080p",
        status="completed",
        output_storage_key=out_key,
        expires_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )
    sample_video.expires_at = datetime.now(timezone.utc) - timedelta(hours=2)
    db_session.add(expired_job)
    db_session.commit()

    stats = cleanup_expired_assets()
    assert stats["expired_jobs_cleaned"] == 1
    assert stats["expired_videos_cleaned"] == 1
    assert not out_path.exists()

    db_session.expire_all()
    refreshed_job = db_session.get(ConversionJob, "job_expired_01")
    refreshed_video = db_session.get(VideoAsset, sample_video.id)
    assert refreshed_job.status == "expired"
    assert refreshed_job.output_storage_key is None
    assert refreshed_video.deleted_at is not None
