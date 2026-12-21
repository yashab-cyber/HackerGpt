import hashlib
import re
from abc import ABC, abstractmethod
from pathlib import Path

import boto3

from app.core.config import get_settings

_SAFE_SEGMENT = re.compile(r"[^a-zA-Z0-9._-]")


def sanitize_artifact_key(key: str) -> str:
    parts = [p for p in key.replace("\\", "/").split("/") if p and p not in (".", "..")]
    cleaned = [_SAFE_SEGMENT.sub("_", p) for p in parts]
    if not cleaned:
        raise ValueError("Invalid artifact key.")
    return "/".join(cleaned)


class ArtifactStorage(ABC):
    @abstractmethod
    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> dict:
        ...

    @abstractmethod
    def get_bytes(self, key: str) -> bytes:
        ...

    @abstractmethod
    def exists(self, key: str) -> bool:
        ...


class LocalArtifactStorage(ArtifactStorage):
    def __init__(self, root_dir: str) -> None:
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        safe = sanitize_artifact_key(key)
        target = (self.root / safe).resolve()
        if self.root not in target.parents and target != self.root:
            raise ValueError("Path traversal blocked in artifact storage.")
        return target

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> dict:
        target = self._resolve(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return {
            "backend": "local",
            "key": sanitize_artifact_key(key),
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "content_type": content_type,
        }

    def get_bytes(self, key: str) -> bytes:
        target = self._resolve(key)
        return target.read_bytes()

    def exists(self, key: str) -> bool:
        return self._resolve(key).is_file()


class S3ArtifactStorage(ArtifactStorage):
    def __init__(self, bucket: str, region: str, endpoint_url: str = "") -> None:
        settings = get_settings()
        self.bucket = bucket
        self.client = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint_url or None,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
        )

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> dict:
        safe = sanitize_artifact_key(key)
        self.client.put_object(Bucket=self.bucket, Key=safe, Body=data, ContentType=content_type)
        return {
            "backend": "s3",
            "key": safe,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "content_type": content_type,
        }

    def get_bytes(self, key: str) -> bytes:
        safe = sanitize_artifact_key(key)
        obj = self.client.get_object(Bucket=self.bucket, Key=safe)
        return obj["Body"].read()

    def exists(self, key: str) -> bool:
        safe = sanitize_artifact_key(key)
        try:
            self.client.head_object(Bucket=self.bucket, Key=safe)
            return True
        except Exception:
            return False


def get_storage() -> ArtifactStorage:
    settings = get_settings()
    if settings.STORAGE_BACKEND == "s3" and settings.S3_BUCKET:
        return S3ArtifactStorage(settings.S3_BUCKET, settings.S3_REGION, settings.S3_ENDPOINT_URL)
    return LocalArtifactStorage(settings.ARTIFACT_STORAGE_PATH)
