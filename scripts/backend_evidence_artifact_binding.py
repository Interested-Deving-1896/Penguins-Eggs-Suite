"""Bind evidence files to authenticated GitHub Actions run artifacts.

This stage downloads only artifacts attached to already-verified workflow runs.
It validates GitHub's artifact archive digest and the digest of each selected
file inside the archive. It never executes a backend or promotes capabilities.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import stat
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from typing import Any, Callable
from urllib.parse import urlsplit

from backend_evidence_provenance import (
    ProvenanceError,
    _fetch_workflow_run,
    verify_workflow_provenance,
)

_MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
_MAX_UNCOMPRESSED_BYTES = 64 * 1024 * 1024
_MAX_ARCHIVE_ENTRIES = 256
_TIMEOUT_SECONDS = 30
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class ArtifactBindingError(ValueError):
    """Raised when a run artifact cannot be safely bound to evidence bytes."""


def _api_url(repository: str, suffix: str) -> str:
    owner, name = repository.split("/", 1)
    return "https://api.github.com/repos/{}/{}/{}".format(
        urllib.parse.quote(owner, safe=""),
        urllib.parse.quote(name, safe=""),
        suffix.lstrip("/"),
    )


def _api_json(repository: str, suffix: str, token: str) -> dict[str, Any]:
    request = urllib.request.Request(
        _api_url(repository, suffix),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "penguins-eggs-suite-evidence-artifact-binding",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise ArtifactBindingError("GitHub API returned a non-success status")
            raw_payload = response.read(4 * 1024 * 1024 + 1)
            if len(raw_payload) > 4 * 1024 * 1024:
                raise ArtifactBindingError("GitHub API artifact response exceeds the size limit")
            payload = json.loads(raw_payload.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ArtifactBindingError(
            "GitHub API artifact request failed (HTTP {})".format(exc.code)
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ArtifactBindingError("GitHub API artifact request failed") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArtifactBindingError("GitHub API returned invalid artifact JSON") from exc
    if not isinstance(payload, dict):
        raise ArtifactBindingError("GitHub API artifact response must be an object")
    return payload


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _read_limited(response: Any, limit: int) -> bytes:
    chunks = []
    total = 0
    while True:
        chunk = response.read(min(1024 * 1024, limit + 1 - total))
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise ArtifactBindingError("artifact archive exceeds the configured size limit")
        chunks.append(chunk)
    return b"".join(chunks)


def _download_artifact(repository: str, artifact_id: int, token: str) -> bytes:
    request = urllib.request.Request(
        _api_url(repository, "actions/artifacts/{}/zip".format(artifact_id)),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "penguins-eggs-suite-evidence-artifact-binding",
        },
        method="GET",
    )
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        try:
            response = opener.open(request, timeout=_TIMEOUT_SECONDS)
        except urllib.error.HTTPError as exc:
            if exc.code not in {301, 302, 303, 307, 308}:
                raise ArtifactBindingError(
                    "GitHub artifact download failed (HTTP {})".format(exc.code)
                ) from exc
            location = exc.headers.get("Location")
            if not isinstance(location, str) or not location:
                raise ArtifactBindingError("artifact download redirect has no location") from exc
            target = urlsplit(location)
            if target.scheme != "https" or not target.hostname or target.username or target.password:
                raise ArtifactBindingError("artifact download redirect is not a safe HTTPS URL") from exc
            # The signed storage URL is fetched without forwarding the GitHub token.
            response = urllib.request.urlopen(
                urllib.request.Request(location, headers={"User-Agent": "penguins-eggs-suite-evidence-artifact-binding"}),
                timeout=_TIMEOUT_SECONDS,
            )
        with response:
            return _read_limited(response, _MAX_ARCHIVE_BYTES)
    except ArtifactBindingError:
        raise
    except urllib.error.HTTPError as exc:
        raise ArtifactBindingError(
            "artifact storage download failed (HTTP {})".format(exc.code)
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ArtifactBindingError("artifact storage download failed") from exc


def _safe_archive_member(info: zipfile.ZipInfo) -> bool:
    name = info.filename
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name:
        return False
    if name.startswith("/"):
        return False
    checked_name = name[:-1] if info.is_dir() and name.endswith("/") else name
    parts = checked_name.split("/")
    if not checked_name or any(part in {"", ".", ".."} for part in parts):
        return False
    mode = (info.external_attr >> 16) & 0xFFFF
    file_type = stat.S_IFMT(mode)
    if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
        return False
    if info.is_dir() and file_type not in (0, stat.S_IFDIR):
        return False
    if not info.is_dir() and file_type == stat.S_IFDIR:
        return False
    return True


def _digest_archive_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with archive.open(info, "r") as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > _MAX_UNCOMPRESSED_BYTES:
                raise ArtifactBindingError("evidence file exceeds the uncompressed size limit")
            digest.update(chunk)
    if total != info.file_size:
        raise ArtifactBindingError("archive member size does not match its ZIP metadata")
    return digest.hexdigest(), total


def _verify_archive_file(archive_bytes: bytes, archive_path: str, expected_sha256: str) -> dict[str, Any]:
    if not isinstance(archive_path, str) or not archive_path or not _SHA256.fullmatch(expected_sha256 or ""):
        raise ArtifactBindingError("archive path or evidence SHA-256 is malformed")
    if "\x00" in archive_path or "\\" in archive_path or archive_path.startswith("/"):
        raise ArtifactBindingError("archive_path must be a safe POSIX relative path")
    if any(part in {"", ".", ".."} for part in archive_path.split("/")):
        raise ArtifactBindingError("archive_path must not traverse outside the artifact root")
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes), "r") as archive:
            infos = archive.infolist()
            if not infos or len(infos) > _MAX_ARCHIVE_ENTRIES:
                raise ArtifactBindingError("artifact archive has an invalid entry count")
            if sum(info.file_size for info in infos) > _MAX_UNCOMPRESSED_BYTES:
                raise ArtifactBindingError("artifact archive exceeds the uncompressed size limit")
            names = [info.filename for info in infos]
            if len(names) != len(set(names)):
                raise ArtifactBindingError("artifact archive contains duplicate member names")
            for info in infos:
                if not _safe_archive_member(info):
                    raise ArtifactBindingError("artifact archive contains an unsafe member path or type")
            matches = [
                info for info in infos
                if info.filename == archive_path and not info.is_dir()
            ]
            if len(matches) != 1:
                raise ArtifactBindingError("requested evidence file is absent or unsafe in the artifact")
            actual, size = _digest_archive_member(archive, matches[0])
    except ArtifactBindingError:
        raise
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, zlib.error) as exc:
        raise ArtifactBindingError("artifact archive is invalid or unreadable") from exc
    if actual != expected_sha256:
        raise ArtifactBindingError("artifact evidence file digest does not match the evidence envelope")
    return {"sha256": actual, "size_bytes": size, "archive_path": archive_path}


def verify_evidence_artifact_bindings(
    envelope: Any,
    registry: dict[str, Any],
    manifest: Any,
    token: str,
    fetch_run: Callable[[str, int, str], dict[str, Any]] | None = None,
    fetch_artifacts: Callable[[str, int, str], dict[str, Any]] | None = None,
    download_artifact: Callable[[str, int, str], bytes] | None = None,
) -> dict[str, Any]:
    """Authenticate run provenance, artifact identity/digest, and evidence file bytes."""
    if not isinstance(token, str) or not token.strip():
        raise ArtifactBindingError("a read-only GitHub token is required")
    if not isinstance(envelope, dict) or not isinstance(manifest, dict):
        raise ArtifactBindingError("envelope and binding manifest must be objects")
    required_manifest = {
        "schema_version", "evidence_id", "backend_id", "source_repository",
        "source_revision", "bindings",
    }
    if set(manifest) != required_manifest or manifest.get("schema_version") != "1.0":
        raise ArtifactBindingError("binding manifest does not match the v1 contract")
    for key in ("evidence_id", "backend_id", "source_repository", "source_revision"):
        if manifest.get(key) != envelope.get(key):
            raise ArtifactBindingError("binding manifest {} does not match the evidence envelope".format(key))

    run_fetch = fetch_run or _fetch_workflow_run
    try:
        provenance = verify_workflow_provenance(envelope, registry, token, run_fetch)
    except ProvenanceError as exc:
        raise ArtifactBindingError("workflow-run provenance verification failed: {}".format(exc)) from exc
    verified_run_ids = {item["run_id"] for item in provenance["verified_workflow_runs"]}

    evidence_items = envelope.get("evidence")
    if not isinstance(evidence_items, list) or not evidence_items:
        raise ArtifactBindingError("evidence must be a non-empty array")
    evidence_by_ref = {}
    for item in evidence_items:
        if not isinstance(item, dict) or not isinstance(item.get("reference"), str):
            raise ArtifactBindingError("evidence entry is malformed")
        reference = item["reference"]
        if reference in evidence_by_ref:
            raise ArtifactBindingError("evidence references must be unique")
        evidence_by_ref[reference] = item

    bindings = manifest.get("bindings")
    if not isinstance(bindings, list) or len(bindings) != len(evidence_by_ref):
        raise ArtifactBindingError("each evidence file must have exactly one artifact binding")

    fetch_list = fetch_artifacts or _fetch_artifacts
    download = download_artifact or _download_artifact
    artifact_cache: dict[tuple[int, int], tuple[dict[str, Any], bytes]] = {}
    seen_references = set()
    verified = []

    for index, binding in enumerate(bindings):
        if not isinstance(binding, dict) or set(binding) != {
            "run_id", "artifact_id", "artifact_name", "archive_path",
            "evidence_reference", "evidence_sha256",
        }:
            raise ArtifactBindingError("bindings[{}] has an invalid shape".format(index))
        run_id = binding["run_id"]
        artifact_id = binding["artifact_id"]
        reference = binding["evidence_reference"]
        if (
            not isinstance(run_id, int) or isinstance(run_id, bool) or run_id not in verified_run_ids
            or not isinstance(artifact_id, int) or isinstance(artifact_id, bool) or artifact_id <= 0
            or not isinstance(binding["artifact_name"], str) or not binding["artifact_name"].strip()
            or not isinstance(reference, str) or reference not in evidence_by_ref
            or reference in seen_references
        ):
            raise ArtifactBindingError("bindings[{}] does not identify a unique verified evidence item".format(index))
        seen_references.add(reference)
        evidence_item = evidence_by_ref[reference]
        if binding["evidence_sha256"] != evidence_item.get("sha256"):
            raise ArtifactBindingError("binding digest does not match the evidence envelope")

        cache_key = (run_id, artifact_id)
        if cache_key not in artifact_cache:
            listing = fetch_list(envelope["source_repository"], run_id, token)
            if not isinstance(listing, dict) or not isinstance(listing.get("artifacts"), list):
                raise ArtifactBindingError("GitHub artifact listing is malformed")
            matches = [
                item for item in listing["artifacts"]
                if isinstance(item, dict)
                and isinstance(item.get("id"), int)
                and not isinstance(item.get("id"), bool)
                and item.get("id") == artifact_id
            ]
            if len(matches) != 1:
                raise ArtifactBindingError("artifact ID is not uniquely attached to the verified run")
            artifact = matches[0]
            digest = artifact.get("digest")
            if (
                artifact.get("name") != binding["artifact_name"]
                or artifact.get("expired") is not False
                or not isinstance(digest, str)
                or not digest.startswith("sha256:")
                or not _SHA256.fullmatch(digest[7:])
            ):
                raise ArtifactBindingError("artifact metadata is expired, mismatched, or lacks a SHA-256 digest")
            archive_bytes = download(envelope["source_repository"], artifact_id, token)
            if not isinstance(archive_bytes, bytes) or len(archive_bytes) > _MAX_ARCHIVE_BYTES:
                raise ArtifactBindingError("artifact download is not a bounded byte archive")
            archive_digest = hashlib.sha256(archive_bytes).hexdigest()
            if "sha256:" + archive_digest != digest:
                raise ArtifactBindingError("downloaded artifact archive digest does not match GitHub metadata")
            artifact_cache[cache_key] = (artifact, archive_bytes)

        artifact, archive_bytes = artifact_cache[cache_key]
        member = _verify_archive_file(
            archive_bytes, binding["archive_path"], evidence_item.get("sha256", "")
        )
        verified.append({
            "evidence_reference": reference,
            "run_id": run_id,
            "artifact_id": artifact_id,
            "artifact_name": artifact["name"],
            "artifact_archive_sha256": artifact["digest"].split(":", 1)[1],
            **member,
        })

    if seen_references != set(evidence_by_ref):
        raise ArtifactBindingError("not all evidence files are bound to a verified run artifact")

    return {
        "valid": True,
        "evidence_id": envelope["evidence_id"],
        "backend_id": envelope["backend_id"],
        "source_repository": envelope["source_repository"],
        "source_revision": envelope["source_revision"],
        "assessment": "unverified",
        "verified_artifact_evidence": verified,
        "workflow_run_provenance_verified": True,
        "artifact_archive_digests_verified": True,
        "evidence_artifact_binding_verified": True,
        "provenance_authenticated": True,
        "reviewer_attestation_verified": False,
        "capability_promotion": False,
    }


def _fetch_artifacts(repository: str, run_id: int, token: str) -> dict[str, Any]:
    artifacts = []
    total_count = None
    for page in range(1, 6):
        payload = _api_json(
            repository,
            "actions/runs/{}/artifacts?per_page=100&page={}".format(run_id, page),
            token,
        )
        page_artifacts = payload.get("artifacts")
        if not isinstance(page_artifacts, list):
            raise ArtifactBindingError("GitHub artifact listing is malformed")
        artifacts.extend(page_artifacts)
        count = payload.get("total_count")
        if isinstance(count, int) and not isinstance(count, bool):
            total_count = count
        if not page_artifacts or (total_count is not None and len(artifacts) >= total_count):
            break
    if total_count is not None and len(artifacts) < total_count:
        raise ArtifactBindingError("GitHub artifact listing exceeds the pagination safety bound")
    return {"artifacts": artifacts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--envelope", type=Path, required=True)
    parser.add_argument("--bindings", type=Path, required=True)
    args = parser.parse_args()
    try:
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        envelope = json.loads(args.envelope.read_text(encoding="utf-8"))
        manifest = json.loads(args.bindings.read_text(encoding="utf-8"))
        result = verify_evidence_artifact_bindings(
            envelope, registry, manifest, os.environ.get("GITHUB_TOKEN", "")
        )
    except (OSError, json.JSONDecodeError, ArtifactBindingError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
