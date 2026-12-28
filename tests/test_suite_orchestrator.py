import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from backend_adapter_contract import ExecutionUnavailable
from operation_planner import create_operation_plan
REGISTRY_FOR_TESTS = load_registry(ROOT / "config" / "generation-backends.json")
from suite_orchestrator import (
    BackendIdentityMismatch,
    BackendUnavailable,
    OrchestrationError,
    PlanContractViolation,
    SuiteOrchestrator,
)


class FakeAdapter:
    """Deterministic in-memory adapter; never touches a real backend."""

    def __init__(self, backend, *, fail_plan=False, executable=False, wrong_identity=False):
        self.backend = deepcopy(backend)
        self.fail_plan = fail_plan
        self.executable = executable
        self.wrong_identity = wrong_identity
        self.calls = 0

    def describe(self):
        result = {
            "backend_id": self.backend["id"],
            "source_repository": self.backend["source_repository"],
            "source_revision": self.backend["source_commit"],
        }
        if self.wrong_identity:
            result["source_revision"] = "0" * 40
        return result

    def plan(self, *, operation_id, operation, parameters=None, environment_profile=None):
        self.calls += 1
        if self.fail_plan:
            raise RuntimeError("fake planning failure")
        plan = create_operation_plan(
            REGISTRY_FOR_TESTS,
            backend_id=self.backend["id"],
            operation_id=operation_id,
            operation=operation,
            parameters=parameters,
            environment_profile=environment_profile,
        )
        if self.executable:
            plan["execution_allowed"] = True
        return plan


class SuiteOrchestratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry(ROOT / "config" / "generation-backends.json")
        cls.backends = {item["id"]: item for item in cls.registry["backends"]}

    def orchestrator(self, factories):
        return SuiteOrchestrator(self.registry, factories)

    def test_explicit_selection_routes_only_to_requested_generation(self):
        calls = []
        next_adapter = FakeAdapter(self.backends["next"])
        legacy_adapter = FakeAdapter(self.backends["legacy"])
        orchestrator = self.orchestrator({
            "next": lambda: (calls.append("next") or next_adapter),
            "legacy": lambda: (calls.append("legacy") or legacy_adapter),
        })
        result = orchestrator.plan(
            backend_id="legacy", operation_id="test-1", operation="build"
        )
        self.assertEqual(["legacy"], calls)
        self.assertEqual("legacy", result["backend_id"])
        self.assertFalse(result["fallback_used"])
        self.assertEqual(0, next_adapter.calls)
        self.assertEqual(1, legacy_adapter.calls)

    def test_missing_selected_backend_fails_without_cross_generation_fallback(self):
        legacy_adapter = FakeAdapter(self.backends["legacy"])
        orchestrator = self.orchestrator({"legacy": lambda: legacy_adapter})
        with self.assertRaises(BackendUnavailable):
            orchestrator.plan(
                backend_id="next", operation_id="test-2", operation="build"
            )
        self.assertEqual(0, legacy_adapter.calls)

    def test_unknown_backend_fails_closed(self):
        orchestrator = self.orchestrator({})
        with self.assertRaises(OrchestrationError):
            orchestrator.describe("not-registered")

    def test_adapter_revision_must_match_registry_pin(self):
        adapter = FakeAdapter(self.backends["next"], wrong_identity=True)
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(BackendIdentityMismatch):
            orchestrator.describe("next")
        self.assertEqual(0, adapter.calls)

    def test_describe_returns_the_validated_snapshot_without_requery(self):
        class ChangingAdapter(FakeAdapter):
            def __init__(self, backend):
                super().__init__(backend)
                self.descriptions = 0

            def describe(self):
                self.descriptions += 1
                result = super().describe()
                if self.descriptions > 1:
                    result["source_revision"] = "0" * 40
                return result

        adapter = ChangingAdapter(self.backends["next"])
        result = self.orchestrator({"next": lambda: adapter}).describe("next")
        self.assertEqual(1, adapter.descriptions)
        self.assertEqual(result["source_revision"], result["adapter"]["source_revision"])

    def test_non_object_description_fails_closed(self):
        class InvalidAdapter(FakeAdapter):
            def describe(self):
                return None

        adapter = InvalidAdapter(self.backends["next"])
        with self.assertRaises(BackendIdentityMismatch):
            self.orchestrator({"next": lambda: adapter}).describe("next")

    def test_plan_is_bound_to_selected_backend_and_dry_run(self):
        adapter = FakeAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        result = orchestrator.plan(
            backend_id="next", operation_id="test-3", operation="adapt",
            parameters={"mode": "inspect"},
        )
        self.assertEqual(self.backends["next"]["source_commit"], result["source_revision"])
        self.assertTrue(result["plan"]["dry_run"])
        self.assertFalse(result["plan"]["execution_allowed"])
        self.assertFalse(result["fallback_used"])

    def test_plan_is_deterministic_for_identical_inputs(self):
        adapter = FakeAdapter(self.backends["legacy"])
        orchestrator = self.orchestrator({"legacy": lambda: adapter})
        args = dict(backend_id="legacy", operation_id="stable-1", operation="inspect",
                    parameters={"b": 2, "a": 1}, environment_profile="test")
        self.assertEqual(orchestrator.plan(**args), orchestrator.plan(**args))

    def test_planning_failure_propagates_without_fallback(self):
        adapter = FakeAdapter(self.backends["next"], fail_plan=True)
        legacy = FakeAdapter(self.backends["legacy"])
        orchestrator = self.orchestrator({
            "next": lambda: adapter, "legacy": lambda: legacy,
        })
        with self.assertRaises(OrchestrationError):
            orchestrator.plan(
                backend_id="next", operation_id="test-4", operation="build"
            )
        self.assertEqual(0, legacy.calls)

    def test_factory_failure_is_wrapped_without_cross_generation_fallback(self):
        legacy = FakeAdapter(self.backends["legacy"])

        def broken_factory():
            raise RuntimeError("fixture construction failure")

        orchestrator = self.orchestrator({
            "next": broken_factory,
            "legacy": lambda: legacy,
        })
        with self.assertRaises(OrchestrationError) as caught:
            orchestrator.describe("next")
        self.assertIn("adapter construction failed", str(caught.exception))
        self.assertEqual(0, legacy.calls)

    def test_description_failure_does_not_expose_adapter_exception_text(self):
        class FailingDescriptionAdapter(FakeAdapter):
            def describe(self):
                raise RuntimeError("secret-token-or-host-path")

        orchestrator = self.orchestrator({
            "next": lambda: FailingDescriptionAdapter(self.backends["next"])
        })
        with self.assertRaises(OrchestrationError) as caught:
            orchestrator.describe("next")
        self.assertIn("adapter description failed", str(caught.exception))
        self.assertNotIn("secret-token-or-host-path", str(caught.exception))

    def test_planning_failure_does_not_expose_adapter_exception_text(self):
        class FailingPlanAdapter(FakeAdapter):
            def plan(self, **kwargs):
                raise RuntimeError("secret-token-or-host-path")

        orchestrator = self.orchestrator({
            "next": lambda: FailingPlanAdapter(self.backends["next"])
        })
        with self.assertRaises(OrchestrationError) as caught:
            orchestrator.plan(
                backend_id="next", operation_id="test-redacted-error", operation="inspect"
            )
        self.assertIn("planning failed", str(caught.exception))
        self.assertNotIn("secret-token-or-host-path", str(caught.exception))

    def test_executable_adapter_plan_is_rejected(self):
        adapter = FakeAdapter(self.backends["next"], executable=True)
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-5", operation="build"
            )


    def test_invalid_request_is_rejected_before_adapter_factory_or_planning(self):
        adapter = FakeAdapter(self.backends["next"])
        factory_calls = []
        orchestrator = self.orchestrator({
            "next": lambda: (factory_calls.append("next") or adapter)
        })
        invalid_requests = [
            {"operation_id": "", "operation": "build", "parameters": {}},
            {"operation_id": "invalid-parameters", "operation": "build", "parameters": []},
            {"operation_id": "invalid-profile", "operation": "build",
             "parameters": {}, "environment_profile": "   "},
            {"operation_id": "invalid-operation", "operation": "Build", "parameters": {}},
            {"operation_id": "non-finite-number", "operation": "build",
             "parameters": {"value": float("nan")}},
        ]
        for request in invalid_requests:
            with self.subTest(request=request):
                with self.assertRaises(OrchestrationError):
                    orchestrator.plan(backend_id="next", **request)
        self.assertEqual([], factory_calls)
        self.assertEqual(0, adapter.calls)

    def test_plan_request_must_match_orchestration_request(self):
        class WrongRequestAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["operation"] = "different-operation"
                return result

        adapter = WrongRequestAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-request-binding", operation="build",
                parameters={"mode": "safe"}, environment_profile="isolated-test",
            )

    def test_execute_is_unconditionally_disabled(self):
        orchestrator = self.orchestrator({})
        with self.assertRaises(ExecutionUnavailable):
            orchestrator.execute({"dry_run": True})

    def test_caller_mutation_cannot_change_orchestration_registry(self):
        registry = deepcopy(self.registry)
        orchestrator = SuiteOrchestrator(
            registry, {"next": lambda: FakeAdapter(self.backends["next"])}
        )
        registry["backends"][0]["source_commit"] = "0" * 40
        result = orchestrator.describe("next")
        self.assertEqual(self.backends["next"]["source_commit"], result["source_revision"])


    def test_non_object_plan_fails_closed(self):
        class InvalidPlanAdapter(FakeAdapter):
            def plan(self, **kwargs):
                return None

        adapter = InvalidPlanAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-invalid-plan", operation="build"
            )

    def test_plan_identity_must_match_selected_registry_entry(self):
        class WrongPlanIdentityAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["source_revision"] = "0" * 40
                return result

        adapter = WrongPlanIdentityAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-wrong-plan-identity", operation="build"
            )


    def test_adapter_cannot_add_uncommitted_plan_fields(self):
        class ExtendedPlanAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["execution_command"] = "unreviewed-command"
                return result

        adapter = ExtendedPlanAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaisesRegex(PlanContractViolation, "fields do not match"):
            orchestrator.plan(
                backend_id="next", operation_id="test-extra-plan-field", operation="build"
            )

    def test_adapter_cannot_change_json_scalar_types_under_python_equality(self):
        class CoercedParameterAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["parameters"]["enabled"] = True
                return result

        adapter = CoercedParameterAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-strict-json-equality",
                operation="build", parameters={"enabled": 1},
            )

    def test_adapter_cannot_change_safety_metadata_json_scalar_types(self):
        class CoercedSafetyMetadataAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["review_required"] = 1
                return result

        adapter = CoercedSafetyMetadataAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-strict-safety-metadata",
                operation="build",
            )

    def test_adapter_cannot_replace_canonical_plan_digest(self):
        class TamperedDigestAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["plan_id"] = "sha256:" + "0" * 64
                return result

        adapter = TamperedDigestAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaisesRegex(PlanContractViolation, "digest or contract version"):
            orchestrator.plan(
                backend_id="next", operation_id="test-tampered-digest", operation="build"
            )

    def test_adapter_cannot_replace_contract_version(self):
        class TamperedVersionAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["contract_version"] = "v999"
                return result

        adapter = TamperedVersionAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaisesRegex(PlanContractViolation, "digest or contract version"):
            orchestrator.plan(
                backend_id="next", operation_id="test-tampered-version", operation="build"
            )

    def test_adapter_cannot_downgrade_safety_metadata(self):
        class UnsafeMetadataAdapter(FakeAdapter):
            def plan(self, **kwargs):
                result = super().plan(**kwargs)
                result["capability_status"] = "verified"
                result["review_required"] = False
                result["side_effects"] = "none"
                result["warnings"] = []
                return result

        adapter = UnsafeMetadataAdapter(self.backends["next"])
        orchestrator = self.orchestrator({"next": lambda: adapter})
        with self.assertRaises(PlanContractViolation):
            orchestrator.plan(
                backend_id="next", operation_id="test-safety-metadata", operation="build"
            )


if __name__ == "__main__":
    unittest.main()
