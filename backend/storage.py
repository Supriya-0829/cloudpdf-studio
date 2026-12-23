"""Local Cloud Object Storage Simulator with SHA-256 ETags and HMAC Presigned URLs."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode


@dataclass
class StoredObject:
    key: str
    etag: str
    size_bytes: int
    content_type: str
    metadata: Dict[str, Any]
    created_at: float


class CloudObjectStorage:
    """S3-style object storage backed by local disk with path-traversal protection."""

    def __init__(self, base_dir: Path, bucket: str, signing_secret: str) -> None:
        self.bucket = bucket
        self.bucket_dir = (base_dir / bucket).resolve()
        self.bucket_dir.mkdir(parents=True, exist_ok=True)
        self._secret = signing_secret.encode("utf-8")

    def _safe_path(self, key: str) -> Path:
        clean_key = str(key).lstrip("/")
        if not clean_key or ".." in Path(clean_key).parts:
            raise ValueError("Invalid object key")
        target = (self.bucket_dir / clean_key).resolve()
        if not str(target).startswith(str(self.bucket_dir)):
            raise ValueError("Invalid object key")
        return target

    def _meta_path(self, obj_path: Path) -> Path:
        return obj_path.with_suffix(obj_path.suffix + ".meta.json")

    def put_object(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/pdf",
        metadata: Dict[str, Any] | None = None,
    ) -> StoredObject:
        path = self._safe_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        etag = hashlib.sha256(data).hexdigest()[:32]
        now = time.time()
        meta = {
            "key": key,
            "etag": etag,
            "size_bytes": len(data),
            "content_type": content_type,
            "metadata": metadata or {},
            "created_at": now,
        }
        path.write_bytes(data)
        self._meta_path(path).write_text(json.dumps(meta), encoding="utf-8")
        return StoredObject(**meta)

    def get_object(self, key: str) -> Tuple[bytes, StoredObject]:
        path = self._safe_path(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        data = path.read_bytes()
        meta_path = self._meta_path(path)
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        else:
            meta = {
                "key": key,
                "etag": hashlib.sha256(data).hexdigest()[:32],
                "size_bytes": len(data),
                "content_type": "application/pdf",
                "metadata": {},
                "created_at": path.stat().st_mtime,
            }
        return data, StoredObject(**meta)

    def delete_object(self, key: str) -> bool:
        path = self._safe_path(key)
        removed = False
        if path.is_file():
            path.unlink()
            removed = True
        meta_path = self._meta_path(path)
        if meta_path.is_file():
            meta_path.unlink()
        return removed

    def list_objects(self, prefix: str = "") -> List[StoredObject]:
        items: List[StoredObject] = []
        for meta_file in sorted(self.bucket_dir.rglob("*.meta.json")):
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                if prefix and not str(meta.get("key", "")).startswith(prefix):
                    continue
                items.append(StoredObject(**meta))
            except (json.JSONDecodeError, TypeError, KeyError):
                continue
        items.sort(key=lambda obj: obj.created_at, reverse=True)
        return items

    def sign_token(self, key: str, expires: int) -> str:
        msg = f"{self.bucket}:{key}:{expires}".encode("utf-8")
        return hmac.new(self._secret, msg, hashlib.sha256).hexdigest()

    def generate_presigned_url(self, key: str, ttl_seconds: int = 900) -> str:
        expires = int(time.time()) + ttl_seconds
        signature = self.sign_token(key, expires)
        qs = urlencode({"key": key, "expires": str(expires), "signature": signature})
        return f"/api/storage/download?{qs}"

    def verify_presigned_token(self, key: str, expires: int, signature: str) -> bool:
        if expires < int(time.time()):
            return False
        expected = self.sign_token(key, expires)
        return hmac.compare_digest(expected, signature)
