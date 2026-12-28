"""Validate BDFS artifact-record metadata against Suite backend pins.

This module is a metadata-only handoff gate. It does not open artifact paths,
recompute hashes, authenticate provenance, or execute an imaging backend.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any

from backend_registry import RegistryError, resolve_backend

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REVISION = re.compile(r"^(unknown|[0-9a-f]{40}|[0-9a-f]{64})$")
_IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{2,95}$")
_ALLOWED_RECORD = {
    "schema_version", "artifact_id", "kind", "path", "size_bytes", "sha256",
    "read_only", "source", "created_at", "validation", "notes",
}
_ALLOWED_SOURCE = {
    "project", "generation", "revision", "backend_id", "backend_revision",
}
_ALLOWED_VALIDATION = {"state", "evidence"}
_ALLOWED_EVIDENCE = {"check", "result", "details", "evidence_revision"}
_KINDS = {"iso", "disk-image", "rootfs-directory", "rootfs-tar", "oci-layout", "dwarfs", "unknown"}
_PROJECTS = {"penguins-eggs-suite", "penguins-eggs-integrations", "oa-tools", "penguins-eggs", "unknown"}
_GENERATIONS = {"next", "legacy", "unknown"}
_STATES = {"not-run", "pass", "fail", "blocked", "unknown"}
_EVIDENCE_RESULTS = {"pass", "fail", "not-run", "blocked"}


class ArtifactRecordError(ValueError):
    """Raised when a BDFS artifact record is malformed or pin-mismatched."""


def _string(value: Any, field: str, *, maximum: int = 4096) -> str:
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise ArtifactRecordError(f"{field} must be a non-empty string of at most {maximum} characters")
    return value


def _revision(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _REVISION.fullmatch(value):
        raise ArtifactRecordError(f"{field} must be unknown or a full immutable revision")
    return value


def _timestamp(value: Any) -> None:
    raw = _string(value, "created_at", maximum=64)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ArtifactRecordError("created_at must be an RFC3339 date-time") from exc
    if parsed.tzinfo is None:
        raise ArtifactRecordError("created_at must include a timezone")


def validate_bdfs_artifact_record(
    record: Any, registry: dict[str, Any]
) -> dict[str, Any]:
    """Validate the BDFS v1.0.0 record shape and immutable Suite identity.

    Success means metadata is internally consistent only. The result deliberately
    remains unverified until BDFS independently verifies bytes and provenance.
    """
    if not isinstance(record, dict):
        raise ArtifactRecordError("artifact record must be an object")
    unknown = set(record) - _ALLOWED_RECORD
    required = _ALLOWED_RECORD - {"created_at", "notes"}
    missing = required - set(record)
    if unknown:
        raise ArtifactRecordError(f"unknown artifact record fields: {', '.join(sorted(unknown))}")
    if missing:
        raise ArtifactRecordError(f"missing artifact record fields: {', '.join(sorted(missing))}")
    if record["schema_version"] != "1.0.0":
        raise ArtifactRecordError("unsupported BDFS artifact schema_version")
    artifact_id = _string(record["artifact_id"], "artifact_id", maximum=96)
    if not _IDENTIFIER.fullmatch(artifact_id):
        raise ArtifactRecordError("artifact_id has an invalid format")
    if not isinstance(record["kind"], str) or record["kind"] not in _KINDS:
        raise ArtifactRecordError("kind is not a supported BDFS artifact kind")
    path = _string(record["path"], "path", maximum=4096)
    pure_path = PurePosixPath(path)
    if (len(path) < 2 or not path.startswith("/") or str(pure_path) != path
            or any(part in {".", ".."} for part in pure_path.parts)
            or any(ord(char) < 32 for char in path)):
        raise ArtifactRecordError("path must be an absolute normalized path")
    size = record["size_bytes"]
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ArtifactRecordError("size_bytes must be a non-negative integer")
    digest = record["sha256"]
    if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
        raise ArtifactRecordError("sha256 must be a lowercase 64-character digest")
    if record["read_only"] is not True:
        raise ArtifactRecordError("BDFS artifact records must declare read_only=true")

    source = record["source"]
    if not isinstance(source, dict):
        raise ArtifactRecordError("source must be an object")
    source_unknown = set(source) - _ALLOWED_SOURCE
    source_missing = {"project", "generation", "revision"} - set(source)
    if source_unknown or source_missing:
        raise ArtifactRecordError("source fields do not match the strict BDFS contract")
    project = source["project"]
    generation = source["generation"]
    if (not isinstance(project, str) or project not in _PROJECTS
            or not isinstance(generation, str) or generation not in _GENERATIONS):
        raise ArtifactRecordError("source project or generation is not recognized")
    source_revision = _revision(source["revision"], "source.revision")
    has_backend_id = "backend_id" in source
    has_backend_revision = "backend_revision" in source
    if has_backend_id != has_backend_revision:
        raise ArtifactRecordError("backend_id and backend_revision must be supplied together")
    backend_id = source.get("backend_id")
    backend_revision = source.get("backend_revision")
    if has_backend_id:
        _string(backend_id, "source.backend_id", maximum=96)
        try:
            backend = resolve_backend(registry, backend_id)
        except RegistryError as exc:
            raise ArtifactRecordError("source backend_id is not registered") from exc
        pinned_revision = backend["source_commit"]
        if _revision(backend_revision, "source.backend_revision") != pinned_revision:
            raise ArtifactRecordError("backend_revision does not match the Suite immutable pin")
        if generation != backend["generation"]:
            raise ArtifactRecordError("source generation does not match the selected backend")
        expected_project = "oa-tools" if backend_id == "next" else "penguins-eggs"
        if project in {"oa-tools", "penguins-eggs"} and project != expected_project:
            raise ArtifactRecordError("source project does not match the selected backend")
        if project == expected_project and source_revision != pinned_revision:
            raise ArtifactRecordError("source revision does not match the pinned backend revision")
    elif project in {"oa-tools", "penguins-eggs"}:
        raise ArtifactRecordError("backend source records require explicit backend identity and revision")

    validation = record["validation"]
    if not isinstance(validation, dict) or set(validation) != _ALLOWED_VALIDATION:
        raise ArtifactRecordError("validation must contain exactly state and evidence")
    if not isinstance(validation["state"], str) or validation["state"] not in _STATES:
        raise ArtifactRecordError("validation.state is not recognized")
    evidence = validation["evidence"]
    if not isinstance(evidence, list):
        raise ArtifactRecordError("validation.evidence must be an array")
    for index, item in enumerate(evidence):
        if not isinstance(item, dict) or set(item) - _ALLOWED_EVIDENCE or not {"check", "result"} <= set(item):
            raise ArtifactRecordError(f"validation.evidence[{index}] has invalid fields")
        _string(item["check"], f"validation.evidence[{index}].check", maximum=256)
        if not isinstance(item["result"], str) or item["result"] not in _EVIDENCE_RESULTS:
            raise ArtifactRecordError(f"validation.evidence[{index}].result is invalid")
        if "details" in item:
            if not isinstance(item["details"], str) or len(item["details"]) > 2048:
                raise ArtifactRecordError(f"validation.evidence[{index}].details is invalid")
        if "evidence_revision" in item:
            _revision(item["evidence_revision"], f"validation.evidence[{index}].evidence_revision")

    if "created_at" in record:
        _timestamp(record["created_at"])
    if "notes" in record and (not isinstance(record["notes"], str) or len(record["notes"]) > 4096):
        raise ArtifactRecordError("notes must be text of at most 4096 characters")

    return {
        "result": "metadata-valid",
        "assessment": "unverified",
        "artifact_id": artifact_id,
        "kind": record["kind"],
        "size_bytes": size,
        "sha256_declared": digest,
        "read_only_declared": True,
        "backend_id": backend_id,
        "backend_revision": backend_revision,
        "byte_integrity_verified": False,
        "provenance_authenticated": False,
        "execution_allowed": False,
        "writes_performed": False,
        "limitations": [
            "Artifact path was not opened or inspected.",
            "Declared SHA-256 was not recomputed against artifact bytes.",
            "Provenance and validation evidence were not authenticated.",
            "Metadata validity does not establish bootability or backend qualification.",
        ],
    }


_VERIFIER_RESULT_FIELDS = {
    "result", "artifact_id", "path", "size_bytes", "sha256",
    "read_only", "writes_performed",
}


def validate_bdfs_verifier_result(
    record: Any, verifier_result: Any, registry: dict[str, Any]
) -> dict[str, Any]:
    """Check a caller-supplied BDFS verifier result against its artifact record.

    This is a consistency check only. Suite does not execute BDFS, authenticate
    the result's origin, or independently recompute the artifact digest.
    """
    validate_bdfs_artifact_record(record, registry)
    if not isinstance(verifier_result, dict):
        raise ArtifactRecordError("BDFS verifier result must be an object")
    if set(verifier_result) != _VERIFIER_RESULT_FIELDS:
        raise ArtifactRecordError("BDFS verifier result fields do not match the strict result contract")
    if verifier_result["result"] != "verified":
        raise ArtifactRecordError("BDFS verifier result must declare result=verified")
    if verifier_result["artifact_id"] != record["artifact_id"]:
        raise ArtifactRecordError("BDFS verifier result artifact_id does not match the artifact record")
    if verifier_result["path"] != record["path"]:
        raise ArtifactRecordError("BDFS verifier result path does not match the artifact record")
    result_size = verifier_result["size_bytes"]
    if (isinstance(result_size, bool) or not isinstance(result_size, int)
            or result_size != record["size_bytes"]):
        raise ArtifactRecordError("BDFS verifier result size_bytes does not match the artifact record")
    if verifier_result["sha256"] != record["sha256"]:
        raise ArtifactRecordError("BDFS verifier result sha256 does not match the artifact record")
    if verifier_result["read_only"] is not True:
        raise ArtifactRecordError("BDFS verifier result must declare read_only=true")
    if verifier_result["writes_performed"] is not False:
        raise ArtifactRecordError("BDFS verifier result must declare writes_performed=false")

    return {
        "result": "claim-consistent",
        "assessment": "unverified",
        "artifact_id": record["artifact_id"],
        "verifier_claim": "verified",
        "verifier_claim_authenticated": False,
        "byte_integrity_verified": False,
        "provenance_authenticated": False,
        "execution_allowed": False,
        "writes_performed": False,
        "limitations": [
            "The verifier result was caller-supplied and its origin was not authenticated.",
            "The Suite did not execute the BDFS verifier or independently read artifact bytes.",
            "A consistent verifier claim does not establish provenance, bootability, or release readiness.",
        ],
    }
