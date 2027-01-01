"""Offline reachability checks for declared backend artifact dependencies."""
from __future__ import annotations

from collections import deque
from typing import Any

from backend_artifact_manifest import ManifestError, validate_manifest


class DependencyClosureError(ManifestError):
    """Raised when declared artifact roots do not cover the manifest graph."""


def validate_dependency_closure(manifest: Any, root_artifact_ids: Any) -> list[str]:
    """Require every declared artifact to be reachable from explicit runtime roots.

    Edges are directed from a requiring artifact to the artifact it requires.
    The caller must provide the root artifacts for the exact operation being
    qualified. This checks only the completeness of the *declared* graph; it
    cannot discover dependencies omitted from the manifest.
    """
    validate_manifest(manifest)
    if type(root_artifact_ids) is not list or not root_artifact_ids:
        raise DependencyClosureError("an explicit non-empty root_artifact_ids list is required")

    artifact_order = [item["id"] for item in manifest["artifacts"]]
    known = set(artifact_order)
    roots: list[str] = []
    seen_roots: set[str] = set()
    for root in root_artifact_ids:
        if type(root) is not str or not root:
            raise DependencyClosureError("root artifact IDs must be non-empty strings")
        if root not in known:
            raise DependencyClosureError(f"unknown root artifact: {root}")
        if root in seen_roots:
            raise DependencyClosureError(f"duplicate root artifact: {root}")
        seen_roots.add(root)
        roots.append(root)

    adjacency: dict[str, list[str]] = {artifact_id: [] for artifact_id in artifact_order}
    for edge in manifest["dependency_edges"]:
        adjacency[edge["from"]].append(edge["to"])

    reached = set(roots)
    pending = deque(roots)
    while pending:
        current = pending.popleft()
        for dependency in adjacency[current]:
            if dependency not in reached:
                reached.add(dependency)
                pending.append(dependency)

    unreachable = [artifact_id for artifact_id in artifact_order if artifact_id not in reached]
    if unreachable:
        raise DependencyClosureError(
            "manifest contains artifacts unreachable from declared roots: "
            + ", ".join(unreachable)
        )
    return [artifact_id for artifact_id in artifact_order if artifact_id in reached]
