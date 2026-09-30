"""Session tokens (JWT, HS256) and encryption at rest (AES-256-GCM) — PRD sections 8 and 13.

NEUROLENS_JWT_SECRET  signs session tokens. NEUROLENS_DATA_KEY  encrypts strokes, profiles and reports before
they reach the database: base64 of 32 random bytes, or any long random secret (its SHA-256 is used). In production both must be set (Render generates them);
in development they fall back to a key file in the storage folder so data survive restarts.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

TOKEN_HOURS = 24
_DEV_KEYS = Path(os.environ.get("NEUROLENS_STORAGE", Path(__file__).resolve().parents[1] / "storage_data")) / ".dev_keys.json"


def _aes_key(value: str) -> bytes:
    try:
        raw = base64.b64decode(value, validate=True)
        if len(raw) == 32:
            return raw
    except (binascii.Error, ValueError):
        pass
    return hashlib.sha256(value.encode()).digest()


@lru_cache
def _keys() -> dict:
    jwt_secret, data_key = os.environ.get("NEUROLENS_JWT_SECRET"), os.environ.get("NEUROLENS_DATA_KEY")
    if jwt_secret and data_key:
        return {"jwt": jwt_secret, "data": _aes_key(data_key)}
    if os.environ.get("NEUROLENS_ENV") == "production":
        raise RuntimeError("NEUROLENS_JWT_SECRET and NEUROLENS_DATA_KEY must be set in production.")
    _DEV_KEYS.parent.mkdir(parents=True, exist_ok=True)
    if not _DEV_KEYS.exists():
        _DEV_KEYS.write_text(json.dumps({"jwt": secrets.token_urlsafe(48),
                                         "data": base64.b64encode(AESGCM.generate_key(256)).decode()}))
    k = json.loads(_DEV_KEYS.read_text())
    return {"jwt": jwt_secret or k["jwt"], "data": _aes_key(data_key or k["data"])}


def encrypt(obj, context: str) -> str:
    """JSON -> AES-256-GCM, bound to `context` (e.g. the session id) so a blob cannot be moved to another record."""
    nonce = secrets.token_bytes(12)
    ct = AESGCM(_keys()["data"]).encrypt(nonce, json.dumps(obj).encode(), context.encode())
    return base64.b64encode(nonce + ct).decode()


def decrypt(blob: str, context: str):
    raw = base64.b64decode(blob)
    return json.loads(AESGCM(_keys()["data"]).decrypt(raw[:12], raw[12:], context.encode()))


def issue_token(session_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": session_id, "iat": now, "exp": now + timedelta(hours=TOKEN_HOURS)},
                      _keys()["jwt"], algorithm="HS256")


def session_from_token(token: str) -> str:
    """Raises jwt.InvalidTokenError when the token is forged, expired or malformed."""
    return jwt.decode(token, _keys()["jwt"], algorithms=["HS256"])["sub"]
