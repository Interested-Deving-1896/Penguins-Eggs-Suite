"""Read-only, evidence-gated backend capability catalogue.

This module validates declarations only. It never imports or executes a backend.
An empty or unverified inventory means unknown, not unsupported.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from backend_registry import RegistryError

_CAPABILITY_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,95}$")
_REVISION = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
_STATUSES = {"supported", "partial", "unsupported", "unverified"}


class CapabilityError(ValueError):
    """Raised when capability catalogue data is invalid."""


def validate_capability_catalog(catalog: Any, registry: dict[str, Any]) -> dict[str, Any]:
    """Validate backend pins and evidence without inferring capability support."""
    if not isinstance(catalog, dict):
        raise CapabilityError("capability catalogue must be a JSON object")
    if catalog.get("schema_version") != "1.0":
        raise CapabilityError("unsupported capability catalogue schema_version")
    if catalog.get("contract_version") != registry.get("contract_version"):
        raise CapabilityError("capability catalogue contract_version does not match registry")
    if catalog.get("discovery_policy") != "evidence-required":
        raise CapabilityError("discovery_policy must be evidence-required")

    entries = catalog.get("backends")
    if not isinstance(entries, list):
        raise CapabilityError("backends must be an array")
    registered = {item["id"]: item for item in registry["backends"]}
    entry_ids = [item.get("id") for item in entries if isinstance(item, dict)]
    if len(entry_ids) != len(entries) or len(entry_ids) != len(set(entry_ids)):
        raise CapabilityError("backend entries must be objects with unique IDs")
    if set(entry_ids) != set(registered):
        raise CapabilityError("capability catalogue must cover exactly the registered backends")

    for entry in entries:
        backend_id = entry["id"]
        backend = registered.get(backend_id)
        if backend is None:
            raise CapabilityError(f"unknown backend_id: {backend_id}")
        if entry.get("source_repository") != backend["source_repository"]:
            raise CapabilityError(f"backend {backend_id!r} source_repository does not match registry")
        if entry.get("source_revision") != backend["source_commit"]:
            raise CapabilityError(f"backend {backend_id!r} source_revision does not match registry")
        if not _REVISION.fullmatch(entry["source_revision"]):
            raise CapabilityError(f"backend {backend_id!r} source_revision must be immutable")
        capabilities = entry.get("capabilities")
        if not isinstance(capabilities, list):
            raise CapabilityError(f"backend {backend_id!r} capabilities must be an array")
        if entry.get("inventory_status") not in {"unverified", "reviewed"}:
            raise CapabilityError(f"backend {backend_id!r} inventory_status is invalid")

        capability_ids: set[str] = set()
        for capability in capabilities:
            if not isinstance(capability, dict):
                raise CapabilityError(f"backend {backend_id!r} capability must be an object")
            capability_id = capability.get("id")
            if not isinstance(capability_id, str) or not _CAPABILITY_ID.fullmatch(capability_id):
                raise CapabilityError(f"backend {backend_id!r} capability id is invalid")
            if capability_id in capability_ids:
                raise CapabilityError(f"backend {backend_id!r} has duplicate capability IDs")
            capability_ids.add(capability_id)
            status = capability.get("status")
            if status not in _STATUSES:
                raise CapabilityError(f"capability {capability_id!r} has an invalid status")
            evidence = capability.get("evidence", [])
            if not isinstance(evidence, list):
                raise CapabilityError(f"capability {capability_id!r} evidence must be an array")
            if status != "unverified" and not evidence:
                raise CapabilityError(f"capability {capability_id!r} requires evidence for status {status!r}")
            for item in evidence:
                if not isinstance(item, dict):
                    raise CapabilityError(f"capability {capability_id!r} evidence item must be an object")
                if item.get("source_revision") != backend["source_commit"]:
                    raise CapabilityError(f"capability {capability_id!r} evidence uses a stale or mismatched source revision")
                if not isinstance(item.get("evidence_ref"), str) or not item["evidence_ref"].strip():
                    raise CapabilityError(f"capability {capability_id!r} evidence_ref is required")
                if not isinstance(item.get("kind"), str) or not item["kind"].strip():
                    raise CapabilityError(f"capability {capability_id!r} evidence kind is required")
            if status == "unverified" and evidence:
                raise CapabilityError(f"capability {capability_id!r} cannot carry reviewed evidence while marked unverified")
    return catalog


def load_capability_catalog(path: str | Path, registry: dict[str, Any]) -> dict[str, Any]:
    """Load a UTF-8 JSON capability catalogue and validate its source pins."""
    try:
        catalog = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CapabilityError(f"could not load capability catalogue: {exc}") from exc
    return validate_capability_catalog(catalog, registry)


def get_backend_capabilities(catalog: dict[str, Any], backend_id: str) -> dict[str, Any]:
    """Return declared capabilities for one explicit backend; never infer or fallback."""
    if not isinstance(backend_id, str) or not backend_id:
        raise CapabilityError("backend_id is required; implicit selection is disabled")
    for backend in catalog["backends"]:
        if backend["id"] == backend_id:
            return {
                "backend_id": backend_id,
                "source_repository": backend["source_repository"],
                "source_revision": backend["source_revision"],
                "inventory_status": backend["inventory_status"],
                "capabilities": [dict(item) for item in backend["capabilities"]],
            }
    raise CapabilityError(f"unknown backend_id: {backend_id}")
