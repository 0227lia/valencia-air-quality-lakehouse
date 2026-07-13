"""Reliable download and provenance manifest handling for the public CSV."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from .constants import SOURCE_URL


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_manifest(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def manifest_for_file(path: Path, source_url: str, source_type: str) -> dict[str, Any]:
    """Create compact provenance metadata without serializing a local absolute path."""

    return {
        "source_url": source_url,
        "source_type": source_type,
        "retrieved_at": datetime.now(UTC).isoformat(),
        "file_name": path.name,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def download_official_source(destination: Path, manifest_path: Path) -> dict[str, Any]:
    """Stream the publisher distribution and atomically replace a previous local copy."""

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.with_suffix(destination.suffix + ".part")
    request = Request(
        SOURCE_URL,
        headers={"User-Agent": "valencia-air-quality-lakehouse/1.0 (portfolio reproducibility)"},
    )
    digest = hashlib.sha256()

    try:
        with urlopen(request, timeout=90) as response:  # noqa: S310 - official HTTPS endpoint
            with temporary_path.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    digest.update(chunk)
                    output.write(chunk)
            headers = response.headers
            manifest = {
                "source_url": SOURCE_URL,
                "source_type": "official_public_distribution",
                "retrieved_at": datetime.now(UTC).isoformat(),
                "file_name": destination.name,
                "bytes": temporary_path.stat().st_size,
                "sha256": digest.hexdigest(),
                "content_type": headers.get("Content-Type"),
                "content_length": headers.get("Content-Length"),
                "last_modified": headers.get("Last-Modified"),
                "etag": headers.get("ETag"),
            }
        temporary_path.replace(destination)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    write_manifest(manifest_path, manifest)
    return manifest
