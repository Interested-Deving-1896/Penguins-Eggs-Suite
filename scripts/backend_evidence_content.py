"""Verify evidence bytes against a pinned generation-backend registry.

References are restricted to regular files beneath an explicitly supplied evidence
root. This tool never fetches remote URLs, executes backends, authenticates workflow
provenance, or promotes capabilities.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath
from typing import Any

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_EVIDENCE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,95}$")
_MAX_EVIDENCE_BYTES = 64 * 1024 * 1024


class EvidenceContentError(ValueError):
    """Raised when evidence metadata or referenced bytes fail verification."""


def _read_evidence_file(root_fd: int, reference: str) -> tuple[str, int]:
    if not isinstance(reference, str) or not reference or "\\" in reference or "\x00" in reference:
        raise EvidenceContentError("evidence reference must be a non-empty POSIX relative path")
    path = PurePosixPath(reference)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise EvidenceContentError("evidence reference must not traverse outside the evidence root")
    if not path.parts:
        raise EvidenceContentError("evidence reference must name a file")

    parent_fd = os.dup(root_fd)
    try:
        for part in path.parts[:-1]:
            try:
                next_fd = os.open(
                    part, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) |
                    getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd
                )
            except OSError as exc:
                raise EvidenceContentError(f"cannot safely open evidence directory: {reference}") from exc
            os.close(parent_fd)
            parent_fd = next_fd
        try:
            fd = os.open(
                path.parts[-1], os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd
            )
        except OSError as exc:
            raise EvidenceContentError(f"cannot safely open evidence file: {reference}") from exc
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise EvidenceContentError(f"evidence is not a regular file: {reference}")
            if before.st_size > _MAX_EVIDENCE_BYTES:
                raise EvidenceContentError(f"evidence exceeds {_MAX_EVIDENCE_BYTES} bytes: {reference}")
            digest = hashlib.sha256()
            total = 0
            while True:
                chunk = os.read(fd, 1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > _MAX_EVIDENCE_BYTES:
                    raise EvidenceContentError(f"evidence exceeds {_MAX_EVIDENCE_BYTES} bytes: {reference}")
                digest.update(chunk)
            after = os.fstat(fd)
            identity_before = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            identity_after = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            if identity_before != identity_after or total != after.st_size:
                raise EvidenceContentError(f"evidence changed while being read: {reference}")
            return digest.hexdigest(), total
        finally:
            os.close(fd)
    finally:
        os.close(parent_fd)


def verify_evidence_content(envelope: Any, registry: dict[str, Any], evidence_root: str | Path) -> dict[str, Any]:
    if not isinstance(envelope, dict):
        raise EvidenceContentError("evidence envelope must be an object")
    required = {"schema_version", "evidence_id", "backend_id", "source_repository",
                "source_revision", "scope", "assessment", "evidence", "test_runs", "limitations"}
    if set(envelope) != required:
        raise EvidenceContentError("evidence envelope fields do not match the v1 contract")
    if envelope["schema_version"] != "1.0" or envelope["assessment"] != "unverified":
        raise EvidenceContentError("unsupported schema or assessment; intake must remain unverified")
    evidence_id = envelope["evidence_id"]
    if not isinstance(evidence_id, str) or not _EVIDENCE_ID.fullmatch(evidence_id):
        raise EvidenceContentError("evidence_id has an invalid format")
    if not isinstance(registry, dict) or not isinstance(registry.get("backends"), list):
        raise EvidenceContentError("registry is malformed")
    matches = [item for item in registry["backends"] if isinstance(item, dict)
               and item.get("id") == envelope["backend_id"]]
    if len(matches) != 1:
        raise EvidenceContentError("backend_id is not uniquely registered")
    backend = matches[0]
    revision = envelope["source_revision"]
    if (envelope["source_repository"] != backend.get("source_repository")
            or revision != backend.get("source_commit")
            or not isinstance(revision, str) or not _REVISION.fullmatch(revision)):
        raise EvidenceContentError("evidence source identity does not match the immutable registry pin")
    if not isinstance(envelope["scope"], str) or envelope["scope"] not in {
        "source-audit", "fixture-test", "ci-validation", "isolated-runtime"
    }:
        raise EvidenceContentError("unsupported evidence scope")
    test_runs = envelope["test_runs"]
    if not isinstance(test_runs, list):
        raise EvidenceContentError("test_runs must be an array")
    for index, run in enumerate(test_runs):
        if not isinstance(run, dict) or set(run) != {
            "provider", "repository", "run_id", "run_url", "head_sha"
        }:
            raise EvidenceContentError(f"test_runs[{index}] has an invalid shape")
        run_id = run["run_id"]
        if (run["provider"] != "github-actions"
                or run["repository"] != backend["source_repository"]
                or not isinstance(run_id, int) or isinstance(run_id, bool) or run_id <= 0
                or run["run_url"] != f"https://github.com/{backend['source_repository']}/actions/runs/{run_id}"
                or run["head_sha"] != revision):
            raise EvidenceContentError(f"test_runs[{index}] does not match the pinned source identity")
    limitations = envelope["limitations"]
    if (not isinstance(limitations, list) or not limitations
            or any(not isinstance(value, str) or not value.strip() for value in limitations)):
        raise EvidenceContentError("limitations must be a non-empty array of non-empty strings")
    items = envelope["evidence"]
    if not isinstance(items, list) or not items:
        raise EvidenceContentError("evidence must be a non-empty array")

    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        root_fd = os.open(os.fspath(evidence_root), flags)
    except OSError as exc:
        raise EvidenceContentError("evidence root must be an existing non-symlink directory") from exc
    verified = []
    try:
        for index, item in enumerate(items):
            if not isinstance(item, dict) or set(item) != {"kind", "reference", "sha256", "source_revision"}:
                raise EvidenceContentError(f"evidence[{index}] has an invalid shape")
            if not isinstance(item["kind"], str) or item["kind"] not in {"source-file", "test-report", "workflow-log", "artifact", "audit-report"}:
                raise EvidenceContentError(f"evidence[{index}] has an invalid kind")
            if item["source_revision"] != revision:
                raise EvidenceContentError(f"evidence[{index}] is not bound to the pinned revision")
            expected = item["sha256"]
            if not isinstance(expected, str) or not _SHA256.fullmatch(expected):
                raise EvidenceContentError(f"evidence[{index}] has an invalid SHA-256")
            actual, size = _read_evidence_file(root_fd, item["reference"])
            if actual != expected:
                raise EvidenceContentError(f"evidence[{index}] digest mismatch")
            verified.append({"reference": item["reference"], "sha256": actual, "size_bytes": size})
    finally:
        os.close(root_fd)

    return {
        "valid": True,
        "evidence_id": envelope["evidence_id"],
        "backend_id": backend["id"],
        "source_repository": backend["source_repository"],
        "source_revision": revision,
        "assessment": "unverified",
        "verified_evidence_files": verified,
        "evidence_references_verified": True,
        "evidence_digests_recomputed": True,
        "provenance_authenticated": False,
        "reviewer_attestation_verified": False,
        "capability_promotion": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--envelope", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        envelope = json.loads(args.envelope.read_text(encoding="utf-8"))
        result = verify_evidence_content(envelope, registry, args.evidence_root)
    except (OSError, json.JSONDecodeError, EvidenceContentError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
