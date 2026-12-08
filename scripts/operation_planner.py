"""Deterministic, read-only Suite operation planning.

Plans are proposals only. This module never imports adapters, executes commands,
writes target data, or authorizes an operation.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from backend_registry import RegistryError, resolve_backend

_OPERATION = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
_OPERATION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class PlanningError(ValueError):
    """Raised when an operation request cannot be safely planned."""


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def create_operation_plan(
    registry: dict[str, Any],
    *,
    backend_id: str,
    operation_id: str,
    operation: str,
    parameters: dict[str, Any] | None = None,
    environment_profile: str | None = None,
) -> dict[str, Any]:
    """Create a stable plan envelope for an explicitly selected backend.

    Capability support is deliberately marked unverified until a reviewed adapter
    supplies evidence. Plans are always dry-run and never executable by this module.
    """
    backend = resolve_backend(registry, backend_id)
    if not isinstance(operation_id, str) or not _OPERATION_ID.fullmatch(operation_id):
        raise PlanningError("operation_id must be an explicit non-empty identifier")
    if not isinstance(operation, str) or not _OPERATION.fullmatch(operation):
        raise PlanningError("operation must be a normalized operation identifier")
    if parameters is None:
        parameters = {}
    if not isinstance(parameters, dict):
        raise PlanningError("parameters must be a JSON object")
    if environment_profile is not None and (
        not isinstance(environment_profile, str) or not environment_profile.strip()
    ):
        raise PlanningError("environment_profile must be a non-empty string when supplied")

    identity = {
        "contract_version": registry["contract_version"],
        "backend_id": backend_id,
        "source_repository": backend["source_repository"],
        "source_revision": backend["source_commit"],
        "operation_id": operation_id,
        "operation": operation,
        "parameters": parameters,
        "environment_profile": environment_profile,
    }
    try:
        digest = hashlib.sha256(_canonical_json(identity)).hexdigest()
    except (TypeError, ValueError) as exc:
        raise PlanningError(f"plan inputs must be finite JSON values: {exc}") from exc

    return {
        **identity,
        "plan_id": f"sha256:{digest}",
        "status": "planned",
        "capability_status": "unverified",
        "review_required": True,
        "dry_run": True,
        "execution_allowed": False,
        "side_effects": "not-assessed",
        "warnings": [
            "No adapter capability evidence has been evaluated.",
            "This plan is a proposal only; execution and authorization are not implemented.",
        ],
    }
