"""Authenticate pinned backend CI workflow-run metadata through the GitHub API.

This verifies workflow-run identity and successful completion only. It does not
bind local evidence bytes to a run artifact, attest reviewers, or qualify a backend.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_ALLOWED_EVENTS = {"push", "workflow_dispatch"}
_API_VERSION = "2022-11-28"
_TIMEOUT_SECONDS = 20


class ProvenanceError(ValueError):
    """Raised when workflow-run provenance cannot be authenticated."""


def _fetch_workflow_run(repository: str, run_id: int, token: str) -> dict[str, Any]:
    owner, name = repository.split("/", 1)
    path = "/repos/{}/{}/actions/runs/{}".format(
        urllib.parse.quote(owner, safe=""),
        urllib.parse.quote(name, safe=""),
        run_id,
    )
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": _API_VERSION,
            "User-Agent": "penguins-eggs-suite-evidence-provenance",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise ProvenanceError("GitHub API returned a non-success status")
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ProvenanceError(
            "GitHub API could not read workflow run (HTTP {})".format(exc.code)
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProvenanceError("GitHub API workflow-run request failed") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProvenanceError("GitHub API returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise ProvenanceError("GitHub API workflow-run response must be an object")
    return payload


def verify_workflow_provenance(
    envelope: Any,
    registry: dict[str, Any],
    token: str,
    fetch_run: Callable[[str, int, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verify each declared run against authenticated GitHub Actions API metadata."""
    if not isinstance(token, str) or not token.strip():
        raise ProvenanceError("a read-only GitHub token is required")
    if not isinstance(envelope, dict):
        raise ProvenanceError("evidence envelope must be an object")
    required = {
        "schema_version", "evidence_id", "backend_id", "source_repository",
        "source_revision", "scope", "assessment", "evidence", "test_runs",
        "limitations",
    }
    if set(envelope) != required:
        raise ProvenanceError("evidence envelope fields do not match the v1 contract")
    if envelope["schema_version"] != "1.0" or envelope["assessment"] != "unverified":
        raise ProvenanceError("unsupported schema or assessment; intake must remain unverified")

    if not isinstance(registry, dict) or not isinstance(registry.get("backends"), list):
        raise ProvenanceError("registry is malformed")
    backend_id = envelope["backend_id"]
    matches = [
        item for item in registry["backends"]
        if isinstance(item, dict) and item.get("id") == backend_id
    ]
    if len(matches) != 1:
        raise ProvenanceError("backend_id is not uniquely registered")
    backend = matches[0]
    repository = backend.get("source_repository")
    revision = envelope["source_revision"]
    source_ref = backend.get("source_ref")
    if (
        not isinstance(repository, str)
        or not _REPOSITORY.fullmatch(repository)
        or envelope["source_repository"] != repository
        or not isinstance(revision, str)
        or not _REVISION.fullmatch(revision)
        or backend.get("source_commit") != revision
        or not isinstance(source_ref, str)
        or not source_ref.strip()
    ):
        raise ProvenanceError("evidence source identity does not match the immutable registry pin")

    test_runs = envelope["test_runs"]
    if not isinstance(test_runs, list) or not test_runs:
        raise ProvenanceError("at least one test run is required for provenance verification")

    fetch = fetch_run or _fetch_workflow_run
    verified = []
    seen_ids: set[int] = set()
    for index, run_ref in enumerate(test_runs):
        if not isinstance(run_ref, dict) or set(run_ref) != {
            "provider", "repository", "run_id", "run_url", "head_sha"
        }:
            raise ProvenanceError("test_runs[{}] has an invalid shape".format(index))
        run_id = run_ref["run_id"]
        if (
            run_ref["provider"] != "github-actions"
            or run_ref["repository"] != repository
            or not isinstance(run_id, int)
            or isinstance(run_id, bool)
            or run_id <= 0
            or run_id in seen_ids
            or run_ref["run_url"] != "https://github.com/{}/actions/runs/{}".format(repository, run_id)
            or run_ref["head_sha"] != revision
        ):
            raise ProvenanceError("test_runs[{}] does not match the pinned source identity".format(index))
        seen_ids.add(run_id)

        run = fetch(repository, run_id, token)
        if not isinstance(run, dict):
            raise ProvenanceError("GitHub workflow-run response is malformed")
        run_repository = run.get("repository")
        if not isinstance(run_repository, dict):
            raise ProvenanceError("workflow run has no repository identity")
        if (
            run.get("id") != run_id
            or run_repository.get("full_name") != repository
            or run.get("head_sha") != revision
            or run.get("head_branch") != source_ref
            or run.get("event") not in _ALLOWED_EVENTS
            or run.get("status") != "completed"
            or run.get("conclusion") != "success"
        ):
            raise ProvenanceError(
                "workflow run {} does not prove successful execution at the pinned repository/ref/commit".format(run_id)
            )
        verified.append({
            "run_id": run_id,
            "run_url": run_ref["run_url"],
            "repository": repository,
            "head_branch": source_ref,
            "head_sha": revision,
            "event": run["event"],
            "conclusion": "success",
        })

    return {
        "valid": True,
        "evidence_id": envelope["evidence_id"],
        "backend_id": backend_id,
        "source_repository": repository,
        "source_revision": revision,
        "assessment": "unverified",
        "verified_workflow_runs": verified,
        "workflow_run_provenance_verified": True,
        "evidence_artifact_binding_verified": False,
        "provenance_authenticated": False,
        "reviewer_attestation_verified": False,
        "capability_promotion": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--envelope", type=Path, required=True)
    args = parser.parse_args()
    try:
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        envelope = json.loads(args.envelope.read_text(encoding="utf-8"))
        result = verify_workflow_provenance(
            envelope, registry, os.environ.get("GITHUB_TOKEN", "")
        )
    except (OSError, json.JSONDecodeError, ProvenanceError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
