"""Offline structural validation for backend artifact-closure manifests.

This validates shape and internal references only. It does not verify signatures,
artifact bytes, provenance, trust roots, or runtime isolation.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import PurePosixPath
from typing import Any

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$")
_ARTIFACT_TYPES = {"executable", "interpreter", "loader", "library", "plugin", "helper", "data", "config"}
_MAX_MANIFEST_BYTES = 16 * 1024 * 1024
_MAX_ARTIFACTS = 10_000
_MAX_DEPENDENCY_EDGES = 100_000


class ManifestError(ValueError):
    """Raised when an artifact manifest is structurally invalid."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ManifestError(message)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ManifestError(f"non-standard JSON constant is forbidden: {value}")


def _exact_keys(value: dict[str, Any], allowed: set[str], field: str) -> None:
    unexpected = set(value) - allowed
    _require(not unexpected, f"{field} contains unsupported fields: {', '.join(sorted(unexpected))}")


def _nonempty_string(value: Any, field: str) -> None:
    _require(type(value) is str and bool(value.strip()), f"{field} must be a non-empty string")


def _json_schema_integer(value: Any) -> bool:
    # JSON Schema integer includes mathematically integral JSON numbers such as 1.0.
    return type(value) is int or (
        type(value) is float and math.isfinite(value) and value.is_integer()
    )


def _sha(value: Any, field: str) -> None:
    _require(type(value) is str and _SHA256.fullmatch(value) is not None,
             f"{field} must be a lowercase SHA-256 digest")


def _canonical_guest_path(value: Any, field: str) -> None:
    _require(type(value) is str and value.startswith("/") and not value.startswith("//"),
             f"{field} must be a single-rooted absolute guest path")
    _require("\\" not in value and "*" not in value and "?" not in value,
             f"{field} must not contain wildcards or backslashes")
    path = PurePosixPath(value)
    _require(str(path) == value and ".." not in path.parts,
             f"{field} must be normalized and must not traverse parent directories")
    _require(value != "/", f"{field} must identify a file, not the filesystem root")


