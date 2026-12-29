"""Strict, side-effect-free v1 envelopes for future generation adapter processes.

This module validates protocol data only. It does not launch processes, import
backend code, inspect the host, or authorize execution.
"""
from __future__ import annotations

import math
import re
from typing import Any

PROTOCOL_VERSION = "v1"
_READ_ONLY_OPERATIONS = frozenset({"identity", "diagnostics"})
_BACKEND_ID = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_REQUEST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_ERROR_CODE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_EVENT_TYPES = frozenset({"started", "progress", "completed", "failed"})


class ProtocolError(ValueError):
    """Raised when an adapter process envelope violates the v1 contract."""


def _json_value(value: Any, path: str) -> Any:
    """Validate strict JSON values and return an isolated snapshot."""
    kind = type(value)
    if value is None or kind in (str, bool, int):
        return value
    if kind is float:
        if not math.isfinite(value):
            raise ProtocolError(f"{path} must contain finite JSON numbers")
        return value
    if kind is list:
        return [_json_value(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if kind is dict:
        result = {}
        for key, item in value.items():
            if type(key) is not str:
                raise ProtocolError(f"{path} object keys must be strings")
            result[key] = _json_value(item, f"{path}.{key}")
        return result
    raise ProtocolError(f"{path} contains a value that is not strict JSON")


def _require_object(value: Any, path: str, required: set[str], optional: set[str] | None = None) -> dict[str, Any]:
    if type(value) is not dict:
        raise ProtocolError(f"{path} must be an object")
    optional = optional or set()
    keys = set(value)
    missing = required - keys
    extra = keys - required - optional
    if missing:
        raise ProtocolError(f"{path} is missing required fields: {', '.join(sorted(missing))}")
    if extra:
        raise ProtocolError(f"{path} contains unsupported fields: {', '.join(sorted(extra))}")
    return value


def _identity(backend: Any) -> dict[str, str]:
    if type(backend) is not dict:
        raise ProtocolError("backend must be an object")
    required = {"id", "source_repository", "source_commit"}
    missing = required - set(backend)
    if missing:
        raise ProtocolError(f"backend is missing identity fields: {', '.join(sorted(missing))}")
    if type(backend["id"]) is not str or not _BACKEND_ID.fullmatch(backend["id"]):
        raise ProtocolError("backend.id is invalid")
    if type(backend["source_repository"]) is not str or not _REPOSITORY.fullmatch(backend["source_repository"]):
        raise ProtocolError("backend.source_repository must be owner/name")
    if type(backend["source_commit"]) is not str or not _REVISION.fullmatch(backend["source_commit"]):
        raise ProtocolError("backend.source_commit must be a full lowercase immutable revision")
    return {
        "backend_id": backend["id"],
        "source_repository": backend["source_repository"],
        "source_revision": backend["source_commit"],
    }


def make_request(
    backend: dict[str, Any],
    *,
    request_id: str,
    operation: str,
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a pinned request for the v1 read-only operation allowlist."""
    identity = _identity(backend)
    if type(request_id) is not str or not _REQUEST_ID.fullmatch(request_id):
        raise ProtocolError("request_id is invalid")
    if type(operation) is not str or operation not in _READ_ONLY_OPERATIONS:
        raise ProtocolError("operation is not in the v1 read-only allowlist")
    if parameters is None:
        parameters = {}
    if type(parameters) is not dict:
        raise ProtocolError("parameters must be an object")
    return {
        "protocol_version": PROTOCOL_VERSION,
        "request_id": request_id,
        **identity,
        "operation": operation,
        "parameters": _json_value(parameters, "parameters"),
    }


def validate_response(response: Any, request: dict[str, Any]) -> dict[str, Any]:
    """Validate a response and bind it to the exact request identity."""
    data = _require_object(
        response, "response",
        {
            "protocol_version", "request_id", "backend_id",
            "source_repository", "source_revision", "status", "result", "error",
        },
    )
    if data["protocol_version"] != PROTOCOL_VERSION:
        raise ProtocolError("response protocol_version is unsupported")
    for key in ("request_id", "backend_id", "source_repository", "source_revision"):
        if type(data[key]) is not str or data[key] != request.get(key):
            raise ProtocolError(f"response {key} does not match the request")
    if data["status"] == "ok":
        if data["error"] is not None or type(data["result"]) is not dict:
            raise ProtocolError("successful response requires an object result and null error")
    elif data["status"] == "error":
        if data["result"] is not None:
            raise ProtocolError("error response must not include a result")
        error = _require_object(data["error"], "response.error", {"code", "message"})
        if type(error["code"]) is not str or not _ERROR_CODE.fullmatch(error["code"]):
            raise ProtocolError("response.error.code is invalid")
        if type(error["message"]) is not str or not error["message"].strip():
            raise ProtocolError("response.error.message must be non-empty text")
    else:
        raise ProtocolError("response.status must be 'ok' or 'error'")
    return _json_value(data, "response")


def validate_event(event: Any, request: dict[str, Any]) -> dict[str, Any]:
    """Validate one event, bound to the request and with a positive sequence."""
    data = _require_object(
        event, "event",
        {
            "protocol_version", "request_id", "backend_id",
            "source_repository", "source_revision", "sequence", "event_type", "payload",
        },
    )
    if data["protocol_version"] != PROTOCOL_VERSION:
        raise ProtocolError("event protocol_version is unsupported")
    for key in ("request_id", "backend_id", "source_repository", "source_revision"):
        if type(data[key]) is not str or data[key] != request.get(key):
            raise ProtocolError(f"event {key} does not match the request")
    if type(data["sequence"]) is not int or data["sequence"] < 1:
        raise ProtocolError("event.sequence must be a positive integer")
    if type(data["event_type"]) is not str or data["event_type"] not in _EVENT_TYPES:
        raise ProtocolError("event.event_type is unsupported")
    if type(data["payload"]) is not dict:
        raise ProtocolError("event.payload must be an object")
    return _json_value(data, "event")
