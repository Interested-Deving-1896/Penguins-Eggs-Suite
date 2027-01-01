"""Canonical signing payload construction for artifact manifests.

This module prepares deterministic bytes for an external signature system. It
does not perform cryptographic verification, choose trust roots, or authorize
artifacts.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from backend_artifact_manifest import validate_manifest


def canonical_manifest_signing_payload(manifest: Any) -> bytes:
    """Return canonical UTF-8 JSON bytes with only signature.value omitted.

    Signer, algorithm, and trust-root reference remain covered by the payload,
    preventing those metadata fields from being changed independently.
    """
    validate_manifest(manifest)
    payload = dict(manifest)
    signature = dict(manifest["signature"])
    signature.pop("value")
    payload["signature"] = signature
    try:
        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("manifest cannot be represented as canonical JSON") from exc
    return encoded.encode("utf-8")


def canonical_manifest_signing_digest(manifest: Any) -> str:
    """Return SHA-256 of the canonical signing payload (not a signature)."""
    return hashlib.sha256(canonical_manifest_signing_payload(manifest)).hexdigest()
