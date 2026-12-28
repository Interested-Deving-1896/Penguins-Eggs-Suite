"""Fail-closed metadata-only adapter surface for Suite backend discovery.

This module intentionally does not import, spawn, or connect to either generation.
It provides safe discovery and dry-run planning while runtime adapters are absent.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Protocol

from backend_registry import RegistryError, resolve_backend
from capability_registry import CapabilityError, get_backend_capabilities
from operation_planner import create_operation_plan


class AdapterError(RuntimeError):
    """Base error for backend adapter operations."""


class ExecutionUnavailable(AdapterError):
    """Raised when a runtime adapter has not been implemented and reviewed."""


class AdapterOperationUnavailable(AdapterError):
    """Raised when an adapter operation is outside the metadata-only surface."""


class BackendAdapter(Protocol):
    def describe(self) -> dict[str, Any]: ...
    def capabilities(self) -> dict[str, Any]: ...
    def validate_environment(self, context: dict[str, Any]) -> dict[str, Any]: ...
    def plan(
        self,
        *,
        operation_id: str,
        operation: str,
        parameters: dict[str, Any] | None = None,
        environment_profile: str | None = None,
    ) -> dict[str, Any]: ...
    def execute(self, plan: dict[str, Any], authorization: dict[str, Any] | None = None) -> dict[str, Any]: ...
    def cancel(self, operation_id: str) -> dict[str, Any]: ...
    def health(self) -> dict[str, Any]: ...
    def events(self, operation_id: str) -> list[dict[str, Any]]: ...


class MetadataOnlyBackendAdapter:
    """Expose pinned backend metadata and dry-run plans, never runtime execution."""

    def __init__(
        self,
        registry: dict[str, Any],
        capability_catalog: dict[str, Any],
        backend_id: str,
    ) -> None:
        # Take validated snapshots: callers must not be able to change the
        # adapter's identity or capability evidence after construction.
        self._registry = deepcopy(registry)
        self._capability_catalog = deepcopy(capability_catalog)
        try:
            self._backend = resolve_backend(self._registry, backend_id)
            self._capabilities = get_backend_capabilities(
                self._capability_catalog, backend_id
            )
        except (RegistryError, CapabilityError) as exc:
            raise AdapterError(str(exc)) from exc
        if self._capabilities["source_repository"] != self._backend["source_repository"]:
            raise AdapterError("capability catalogue source repository does not match backend registry")
        if self._capabilities["source_revision"] != self._backend["source_commit"]:
            raise AdapterError("capability catalogue source revision does not match backend registry")

    def describe(self) -> dict[str, Any]:
        return {
            "contract_version": self._registry["contract_version"],
            "backend_id": self._backend["id"],
            "generation": self._backend["generation"],
            "display_name": self._backend["display_name"],
            "source_repository": self._backend["source_repository"],
            "source_revision": self._backend["source_commit"],
            "adapter_mode": "metadata-only",
            "execution_available": False,
        }

    def capabilities(self) -> dict[str, Any]:
        return {
            **deepcopy(self._capabilities),
            "adapter_mode": "metadata-only",
            "execution_available": False,
        }

    def validate_environment(self, context: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(context, dict):
            raise AdapterError("environment context must be an object")
        return {
            "backend_id": self._backend["id"],
            "source_revision": self._backend["source_commit"],
            "status": "unverified",
            "checks_performed": [],
            "checks_not_performed": [
                "host operating system and architecture inspection",
                "privilege and dependency inspection",
                "backend binary/library discovery",
                "filesystem, mount and device inspection",
            ],
            "writes_performed": False,
            "reason": "metadata-only adapter; environment inspection is not implemented",
        }

    def plan(
        self,
        *,
        operation_id: str,
        operation: str,
        parameters: dict[str, Any] | None = None,
        environment_profile: str | None = None,
    ) -> dict[str, Any]:
        return create_operation_plan(
            self._registry,
            backend_id=self._backend["id"],
            operation_id=operation_id,
            operation=operation,
            parameters=parameters,
            environment_profile=environment_profile,
        )

    def execute(
        self,
        plan: dict[str, Any],
        authorization: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raise ExecutionUnavailable(
            "runtime execution is disabled: no generation-specific adapter is implemented and reviewed"
        )

    def cancel(self, operation_id: str) -> dict[str, Any]:
        raise AdapterOperationUnavailable("cancellation is unavailable without a runtime adapter")

    def health(self) -> dict[str, Any]:
        return {
            "backend_id": self._backend["id"],
            "status": "not-connected",
            "adapter_mode": "metadata-only",
            "execution_available": False,
            "diagnostics": [],
        }

    def events(self, operation_id: str) -> list[dict[str, Any]]:
        raise AdapterOperationUnavailable("operation events are unavailable without a runtime adapter")
