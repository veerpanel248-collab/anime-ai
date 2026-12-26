import os
from pathlib import Path
import tempfile

# Configure isolated test environment BEFORE importing application modules.
_TEST_TMP_DIR = tempfile.TemporaryDirectory(prefix="anime_ai_tests_")
_TEST_ROOT = Path(_TEST_TMP_DIR.name)
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEST_ROOT / 'test.db').as_posix()}"
os.environ["LOCAL_STORAGE_ROOT"] = str(_TEST_ROOT / "storage")
os.environ["STORAGE_BACKEND"] = "local"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-not-for-production-use-0123456789"
os.environ["AI_PROVIDER"] = "demo"
os.environ["ALLOW_DEMO_MODE"] = "true"
os.environ["FAL_KEY"] = ""
os.environ["REPLICATE_API_TOKEN"] = ""
os.environ["RUN_JOBS_INLINE"] = "true"
os.environ["STRIPE_SECRET_KEY"] = ""
os.environ["STRIPE_WEBHOOK_SECRET"] = ""
os.environ["STRIPE_PREMIUM_PRICE_ID"] = ""
os.environ["ENVIRONMENT"] = "development"

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import User, VideoAsset


@pytest.fixture(autouse=True)
def reset_database():
    """Recreate schema and clear settings cache before each test for full isolation."""
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def registered_user(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Creator",
            "email": "creator@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture()
def auth_headers(registered_user):
    return {"Authorization": f"Bearer {registered_user['access_token']}"}


@pytest.fixture()
def premium_user(db_session, registered_user):
    user = db_session.get(User, registered_user["user"]["id"])
    assert user is not None
    user.plan = "premium"
    user.credits_balance = 2000
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def sample_video(db_session, registered_user):
    """Create a stored source video asset record and matching file on local test disk."""
    settings = get_settings()
    user_id = registered_user["user"]["id"]
    rel_key = f"uploads/{user_id}/sample_video.mp4"
    abs_path = Path(settings.local_storage_root) / rel_key
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 1024)

    asset = VideoAsset(
        id="vid_test_001",
        user_id=user_id,
        original_filename="clip.mp4",
        content_type="video/mp4",
        storage_key=rel_key,
        file_size_bytes=abs_path.stat().st_size,
        duration_seconds=10.0,
        width=1280,
        height=720,
        fps=24.0,
        has_audio=True,
        codec="h264",
    )
    db_session.add(asset)
    db_session.commit()
    db_session.refresh(asset)
    return asset
