import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_adapter_contract import (
    AdapterError,
    AdapterOperationUnavailable,
    ExecutionUnavailable,
    MetadataOnlyBackendAdapter,
)
from backend_registry import load_registry
from capability_registry import load_capability_catalog


class MetadataOnlyAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry(ROOT / "config" / "generation-backends.json")
        cls.catalog = load_capability_catalog(
            ROOT / "config" / "backend-capabilities.json", cls.registry
        )

    def adapter(self, backend_id="next"):
        return MetadataOnlyBackendAdapter(self.registry, self.catalog, backend_id)

    def test_describe_reports_exact_pinned_backend_and_no_execution(self):
        result = self.adapter("next").describe()
        self.assertEqual("next", result["backend_id"])
        self.assertEqual("Interested-Deving-1896/oa-tools", result["source_repository"])
        self.assertEqual("665afd89b7d77f2c8033654a0ff2a54ddf9005a0", result["source_revision"])
        self.assertEqual("metadata-only", result["adapter_mode"])
        self.assertFalse(result["execution_available"])

    def test_both_generations_are_explicitly_selectable(self):
        self.assertEqual("next", self.adapter("next").describe()["backend_id"])
        self.assertEqual("legacy", self.adapter("legacy").describe()["backend_id"])

    def test_unknown_backend_fails_closed(self):
        with self.assertRaises(AdapterError):
            self.adapter("fallback")

    def test_capabilities_remain_unverified_and_execution_disabled(self):
        result = self.adapter("legacy").capabilities()
        self.assertEqual("legacy", result["backend_id"])
        self.assertEqual("unverified", result["inventory_status"])
        self.assertEqual([], result["capabilities"])
        self.assertFalse(result["execution_available"])

    def test_returned_capability_data_cannot_mutate_adapter_snapshot(self):
        adapter = self.adapter("legacy")
        first = adapter.capabilities()
        first["capabilities"].append({"id": "caller-injected"})
        second = adapter.capabilities()
        self.assertEqual([], second["capabilities"])

    def test_input_registry_and_catalog_mutation_cannot_change_validated_snapshot(self):
        registry = deepcopy(self.registry)
        catalog = deepcopy(self.catalog)
        adapter = MetadataOnlyBackendAdapter(registry, catalog, "next")
        expected = adapter.describe()
        registry["backends"][0]["display_name"] = "caller-mutated"
        catalog["backends"][0]["capabilities"].append({"id": "caller-injected"})
        self.assertEqual(expected, adapter.describe())
        self.assertEqual([], adapter.capabilities()["capabilities"])

    def test_environment_validation_never_claims_host_verified(self):
        result = self.adapter().validate_environment({"profile": "test"})
        self.assertEqual("unverified", result["status"])
        self.assertFalse(result["writes_performed"])
        self.assertEqual([], result["checks_performed"])
        with self.assertRaises(AdapterError):
            self.adapter().validate_environment([])

    def test_plan_is_dry_run_and_not_executable(self):
        plan = self.adapter().plan(
            operation_id="suite-test-001",
            operation="adapt",
            parameters={"display": "virtual"},
            environment_profile="test",
        )
        self.assertTrue(plan["dry_run"])
        self.assertFalse(plan["execution_allowed"])
        self.assertEqual("unverified", plan["capability_status"])

    def test_execution_always_fails_closed_even_with_authorization_payload(self):
        plan = self.adapter().plan(operation_id="suite-test-002", operation="adapt")
        with self.assertRaises(ExecutionUnavailable):
            self.adapter().execute(plan, {"authorization_ref": "test-only"})

    def test_cancel_and_events_are_unavailable_without_runtime_adapter(self):
        adapter = self.adapter()
        with self.assertRaises(AdapterOperationUnavailable):
            adapter.cancel("suite-test-003")
        with self.assertRaises(AdapterOperationUnavailable):
            adapter.events("suite-test-003")

    def test_health_does_not_claim_backend_connected(self):
        health = self.adapter().health()
        self.assertEqual("not-connected", health["status"])
        self.assertFalse(health["execution_available"])


if __name__ == "__main__":
    unittest.main()
