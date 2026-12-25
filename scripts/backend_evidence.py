"""Validate metadata-only backend evidence envelopes against immutable Suite pins.

This validator checks caller-supplied evidence metadata only. It does not fetch
references, recompute artifact digests, authenticate reviewers, promote
capabilities, or import/execute a backend.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from backend_registry import load_registry

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_EVIDENCE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,95}$")
_ALLOWED_TOP_LEVEL = {
    "schema_version", "evidence_id", "backend_id", "source_repository",
    "source_revision", "scope", "assessment", "evidence", "test_runs",
    "limitations",
}
_ALLOWED_EVIDENCE = {"kind", "reference", "sha256", "source_revision"}
_ALLOWED_TEST_RUN = {"provider", "repository", "run_id", "run_url", "head_sha"}
_SCOPES = {"source-audit", "fixture-test", "ci-validation", "isolated-runtime"}
_EVIDENCE_KINDS = {"source-file", "test-report", "workflow-log", "artifact", "audit-report"}


class EvidenceError(ValueError):
    """Raised when an evidence envelope is malformed or mismatched."""


def _nonempty_string(value: Any, field: str, *, maximum: int = 2048) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise EvidenceError(f"{field} must be a non-empty string of at most {maximum} characters")
    return value


def validate_evidence_envelope(envelope: Any, registry: dict[str, Any]) -> dict[str, Any]:
    """Validate an envelope's declared identity and evidence metadata.

    A successful result means only that the envelope is structurally consistent
    with the registry pin. It is not proof that referenced evidence exists,
    that its declared digest is correct, or that a capability is qualified.
    """
    if not isinstance(envelope, dict):
        raise EvidenceError("evidence envelope must be an object")
    unknown = set(envelope) - _ALLOWED_TOP_LEVEL
    missing = _ALLOWED_TOP_LEVEL - set(envelope)
    if unknown:
        raise EvidenceError(f"unknown evidence envelope fields: {', '.join(sorted(unknown))}")
    if missing:
        raise EvidenceError(f"missing evidence envelope fields: {', '.join(sorted(missing))}")
    if envelope["schema_version"] != "1.0":
        raise EvidenceError("unsupported evidence envelope schema_version")
    evidence_id = _nonempty_string(envelope["evidence_id"], "evidence_id", maximum=96)
    if not _EVIDENCE_ID.fullmatch(evidence_id):
        raise EvidenceError("evidence_id has an invalid format")
    backend_id = _nonempty_string(envelope["backend_id"], "backend_id", maximum=32)
    registered = {item["id"]: item for item in registry["backends"]}
    backend = registered.get(backend_id)
    if backend is None:
        raise EvidenceError(f"unknown backend_id: {backend_id}")

    if envelope["source_repository"] != backend["source_repository"]:
        raise EvidenceError("source_repository does not match the immutable backend registry")
    revision = envelope["source_revision"]
    if not isinstance(revision, str) or not _REVISION.fullmatch(revision):
        raise EvidenceError("source_revision must be a full immutable revision")
    if revision != backend["source_commit"]:
        raise EvidenceError("source_revision does not match the immutable backend registry")
    scope = envelope["scope"]
    if not isinstance(scope, str) or scope not in _SCOPES:
        raise EvidenceError("scope is not an allowed evidence scope")
    # Intake never upgrades trust or capability state. Review is intentionally
    # not a required field while project review requirements are deferred.
    if envelope["assessment"] != "unverified":
        raise EvidenceError("assessment must remain unverified; evidence intake cannot promote capability state")

    evidence = envelope["evidence"]
    if not isinstance(evidence, list) or not evidence:
        raise EvidenceError("evidence must be a non-empty array")
    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            raise EvidenceError(f"evidence[{index}] must be an object")
        if set(item) != _ALLOWED_EVIDENCE:
            raise EvidenceError(f"evidence[{index}] must contain exactly {', '.join(sorted(_ALLOWED_EVIDENCE))}")
        kind = item["kind"]
        if not isinstance(kind, str) or kind not in _EVIDENCE_KINDS:
            raise EvidenceError(f"evidence[{index}].kind is invalid")
        _nonempty_string(item["reference"], f"evidence[{index}].reference")
        if not isinstance(item["sha256"], str) or not _SHA256.fullmatch(item["sha256"]):
            raise EvidenceError(f"evidence[{index}].sha256 must be a lowercase SHA-256 digest")
        if item["source_revision"] != revision:
            raise EvidenceError(f"evidence[{index}] is not bound to the exact backend revision")

    test_runs = envelope["test_runs"]
    if not isinstance(test_runs, list):
        raise EvidenceError("test_runs must be an array")
    for index, run in enumerate(test_runs):
        if not isinstance(run, dict) or set(run) != _ALLOWED_TEST_RUN:
            raise EvidenceError(f"test_runs[{index}] must contain exactly {', '.join(sorted(_ALLOWED_TEST_RUN))}")
        if run["provider"] != "github-actions":
            raise EvidenceError(f"test_runs[{index}].provider is unsupported")
        if run["repository"] != backend["source_repository"]:
            raise EvidenceError(f"test_runs[{index}].repository does not match the backend source")
        if not isinstance(run["run_id"], int) or isinstance(run["run_id"], bool) or run["run_id"] <= 0:
            raise EvidenceError(f"test_runs[{index}].run_id must be a positive integer")
        run_url = _nonempty_string(run["run_url"], f"test_runs[{index}].run_url")
        parsed = urlsplit(run_url)
        expected_path = f"/{backend['source_repository']}/actions/runs/{run['run_id']}"
        if (
            parsed.scheme != "https"
            or parsed.netloc != "github.com"
            or parsed.path != expected_path
            or parsed.query
            or parsed.fragment
        ):
            raise EvidenceError(f"test_runs[{index}].run_url must be the canonical GitHub Actions URL for its repository and run_id")
        if run["head_sha"] != revision:
            raise EvidenceError(f"test_runs[{index}] head_sha does not match the backend source revision")

    limitations = envelope["limitations"]
    if not isinstance(limitations, list) or not limitations:
        raise EvidenceError("limitations must be a non-empty array")
    for index, limitation in enumerate(limitations):
        _nonempty_string(limitation, f"limitations[{index}]")

    return {
        "valid": True,
        "evidence_id": evidence_id,
        "backend_id": backend_id,
        "source_repository": backend["source_repository"],
        "source_revision": revision,
        "assessment": "unverified",
        "capability_promotion": False,
        "evidence_references_verified": False,
        "evidence_digests_recomputed": False,
        "reviewer_attestation_verified": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--envelope", type=Path, required=True)
    args = parser.parse_args()
    registry = load_registry(args.registry)
    try:
        envelope = json.loads(args.envelope.read_text(encoding="utf-8"))
        result = validate_evidence_envelope(envelope, registry)
    except (OSError, json.JSONDecodeError, EvidenceError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
