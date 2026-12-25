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


def _json_snapshot(value: Any, *, path: str = "parameters") -> Any:
    """Return an isolated copy containing only strict JSON data types.

    Python's JSON encoder accepts a few values that are not JSON values (for
    example tuples and integer dictionary keys). Reject those rather than
    silently coercing them, and never retain caller-owned mutable containers.
    """
    value_type = type(value)
    if value is None or value_type in (str, bool, int):
        return value
    if value_type is float:
        if value != value or value in (float("inf"), float("-inf")):
            raise PlanningError(f"{path} must contain only finite JSON numbers")
        return value
    if value_type is list:
        return [
            _json_snapshot(item, path=f"{path}[{index}]")
            for index, item in enumerate(value)
        ]
    if value_type is dict:
        snapshot = {}
        for key, item in value.items():
            if type(key) is not str:
                raise PlanningError(f"{path} object keys must be strings")
            snapshot[key] = _json_snapshot(item, path=f"{path}.{key}")
        return snapshot
    raise PlanningError(f"{path} contains a value that is not a JSON type")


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

    # Snapshot before hashing so the returned plan cannot be changed by later
    # caller mutation, and the digest always describes the exact returned input.
    parameters_snapshot = _json_snapshot(parameters)
    identity = {
        "contract_version": registry["contract_version"],
        "backend_id": backend_id,
        "source_repository": backend["source_repository"],
        "source_revision": backend["source_commit"],
        "operation_id": operation_id,
        "operation": operation,
        "parameters": parameters_snapshot,
        "environment_profile": environment_profile,
    }
    try:
        digest = hashlib.sha256(_canonical_json(identity)).hexdigest()
    except (TypeError, ValueError) as exc:
        raise PlanningError("plan inputs must be finite JSON values") from exc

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
