import hashlib
import hmac
from pathlib import Path
from shutil import copyfileobj
import time
from typing import BinaryIO
from urllib.parse import urlencode

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings


class StorageService:
    """Unified storage layer for local disk (dev/demo) and S3-compatible object storage."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.backend = self.settings.storage_backend
        self.local_root = Path(self.settings.local_storage_root)
        if self.backend == "local":
            for sub in ("uploads", "outputs", "previews", "work"):
                (self.local_root / sub).mkdir(parents=True, exist_ok=True)
            self._s3 = None
        else:
            self._s3 = boto3.client(
                "s3",
                endpoint_url=self.settings.s3_endpoint_url or None,
                region_name=self.settings.s3_region,
                aws_access_key_id=self.settings.s3_access_key_id,
                aws_secret_access_key=self.settings.s3_secret_access_key,
            )

    def save_stream(self, key: str, stream: BinaryIO, content_type: str = "video/mp4") -> int:
        if self.backend == "local":
            dest = self._local_path(key)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("wb") as out:
                copyfileobj(stream, out, length=1024 * 1024)
            return dest.stat().st_size

        assert self._s3 is not None
        self._s3.upload_fileobj(
            stream,
            self.settings.s3_bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
        head = self._s3.head_object(Bucket=self.settings.s3_bucket, Key=key)
        return int(head["ContentLength"])

    def save_file(self, key: str, local_file: Path, content_type: str = "video/mp4") -> int:
        if self.backend == "local":
            dest = self._local_path(key)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if local_file.resolve() != dest.resolve():
                with local_file.open("rb") as src, dest.open("wb") as dst:
                    copyfileobj(src, dst, length=1024 * 1024)
            return dest.stat().st_size

        assert self._s3 is not None
        self._s3.upload_file(
            str(local_file),
            self.settings.s3_bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
        return local_file.stat().st_size

    def download_to_path(self, key: str, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if self.backend == "local":
            src = self._local_path(key)
            if not src.exists():
                raise FileNotFoundError(f"Stored file missing: {key}")
            if src.resolve() != dest.resolve():
                with src.open("rb") as fin, dest.open("wb") as fout:
                    copyfileobj(fin, fout, length=1024 * 1024)
            return dest

        assert self._s3 is not None
        self._s3.download_file(self.settings.s3_bucket, key, str(dest))
        return dest

    def get_local_path(self, key: str) -> Path:
        if self.backend != "local":
            raise RuntimeError("Direct local path requested while using S3 storage.")
        return self._local_path(key)

    def get_signed_url(self, key: str, filename: str | None = None, download: bool = False) -> str:
        """Return a presigned S3 URL or HMAC-signed local download URL."""
        if self.backend == "s3":
            assert self._s3 is not None
            params: dict[str, str] = {"Bucket": self.settings.s3_bucket, "Key": key}
            if download and filename:
                params["ResponseContentDisposition"] = f'attachment; filename="{filename}"'
            return self._s3.generate_presigned_url(
                ClientMethod="get_object",
                Params=params,
                ExpiresIn=self.settings.signed_url_expiry_seconds,
            )
        expires = int(time.time()) + self.settings.signed_url_expiry_seconds
        sig = sign_storage_key(key, expires, download, self.settings.jwt_secret_key)
        query = {"expires": str(expires), "sig": sig}
        if download:
            query["download"] = "1"
        if filename:
            query["filename"] = filename
        return f"{self.settings.public_backend_url}{self.settings.api_prefix}/storage/local/{key}?{urlencode(query)}"

    def delete(self, key: str) -> None:
        if not key:
            return
        if self.backend == "local":
            target = self._local_path(key)
            if target.exists():
                target.unlink(missing_ok=True)
            return
        assert self._s3 is not None
        try:
            self._s3.delete_object(Bucket=self.settings.s3_bucket, Key=key)
        except ClientError:
            pass

    def _local_path(self, key: str) -> Path:
        candidate = (self.local_root / key).resolve()
        if not str(candidate).startswith(str(self.local_root.resolve())):
            raise ValueError("Invalid storage key path traversal attempt.")
        return candidate


def sign_storage_key(key: str, expires: int, download: bool, secret: str) -> str:
    payload = f"{key}:{expires}:{int(download)}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def verify_storage_signature(key: str, expires: int, download: bool, sig: str, secret: str) -> bool:
    if expires < int(time.time()):
        return False
    expected = sign_storage_key(key, expires, download, secret)
    return hmac.compare_digest(expected, sig)


def get_storage() -> StorageService:
    return StorageService()
