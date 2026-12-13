#!/usr/bin/env python3
"""Offline integrity checks for Penguins-Eggs-Suite registries."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA40 = re.compile(r"^[0-9a-f]{40}$")
SAFE_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$")

def validate_documents(manifest: dict, generation: dict, feeds: dict) -> list[str]:
    errors: list[str] = []
    sources = manifest.get("sources", [])
    source_ids = [item.get("id") for item in sources]
    source_paths = [item.get("path") for item in sources]
    source_urls = {item.get("url") for item in sources}
    source_by_url = {item.get("url"): item for item in sources}
    if manifest.get("schema_version") != "1.0":
        errors.append("source manifest schema_version must be 1.0")
    if set(manifest) != {"schema_version", "destination", "sources"}:
        errors.append("source manifest must retain the strict FSA v1.0 top-level shape")
    destination = manifest.get("destination", {})
    if destination.get("owner") != "Interested-Deving-1896" or destination.get("name") != "Penguins-Eggs-Suite":
        errors.append("source manifest destination identity does not match Penguins-Eggs-Suite")
    if destination.get("branch") != "main" or destination.get("expected_state") != "existing":
        errors.append("source manifest must target the existing main branch")
    if not sources:
        errors.append("source manifest must contain at least one code source")
    if len(source_ids) != len(set(source_ids)):
        errors.append("source manifest contains duplicate source IDs")
    if len(source_paths) != len(set(source_paths)):
        errors.append("source manifest contains duplicate destination paths")
    for item in sources:
        source_id = item.get("id", "")
        path = item.get("path", "")
        if not SAFE_ID.fullmatch(source_id):
            errors.append(f"invalid source ID: {source_id!r}")
        if not path or path.startswith("/") or ".." in Path(path).parts or "\\" in path:
            errors.append(f"unsafe source destination path: {path!r}")
        if not SHA40.fullmatch(item.get("commit_sha", "")):
            errors.append(f"source {source_id!r} does not have a full immutable 40-character SHA")
        evidence = item.get("license_evidence", {})
        if evidence.get("review_status") not in {"pending", "approved", "blocked"}:
            errors.append(f"source {source_id!r} has an invalid license review status")
        if not evidence.get("spdx_expression") or not evidence.get("evidence_url"):
            errors.append(f"source {source_id!r} is missing license evidence fields")
    if generation.get("schema_version") != "1.0" or generation.get("contract_version") != "v1":
        errors.append("generation registry schema or contract version is unsupported")
    if generation.get("selection_policy") != "explicit":
        errors.append("generation selection policy must remain explicit")
    if generation.get("default_backend") is not None:
        errors.append("global default backend must remain unset pending policy review")
    backends = generation.get("backends", [])
    backend_ids = [item.get("id") for item in backends]
    if set(backend_ids) != {"next", "legacy"} or len(backend_ids) != len(set(backend_ids)):
        errors.append("generation registry must contain exactly one next and one legacy backend")
    for backend in backends:
        source_url = "https://github.com/" + backend.get("source_repository", "")
        source = source_by_url.get(source_url)
        if source is None:
            errors.append(f"backend {backend.get('id')!r} does not reference a code source in the FSA manifest")
            continue
        if backend.get("source_commit") != source.get("commit_sha"):
            errors.append(f"backend {backend.get('id')!r} source pin does not match the FSA manifest")
        if backend.get("mount_path") != source.get("path"):
            errors.append(f"backend {backend.get('id')!r} mount path does not match the source manifest")
        if backend.get("independent_lifecycle") is not True:
            errors.append(f"backend {backend.get('id')!r} must retain an independent lifecycle")
    policy = feeds.get("policy", {})
    if feeds.get("schema_version") != "1.0":
        errors.append("distribution feed registry schema_version must be 1.0")
    if policy.get("import_into_application_source") is not False:
        errors.append("distribution feeds must not be imported into application source")
    if policy.get("bulk_copy_artifacts") is not False:
        errors.append("distribution artifacts must not be bulk-copied")
    if policy.get("copy_signing_material") is not False:
        errors.append("distribution signing material must not be copied")
    if policy.get("require_signature_and_provenance_verification") is not True:
        errors.append("distribution feeds must require signature and provenance verification")
    feed_ids = [item.get("id") for item in feeds.get("feeds", [])]
    if len(feed_ids) != len(set(feed_ids)):
        errors.append("distribution feed registry contains duplicate IDs")
    for feed in feeds.get("feeds", []):
        if feed.get("source_url") in source_urls:
            errors.append(f"distribution feed {feed.get('id')!r} must not appear as a code source")
        if feed.get("id") in source_ids:
            errors.append(f"distribution feed {feed.get('id')!r} must not share a code-source ID")
        if not SHA40.fullmatch(feed.get("source_commit", "")):
            errors.append(f"distribution feed {feed.get('id')!r} does not have a full immutable SHA")
        if feed.get("license_review_status") not in {"pending", "approved", "blocked"}:
            errors.append(f"distribution feed {feed.get('id')!r} has an invalid license review status")
        key_evidence = feed.get("key_file_evidence", [])
        if not key_evidence:
            errors.append(f"distribution feed {feed.get('id')!r} is missing key-file evidence")
        for key_file in key_evidence:
            if key_file.get("state") == "empty" and key_file.get("verification_status") != "unusable":
                errors.append(f"empty key file {key_file.get('path')!r} must be marked unusable")
            if key_file.get("state") == "present" and key_file.get("verification_status") not in {"fingerprint_unverified", "verified"}:
                errors.append(f"present key file {key_file.get('path')!r} has an invalid verification status")
    if set(feed_ids) != {"native-package-repositories", "ubuntu-ppa"}:
        errors.append("distribution feed registry must contain the native package repository and Ubuntu PPA")
    return errors

def main() -> int:
    paths = {
        "manifest": ROOT / "config/source-repositories.json",
        "generation": ROOT / "config/generation-backends.json",
        "feeds": ROOT / "config/distribution-feeds.json",
        "generation_schema": ROOT / "schema/generation-backend-registry.schema.json",
        "envelope_schema": ROOT / "schema/generation-backend-envelope.schema.json",
        "feed_schema": ROOT / "schema/distribution-feeds.schema.json",
    }
    try:
        documents = {name: json.loads(path.read_text(encoding="utf-8")) for name, path in paths.items()}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"configuration load failed: {exc}", file=sys.stderr)
        return 2
    errors = validate_documents(documents["manifest"], documents["generation"], documents["feeds"])
    for name in ("generation_schema", "envelope_schema", "feed_schema"):
        if documents[name].get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            errors.append(f"{name} must declare JSON Schema draft 2020-12")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Penguins-Eggs-Suite registry integrity checks passed.")
    print("Note: this does not approve licenses, execute FSA preflight, import source code, or validate runtime adapters.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
