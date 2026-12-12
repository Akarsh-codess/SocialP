"""Object storage and CDN abstraction (never persist large user media on ephemeral app disk)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from flask import current_app


@dataclass
class StorageDescriptor:
    backend: str
    object_key: str
    public_url: str | None
    presigned_ready: bool


class StorageService:
    """Routes media storage to S3/R2 + CDN in production or local temp directory in dev."""

    @staticmethod
    def describe_backend() -> dict:
        backend = current_app.config.get("STORAGE_BACKEND", "local")
        cdn_base = current_app.config.get("CDN_BASE_URL", "")
        s3_bucket = os.getenv("S3_BUCKET", "")
        return {
            "backend": backend,
            "cdn_configured": bool(cdn_base),
            "object_storage_configured": bool(backend == "s3" and s3_bucket),
            "ephemeral_warning": (
                "Local temp storage is for development only; configure S3/R2 object storage before user media uploads."
                if backend != "s3"
                else None
            ),
        }

    @staticmethod
    def build_object_reference(object_key: str) -> StorageDescriptor:
        cleaned_key = object_key.lstrip("/")
        backend = current_app.config.get("STORAGE_BACKEND", "local")
        cdn_base = (current_app.config.get("CDN_BASE_URL") or "").rstrip("/")

        if backend == "s3":
            public_url = f"{cdn_base}/{cleaned_key}" if cdn_base else None
            return StorageDescriptor(
                backend="s3",
                object_key=cleaned_key,
                public_url=public_url,
                presigned_ready=bool(os.getenv("S3_BUCKET") and os.getenv("S3_ACCESS_KEY_ID")),
            )

        temp_dir = Path(current_app.root_path).parent / "tmp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        return StorageDescriptor(
            backend="local_temp",
            object_key=cleaned_key,
            public_url=None,
            presigned_ready=False,
        )
