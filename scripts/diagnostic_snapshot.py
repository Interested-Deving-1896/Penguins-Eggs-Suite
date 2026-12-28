"""Pure, fixture-driven parser for a secret-free Linux diagnostic DTO.

This module never reads the host. Callers must provide os-release text obtained
through a separately authorized boundary; ordinary CI uses fixtures only.
Unknown keys are discarded and secret-bearing fields are never returned.
"""
from __future__ import annotations

import re
import shlex
from typing import Any

_MAX_INPUT_BYTES = 64 * 1024
_MAX_LINE_LENGTH = 4096
_KEY = re.compile(r"^[A-Z][A-Z0-9_]*$")
_ARCH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$")
_ALLOWED_FIELDS = {
    "ID", "ID_LIKE", "NAME", "VERSION_ID", "VERSION_CODENAME", "PRETTY_NAME",
}


class DiagnosticInputError(ValueError):
    """Raised when supplied os-release data is malformed or exceeds limits."""


def _parse_value(raw: str, line_number: int) -> str:
    # shlex parses quoting as data only; no shell is invoked and substitutions
    # remain literal text. Require exactly one token to reject shell-like syntax.
    if raw == "":
        return ""
    try:
        tokens = shlex.split(raw, comments=False, posix=True)
    except ValueError as exc:
        raise DiagnosticInputError(f"malformed value on line {line_number}") from exc
    if len(tokens) != 1:
        raise DiagnosticInputError(f"expected one value on line {line_number}")
    value = tokens[0]
    if any(ord(char) < 32 and char != "\t" for char in value):
        raise DiagnosticInputError(f"control character in value on line {line_number}")
    return value


def parse_os_release_snapshot(
    content: str, *, architecture: str | None = None
) -> dict[str, Any]:
    """Normalize caller-supplied os-release text into a strict safe DTO.

    This is a parser, not host detection: it does not open /etc/os-release,
    inspect uname, execute commands, or infer a distribution family.
    """
    if not isinstance(content, str):
        raise DiagnosticInputError("os-release content must be text")
    if "\x00" in content:
        raise DiagnosticInputError("NUL byte is not permitted")
    if len(content.encode("utf-8")) > _MAX_INPUT_BYTES:
        raise DiagnosticInputError("os-release content exceeds the 64 KiB limit")

    parsed: dict[str, str] = {}
    for number, raw_line in enumerate(content.splitlines(), start=1):
        if len(raw_line) > _MAX_LINE_LENGTH:
            raise DiagnosticInputError(f"line {number} exceeds the length limit")
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise DiagnosticInputError(f"expected KEY=VALUE on line {number}")
        key, raw_value = line.split("=", 1)
        if not _KEY.fullmatch(key):
            raise DiagnosticInputError(f"invalid key on line {number}")
        if key in parsed:
            raise DiagnosticInputError(f"duplicate key {key}")
        value = _parse_value(raw_value, number)
        # Allowlist only. In particular, HOME_URL, support URLs, credentials,
        # arbitrary environment data and future unknown fields are discarded.
        if key in _ALLOWED_FIELDS:
            parsed[key] = value

    normalized_arch = None
    if architecture is not None:
        if not isinstance(architecture, str) or not _ARCH.fullmatch(architecture):
            raise DiagnosticInputError("architecture must be a bounded identifier")
        normalized_arch = architecture

    id_like = parsed.get("ID_LIKE", "").split()
    if any(not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", item) for item in id_like):
        raise DiagnosticInputError("ID_LIKE contains an invalid identifier")

    return {
        "schema_version": "1.0",
        "status": "fixture_or_caller_supplied",
        "source": "os-release",
        "distribution": {
            "id": parsed.get("ID", "").lower() or None,
            "id_like": id_like,
            "name": parsed.get("NAME") or None,
            "version_id": parsed.get("VERSION_ID") or None,
            "version_codename": parsed.get("VERSION_CODENAME") or None,
            "pretty_name": parsed.get("PRETTY_NAME") or None,
        },
        "architecture": normalized_arch,
        "secrets_included": False,
        "host_inspected": False,
        "limitations": [
            "Input was supplied by the caller; this parser did not inspect the host.",
            "Distribution family and runtime compatibility are not inferred.",
            "Unknown os-release keys are discarded.",
            "This DTO is diagnostic metadata, not capability or bootability evidence.",
        ],
    }
