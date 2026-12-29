"""Stateful validation for ordered v1 adapter lifecycle event streams.

This module validates already-received protocol objects only. It does not read
pipes, launch processes, schedule work, or authorize backend execution.
"""
from __future__ import annotations

from typing import Any

from backend_process_protocol import ProtocolError, validate_event

_REQUEST_IDENTITY_FIELDS = (
    "protocol_version",
    "request_id",
    "backend_id",
    "source_repository",
    "source_revision",
)


class EventStreamValidator:
    """Require a single ordered lifecycle: started, progress*, terminal."""

    def __init__(self, request: dict[str, Any]) -> None:
        # Capture only the immutable identity fields used to bind events.
        # A caller mutating its request dictionary after construction must not
        # be able to retarget an already-created stream validator.
        if type(request) is not dict:
            raise ProtocolError("request must be an object")
        if request.get("protocol_version") != "v1":
            raise ProtocolError("request protocol_version is unsupported")
        identity: dict[str, str] = {}
        for key in _REQUEST_IDENTITY_FIELDS[1:]:
            value = request.get(key)
            if type(value) is not str or not value:
                raise ProtocolError(f"request {key} must be non-empty text")
            identity[key] = value
        identity["protocol_version"] = "v1"
        self._request = identity
        self._last_sequence = 0
        self._started = False
        self._terminal = False

    @property
    def terminal(self) -> bool:
        return self._terminal

    @property
    def last_sequence(self) -> int:
        return self._last_sequence

    def accept(self, event: Any) -> dict[str, Any]:
        """Validate and accept the next event, rejecting gaps and replays."""
        data = validate_event(event, self._request)
        sequence = data["sequence"]
        if self._terminal:
            raise ProtocolError("event stream is already terminal")
        if sequence != self._last_sequence + 1:
            raise ProtocolError("event.sequence must be contiguous and strictly increasing")
        kind = data["event_type"]
        if not self._started:
            if kind != "started":
                raise ProtocolError("the first event must be 'started'")
            self._started = True
        elif kind == "started":
            raise ProtocolError("'started' may occur only once")
        if kind in {"completed", "failed"}:
            self._terminal = True
        self._last_sequence = sequence
        return data
