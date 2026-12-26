import time

import pytest

from app.storage import (
    get_storage,
    sign_storage_key,
    verify_storage_signature,
)


def test_hmac_signature_lifecycle():
    secret = "unit-test-secret"
    key = "outputs/job1/anime_1080p.mp4"
    future = int(time.time()) + 300
    sig = sign_storage_key(key, future, download=True, secret=secret)

    assert verify_storage_signature(key, future, True, sig, secret) is True
    assert verify_storage_signature(key, future, False, sig, secret) is False
    assert verify_storage_signature("outputs/other.mp4", future, True, sig, secret) is False
    assert verify_storage_signature(key, int(time.time()) - 10, True, sig, secret) is False
    assert verify_storage_signature(key, future, True, "bad-sig", secret) is False


def test_storage_blocks_path_traversal():
    storage = get_storage()
    outside_key = "/".join(["..", "..", "outside", "secret.txt"])
    with pytest.raises(ValueError):
        storage.get_local_path(outside_key)


def test_local_storage_endpoint_requires_valid_signature(client, sample_video):
    denied = client.get(
        f"/api/v1/storage/local/{sample_video.storage_key}?expires=9999999999&sig=invalid"
    )
    assert denied.status_code == 403

    signed_url = get_storage().get_signed_url(sample_video.storage_key, filename="clip.mp4", download=True)
    path_and_query = signed_url.split("/api/v1", 1)[1]
    ok = client.get(f"/api/v1{path_and_query}")
    assert ok.status_code == 200
    assert "attachment" in ok.headers.get("content-disposition", "")
