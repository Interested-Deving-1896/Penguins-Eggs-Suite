#!/usr/bin/env python3
"""Cross-check Suite source/feed registries against FSA's immutable identity registry."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _repo_name(url: str) -> str:
    prefix = "https://github.com/"
    if not isinstance(url, str) or not url.startswith(prefix):
        return ""
    return url[len(prefix):].removesuffix(".git").strip("/")


def validate_identity_alignment(
    identity: dict,
    manifest: dict,
    generation: dict,
    feeds: dict,
) -> list[str]:
    errors: list[str] = []
    records = identity.get("repositories", [])
    by_name: dict[str, dict] = {}
    by_id: dict[tuple[str, str, int], dict] = {}
    for record in records:
        provider = record.get("provider")
        host = record.get("host")
        repo_id = record.get("identity", {}).get("repository_id")
        name = record.get("current_full_name")
        if provider != "github" or host != "github.com" or not isinstance(repo_id, int) or repo_id <= 0 or not name:
            errors.append("identity registry contains an invalid GitHub identity record")
            continue
        key = (provider, host, repo_id)
        if key in by_id:
            errors.append(f"duplicate immutable identity: {repo_id}")
        if name in by_name:
            errors.append(f"duplicate current repository locator: {name}")
        by_id[key] = record
        by_name[name] = record

    suite_name = "Interested-Deving-1896/Penguins-Eggs-Suite"
    suite = by_name.get(suite_name)
    if not suite or suite.get("role") != "control-plane":
        errors.append("Suite control-plane identity is missing or has the wrong role")

    source_by_name = {
        _repo_name(item.get("url", "")): item
        for item in manifest.get("sources", [])
    }
    backend_by_generation = {
        item.get("generation"): item
        for item in generation.get("backends", [])
    }
    for generation_name in ("next", "legacy"):
        backend = backend_by_generation.get(generation_name)
        if not backend:
            errors.append(f"Suite generation backend is missing: {generation_name}")
            continue
        name = backend.get("source_repository")
        record = by_name.get(name)
        source = source_by_name.get(name)
        if not record or record.get("role") != "generation-backend" or record.get("generation") != generation_name:
            errors.append(f"FSA identity role/generation mismatch for backend: {generation_name}")
        if not source:
            errors.append(f"Suite source manifest omits backend repository: {name}")
        elif backend.get("source_commit") != source.get("commit_sha") or backend.get("mount_path") != source.get("path"):
            errors.append(f"Suite backend pin/path differs from source manifest: {generation_name}")

    feed_names = {
        item.get("source_repository")
        for item in feeds.get("feeds", [])
    }
    for name in feed_names:
        record = by_name.get(name)
        if not record or record.get("role") != "distribution-feed":
            errors.append(f"distribution feed is missing or misclassified in FSA identity registry: {name}")
        if name in source_by_name:
            errors.append(f"distribution feed must not appear in Suite source manifest: {name}")

    for name, source in source_by_name.items():
        record = by_name.get(name)
        if not record:
            errors.append(f"Suite source is missing from FSA identity registry: {name}")
        elif record.get("role") in {"distribution-feed", "control-plane"}:
            errors.append(f"Suite code source has non-source identity role: {name}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity-registry", required=True, type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        identity = json.loads(args.identity_registry.read_text(encoding="utf-8"))
        manifest = json.loads((args.root / "config/source-repositories.json").read_text(encoding="utf-8"))
        generation = json.loads((args.root / "config/generation-backends.json").read_text(encoding="utf-8"))
        feeds = json.loads((args.root / "config/distribution-feeds.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"identity alignment input failed: {exc}", file=sys.stderr)
        return 2
    errors = validate_identity_alignment(identity, manifest, generation, feeds)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Suite registries align with FSA immutable repository identities.")
    print("This verifies identity/role/pin consistency only; it does not approve imports, licenses, signatures, or renames.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
