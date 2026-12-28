"""Fail-closed orchestration over explicitly injected backend adapters.

Factories are supplied by the caller; this module never imports, discovers,
spawns, or connects to a generation backend. Plans remain dry-run proposals.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable, Protocol

from backend_registry import RegistryError, resolve_backend
from backend_adapter_contract import ExecutionUnavailable
from operation_planner import PlanningError, create_operation_plan


class OrchestrationError(RuntimeError):
    """Base error for Suite orchestration."""


class BackendUnavailable(OrchestrationError):
    """The explicitly selected backend has no registered adapter factory."""


class BackendIdentityMismatch(OrchestrationError):
    """An adapter does not identify the exact registered backend revision."""


class PlanContractViolation(OrchestrationError):
    """An adapter returned a plan that violates the metadata-only contract."""


class AdapterLike(Protocol):
    def describe(self) -> dict[str, Any]: ...
    def plan(
        self, *, operation_id: str, operation: str,
        parameters: dict[str, Any] | None = None,
        environment_profile: str | None = None,
    ) -> dict[str, Any]: ...


AdapterFactory = Callable[[], AdapterLike]


def _strict_json_equal(left: Any, right: Any) -> bool:
    """Compare JSON-shaped values without Python's bool/int equality coercion."""
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return left.keys() == right.keys() and all(
            _strict_json_equal(left[key], right[key]) for key in left
        )
    if type(left) is list:
        return len(left) == len(right) and all(
            _strict_json_equal(a, b) for a, b in zip(left, right)
        )
    return left == right


class SuiteOrchestrator:
    """Resolve one backend and create a dry-run plan through its injected adapter."""

    def __init__(
        self,
        registry: dict[str, Any],
        adapter_factories: dict[str, AdapterFactory],
    ) -> None:
        self._registry = deepcopy(registry)
        self._factories = dict(adapter_factories)

    def _adapter(self, backend_id: str) -> tuple[dict[str, Any], AdapterLike, dict[str, Any]]:
        try:
            backend = resolve_backend(self._registry, backend_id)
        except RegistryError as exc:
            raise OrchestrationError(str(exc)) from exc

        factory = self._factories.get(backend_id)
        if factory is None:
            raise BackendUnavailable(
                f"no adapter factory is registered for explicitly selected backend {backend_id!r}; fallback is disabled"
            )
        try:
            adapter = factory()
        except Exception as exc:
            raise OrchestrationError(
                f"adapter construction failed for explicitly selected backend {backend_id!r}"
            ) from exc
        if adapter is None:
            raise BackendUnavailable(f"adapter factory for {backend_id!r} returned no adapter")
        try:
            identity = adapter.describe()
        except Exception as exc:
            raise OrchestrationError(
                f"adapter description failed for explicitly selected backend {backend_id!r}"
            ) from exc

        if not isinstance(identity, dict):
            raise BackendIdentityMismatch("adapter description must be an object")
        identity = deepcopy(identity)
        expected = {
            "backend_id": backend["id"],
            "source_repository": backend["source_repository"],
            "source_revision": backend["source_commit"],
        }
        actual = {key: identity.get(key) for key in expected}
        if actual != expected:
            raise BackendIdentityMismatch(
                f"adapter identity does not match the pinned registry entry for {backend_id!r}"
            )
        return backend, adapter, identity

    def describe(self, backend_id: str) -> dict[str, Any]:
        backend, adapter, identity = self._adapter(backend_id)
        return {
            "selection_policy": "explicit",
            "backend_id": backend["id"],
            "source_repository": backend["source_repository"],
            "source_revision": backend["source_commit"],
            "adapter": identity,
            "fallback_permitted": False,
        }

    def plan(
        self,
        *,
        backend_id: str,
        operation_id: str,
        operation: str,
        parameters: dict[str, Any] | None = None,
        environment_profile: str | None = None,
    ) -> dict[str, Any]:
        # Validate the complete request before constructing or describing an
        # adapter. Factories are injected extension points and must not be
        # invoked for malformed requests, even if they are expected to be
        # side-effect-free.
        try:
            validated_request = create_operation_plan(
                self._registry,
                backend_id=backend_id,
                operation_id=operation_id,
                operation=operation,
                parameters=parameters,
                environment_profile=environment_profile,
            )
        except (PlanningError, RegistryError) as exc:
            raise OrchestrationError("invalid operation request") from exc

        backend, adapter, _identity = self._adapter(backend_id)
        try:
            plan = adapter.plan(
                operation_id=operation_id,
                operation=operation,
                parameters=deepcopy(parameters),
                environment_profile=environment_profile,
            )
        except Exception as exc:
            raise OrchestrationError(
                f"planning failed for explicitly selected backend {backend_id!r}"
            ) from exc
        if not isinstance(plan, dict):
            raise PlanContractViolation("adapter plan must be an object")
        required_plan_fields = {
            "contract_version", "backend_id", "source_repository", "source_revision",
            "operation_id", "operation", "parameters", "environment_profile", "plan_id",
            "status", "capability_status", "review_required", "dry_run",
            "execution_allowed", "side_effects", "warnings",
        }
        if plan.keys() != required_plan_fields:
            raise PlanContractViolation("adapter plan fields do not match the canonical plan envelope")
        requested_parameters = validated_request["parameters"]
        if (
            plan.get("backend_id") != backend["id"]
            or plan.get("source_repository") != backend["source_repository"]
            or plan.get("source_revision") != backend["source_commit"]
        ):
            raise PlanContractViolation("adapter plan identity does not match the selected registry entry")
        if (
            plan.get("operation_id") != operation_id
            or plan.get("operation") != operation
            or not _strict_json_equal(plan.get("parameters"), requested_parameters)
            or plan.get("environment_profile") != environment_profile
        ):
            raise PlanContractViolation("adapter plan request does not match the orchestration request")
        if (
            plan.get("contract_version") != validated_request.get("contract_version")
            or plan.get("plan_id") != validated_request.get("plan_id")
        ):
            raise PlanContractViolation(
                "adapter plan digest or contract version does not match the canonical planner"
            )
        required_contract_fields = (
            "status", "capability_status", "review_required", "side_effects", "warnings",
        )
        if any(
            not _strict_json_equal(plan.get(key), validated_request.get(key))
            for key in required_contract_fields
        ):
            raise PlanContractViolation("adapter plan safety metadata does not match the canonical planner")
        if plan.get("dry_run") is not True or plan.get("execution_allowed") is not False:
            raise PlanContractViolation("adapter plans must be dry-run and non-executable")
        return {
            "orchestrator_version": "v1",
            "selection_policy": "explicit",
            "backend_id": backend["id"],
            "source_repository": backend["source_repository"],
            "source_revision": backend["source_commit"],
            "fallback_used": False,
            "plan": deepcopy(plan),
        }

    def execute(self, *_: Any, **__: Any) -> dict[str, Any]:
        raise ExecutionUnavailable(
            "Suite orchestration is metadata-only; runtime execution is not implemented or authorized"
        )
