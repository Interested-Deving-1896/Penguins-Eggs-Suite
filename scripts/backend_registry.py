"""Read-only generation backend registry loading and explicit resolution.

This module deliberately does not load, import, or execute backend adapters.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_BACKEND_ID = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_REVISION = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")


class RegistryError(ValueError):
    """Raised when registry data is invalid or a backend cannot be resolved."""


def validate_registry(data: Any) -> dict[str, Any]:
    """Validate registry invariants and return the original mapping."""
    if not isinstance(data, dict):
        raise RegistryError("registry must be a JSON object")
    if data.get("schema_version") != "1.0":
        raise RegistryError("unsupported registry schema_version")
    if data.get("contract_version") != "v1":
        raise RegistryError("unsupported backend contract_version")
    if data.get("selection_policy") != "explicit":
        raise RegistryError("selection_policy must be explicit")
    if data.get("default_backend") is not None:
        raise RegistryError("default_backend must remain unset")
    backends = data.get("backends")
    if not isinstance(backends, list) or not backends:
        raise RegistryError("backends must be a non-empty array")

    if any(not isinstance(backend, dict) for backend in backends):
        raise RegistryError("each backend must be an object")
    ids = [backend.get("id") for backend in backends]
    if any(not isinstance(backend_id, str) or not _BACKEND_ID.fullmatch(backend_id) for backend_id in ids):
        raise RegistryError("backend id is invalid")
    if len(ids) != len(set(ids)):
        raise RegistryError("backend IDs must be unique")

    for backend in backends:
        backend_id = backend["id"]
        if backend.get("generation") != backend_id:
            raise RegistryError(f"backend {backend_id!r} generation must match its id")
        if not isinstance(backend.get("display_name"), str) or not backend["display_name"].strip():
            raise RegistryError(f"backend {backend_id!r} display_name is required")
        if not isinstance(backend.get("source_repository"), str) or not _REPOSITORY.fullmatch(backend["source_repository"]):
            raise RegistryError(f"backend {backend_id!r} source_repository must be owner/name")
        if not isinstance(backend.get("source_ref"), str) or not backend["source_ref"].strip():
            raise RegistryError(f"backend {backend_id!r} source_ref is required")
        if not isinstance(backend.get("source_commit"), str) or not _REVISION.fullmatch(backend["source_commit"]):
            raise RegistryError(f"backend {backend_id!r} source_commit must be a full immutable revision")
        mount = backend.get("mount_path")
        if (not isinstance(mount, str) or not mount or mount.startswith("/")
                or "\\" in mount or ".." in Path(mount).parts):
            raise RegistryError(f"backend {backend_id!r} mount_path is unsafe")
        if backend.get("independent_lifecycle") is not True:
            raise RegistryError(f"backend {backend_id!r} must have an independent lifecycle")

    default = data.get("default_backend")
    if default is not None and default not in ids:
        raise RegistryError("default_backend must reference a registered backend")
    return data


def load_registry(path: str | Path) -> dict[str, Any]:
    """Load and validate a UTF-8 JSON registry without side effects."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RegistryError(f"could not load backend registry: {exc}") from exc
    return validate_registry(data)


def resolve_backend(registry: dict[str, Any], backend_id: str | None) -> dict[str, Any]:
    """Resolve only an explicitly named backend; never choose a default or fallback."""
    validated = validate_registry(registry)
    if not isinstance(backend_id, str) or not backend_id:
        raise RegistryError("backend_id is required; implicit selection is disabled")
    for backend in validated["backends"]:
        if backend["id"] == backend_id:
            return dict(backend)
    raise RegistryError(f"unknown backend_id: {backend_id}")
