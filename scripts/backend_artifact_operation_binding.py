"""Bind artifact roots to one exact backend, source revision, target, and operation.

This is an offline policy consistency check. It does not authenticate policy
documents, discover dependencies, verify signatures, or authorize execution.
"""
from __future__ import annotations

from typing import Any

from backend_artifact_dependency_closure import DependencyClosureError, validate_dependency_closure
from backend_artifact_manifest import ManifestError, _nonempty_string, validate_manifest


class OperationBindingError(ManifestError):
    """Raised when an operation binding does not match its artifact manifest."""


def validate_operation_binding(manifest: Any, binding: Any) -> list[str]:
    """Validate exact identity/target/operation binding and its explicit roots."""
    if type(binding) is not dict:
        raise OperationBindingError("operation binding must be an object")
    expected = {"schema_version", "binding_id", "backend", "target", "operation", "root_artifact_ids"}
    unexpected, missing = set(binding) - expected, expected - set(binding)
    if unexpected or missing:
        details = []
        if missing:
            details.append("missing: " + ", ".join(sorted(missing)))
        if unexpected:
            details.append("unsupported: " + ", ".join(sorted(unexpected)))
        raise OperationBindingError("operation binding fields invalid (" + "; ".join(details) + ")")
    if binding["schema_version"] != "1.0":
        raise OperationBindingError("unsupported operation binding schema_version")
    _nonempty_string(binding["binding_id"], "binding_id")
    validate_manifest(manifest)

    backend = binding["backend"]
    if type(backend) is not dict or set(backend) != {"id", "source_repository", "source_commit"}:
        raise OperationBindingError("binding.backend must contain exactly id, source_repository, source_commit")
    if backend != manifest["backend"]:
        raise OperationBindingError("binding backend identity does not exactly match manifest backend")

    target = binding["target"]
    if type(target) is not dict or set(target) != {"os", "architecture", "abi", "runtime_image_sha256"}:
        raise OperationBindingError("binding.target must contain exactly os, architecture, abi, runtime_image_sha256")
    if target != manifest["target"]:
        raise OperationBindingError("binding target does not exactly match manifest target")

    operation = binding["operation"]
    if type(operation) is not str or operation not in {"identity", "diagnostics"}:
        raise OperationBindingError("binding.operation must be identity or diagnostics")
    if operation not in manifest["operations"]:
        raise OperationBindingError("binding operation is not declared by the manifest")
    try:
        return validate_dependency_closure(manifest, binding["root_artifact_ids"])
    except DependencyClosureError as exc:
        raise OperationBindingError(str(exc)) from exc
