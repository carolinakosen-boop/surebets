#!/usr/bin/env python3
"""Password-based encryption compatible with the browser Web Crypto API.

The surebets payload is encrypted at build time with the dashboard password so
that the file published to GitHub Pages is useless without the password. The
browser derives the same key (PBKDF2-HMAC-SHA256 + AES-GCM) to decrypt it.
"""

import base64
import json
import os
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITERATIONS = 200_000
KEY_LEN = 32  # AES-256
SALT_LEN = 16
IV_LEN = 12


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_LEN,
        salt=salt,
        iterations=ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_payload(data: Any, password: str) -> dict[str, Any]:
    """Encrypt a JSON-serialisable payload. Returns a JSON-ready envelope."""
    plaintext = json.dumps(data, ensure_ascii=False).encode("utf-8")
    salt = os.urandom(SALT_LEN)
    iv = os.urandom(IV_LEN)
    key = _derive_key(password, salt)
    ciphertext = AESGCM(key).encrypt(iv, plaintext, None)
    return {
        "v": 1,
        "kdf": "PBKDF2-SHA256",
        "iterations": ITERATIONS,
        "salt": _b64(salt),
        "iv": _b64(iv),
        "ct": _b64(ciphertext),
    }


def decrypt_payload(envelope: dict[str, Any], password: str) -> Any:
    """Inverse of encrypt_payload (used in tests)."""
    salt = base64.b64decode(envelope["salt"])
    iv = base64.b64decode(envelope["iv"])
    ciphertext = base64.b64decode(envelope["ct"])
    key = _derive_key(password, salt)
    plaintext = AESGCM(key).decrypt(iv, ciphertext, None)
    return json.loads(plaintext.decode("utf-8"))