def validate_manifest(data: Any) -> dict[str, Any]:
    """Validate manifest structure and dependency graph; return the input mapping."""
    _require(type(data) is dict, "manifest must be a JSON object")
    _exact_keys(data, {"schema_version", "manifest_id", "backend", "target", "operations",
                       "artifacts", "dependency_edges", "provenance", "signature"}, "manifest")
    _require(data.get("schema_version") == "1.0", "unsupported schema_version")
    _nonempty_string(data.get("manifest_id"), "manifest_id")

    backend = data.get("backend")
    _require(type(backend) is dict, "backend must be an object")
    _exact_keys(backend, {"id", "source_repository", "source_commit"}, "backend")
    _nonempty_string(backend.get("id"), "backend.id")
    _nonempty_string(backend.get("source_repository"), "backend.source_repository")
    _require(type(backend.get("source_commit")) is str and
             _COMMIT.fullmatch(backend["source_commit"]) is not None,
             "backend.source_commit must be a full immutable commit")

    target = data.get("target")
    _require(type(target) is dict, "target must be an object")
    _exact_keys(target, {"os", "architecture", "abi", "runtime_image_sha256"}, "target")
    for field in ("os", "architecture", "abi"):
        _nonempty_string(target.get(field), f"target.{field}")
    _sha(target.get("runtime_image_sha256"), "target.runtime_image_sha256")

    operations = data.get("operations")
    _require(type(operations) is list and bool(operations), "operations must be a non-empty array")
    _require(all(type(item) is str and item in {"identity", "diagnostics"} for item in operations),
             "operations may contain only identity and diagnostics")
    _require(len(operations) == len(set(operations)), "operations must be unique")

    artifacts = data.get("artifacts")
    _require(type(artifacts) is list and bool(artifacts), "artifacts must be a non-empty array")
    _require(len(artifacts) <= _MAX_ARTIFACTS, f"artifacts exceeds limit of {_MAX_ARTIFACTS}")
    by_id: dict[str, dict[str, Any]] = {}
    paths: set[str] = set()
    for index, artifact in enumerate(artifacts):
        prefix = f"artifacts[{index}]"
        _require(type(artifact) is dict, f"{prefix} must be an object")
        _exact_keys(artifact, {"id", "path", "type", "mode", "owner", "size", "sha256"}, prefix)
        artifact_id = artifact.get("id")
        _require(type(artifact_id) is str and _ID.fullmatch(artifact_id) is not None,
                 f"{prefix}.id is invalid")
        _require(artifact_id not in by_id, "artifact IDs must be unique")
        _canonical_guest_path(artifact.get("path"), f"{prefix}.path")
        _require(artifact["path"] not in paths, "artifact paths must be unique")
        paths.add(artifact["path"])
        artifact_type = artifact.get("type")
        _require(type(artifact_type) is str and artifact_type in _ARTIFACT_TYPES,
                 f"{prefix}.type is unsupported")
        _require(_json_schema_integer(artifact.get("mode")) and 0 <= artifact["mode"] <= 0o7777,
                 f"{prefix}.mode must be an integer permission mode")
        _nonempty_string(artifact.get("owner"), f"{prefix}.owner")
        _require(_json_schema_integer(artifact.get("size")) and artifact["size"] >= 0,
                 f"{prefix}.size must be a non-negative integer")
        _sha(artifact.get("sha256"), f"{prefix}.sha256")
        by_id[artifact_id] = artifact

    edges = data.get("dependency_edges")
    _require(type(edges) is list, "dependency_edges must be an array")
    _require(len(edges) <= _MAX_DEPENDENCY_EDGES,
             f"dependency_edges exceeds limit of {_MAX_DEPENDENCY_EDGES}")
    adjacency: dict[str, list[str]] = {artifact_id: [] for artifact_id in by_id}
    indegree: dict[str, int] = {artifact_id: 0 for artifact_id in by_id}
    seen_edges: set[tuple[str, str]] = set()
    for index, edge in enumerate(edges):
        _require(type(edge) is dict, f"dependency_edges[{index}] must be an object")
        _exact_keys(edge, {"from", "to"}, f"dependency_edges[{index}]")
        parent, dependency = edge.get("from"), edge.get("to")
        _require(type(parent) is str and type(dependency) is str,
                 f"dependency_edges[{index}] endpoints must be strings")
        _require(parent in by_id and dependency in by_id,
                 f"dependency_edges[{index}] references an unknown artifact")
        _require(parent != dependency, "self-dependencies are forbidden")
        pair = (parent, dependency)
        _require(pair not in seen_edges, "dependency edges must be unique")
        seen_edges.add(pair)
        adjacency[parent].append(dependency)
        indegree[dependency] += 1

    # Kahn's algorithm avoids recursion-depth failures on long, valid chains.
    ready = [artifact_id for artifact_id, degree in indegree.items() if degree == 0]
    visited_count = 0
    while ready:
        node = ready.pop()
        visited_count += 1
        for child in adjacency[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    _require(visited_count == len(by_id), "dependency graph must be acyclic")

    provenance = data.get("provenance")
    _require(type(provenance) is dict, "provenance must be an object")
    _exact_keys(provenance, {"build_recipe_sha256", "toolchain", "evidence_reference"}, "provenance")
    _sha(provenance.get("build_recipe_sha256"), "provenance.build_recipe_sha256")
    _nonempty_string(provenance.get("toolchain"), "provenance.toolchain")
    _nonempty_string(provenance.get("evidence_reference"), "provenance.evidence_reference")

    signature = data.get("signature")
    _require(type(signature) is dict, "signature must be an object")
    _exact_keys(signature, {"signer", "algorithm", "value", "trust_root_reference"}, "signature")
    for field in ("signer", "algorithm", "value", "trust_root_reference"):
        _nonempty_string(signature.get(field), f"signature.{field}")
    return data


def load_manifest(path: str) -> dict[str, Any]:
    """Load bounded strict UTF-8 JSON and validate its structure without side effects."""
    try:
        with open(path, "rb") as stream:
            raw = stream.read(_MAX_MANIFEST_BYTES + 1)
        _require(len(raw) <= _MAX_MANIFEST_BYTES,
                 f"manifest exceeds {_MAX_MANIFEST_BYTES} byte limit")
        text = raw.decode("utf-8", errors="strict")
        data = json.loads(text, object_pairs_hook=_unique_object,
                          parse_constant=_reject_constant)
    except ManifestError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ManifestError("manifest could not be read as bounded strict UTF-8 JSON") from exc
    return validate_manifest(data)
