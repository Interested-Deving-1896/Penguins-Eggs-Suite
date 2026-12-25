import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from backend_registry import load_registry
from operation_planner import PlanningError, create_operation_plan

REGISTRY = load_registry(ROOT / "config/generation-backends.json")


class OperationPlannerTests(unittest.TestCase):
    def plan(self, **overrides):
        values = {
            "backend_id": "next",
            "operation_id": "test-op-001",
            "operation": "inspect.system",
            "parameters": {"profile": "minimal", "features": ["base", "gui"]},
            "environment_profile": "debian-13-amd64",
        }
        values.update(overrides)
        return create_operation_plan(REGISTRY, **values)

    def test_plan_is_explicitly_bound_to_selected_backend(self):
        plan = self.plan(backend_id="legacy")
        self.assertEqual(plan["backend_id"], "legacy")
        self.assertEqual(plan["source_repository"], "Interested-Deving-1896/penguins-eggs")

    def test_plan_is_deterministic_for_identical_inputs(self):
        self.assertEqual(self.plan()["plan_id"], self.plan()["plan_id"])

    def test_plan_identity_changes_when_parameters_change(self):
        first = self.plan()
        second = self.plan(parameters={"profile": "full"})
        self.assertNotEqual(first["plan_id"], second["plan_id"])

    def test_plan_is_never_executable(self):
        plan = self.plan()
        self.assertTrue(plan["dry_run"])
        self.assertFalse(plan["execution_allowed"])
        self.assertTrue(plan["review_required"])
        self.assertEqual(plan["capability_status"], "unverified")

    def test_missing_or_unknown_backend_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "backend_id is required"):
            self.plan(backend_id=None)
        with self.assertRaisesRegex(ValueError, "unknown backend_id"):
            self.plan(backend_id="other")

    def test_operation_and_operation_id_are_validated(self):
        with self.assertRaisesRegex(PlanningError, "operation must"):
            self.plan(operation="../run")
        with self.assertRaisesRegex(PlanningError, "operation_id must"):
            self.plan(operation_id="")

    def test_parameters_must_be_object_and_json_serializable(self):
        with self.assertRaisesRegex(PlanningError, "JSON object"):
            self.plan(parameters=["not", "an", "object"])
        with self.assertRaisesRegex(PlanningError, "finite JSON"):
            self.plan(parameters={"not_finite": float("nan")})

    def test_no_implicit_capability_or_side_effect_claims(self):
        plan = self.plan()
        self.assertEqual(plan["side_effects"], "not-assessed")
        self.assertIn("No adapter capability evidence", plan["warnings"][0])


    def test_plan_parameters_are_an_isolated_snapshot(self):
        parameters = {"nested": {"items": ["one", "two"]}}
        plan = self.plan(parameters=parameters)
        expected = copy.deepcopy(plan["parameters"])
        parameters["nested"]["items"].append("mutated")
        self.assertEqual(expected, plan["parameters"])
        self.assertEqual(
            plan["plan_id"],
            self.plan(parameters={"nested": {"items": ["one", "two"]}})["plan_id"],
        )

    def test_non_json_python_container_types_are_rejected(self):
        with self.assertRaisesRegex(PlanningError, "not a JSON type"):
            self.plan(parameters={"items": ("tuple", "is-not-json")})

    def test_non_string_object_keys_are_rejected(self):
        with self.assertRaisesRegex(PlanningError, "keys must be strings"):
            self.plan(parameters={"nested": {1: "coerced-by-json-is-not-allowed"}})

    def test_nested_non_finite_numbers_are_rejected(self):
        with self.assertRaisesRegex(PlanningError, "finite JSON numbers"):
            self.plan(parameters={"nested": [float("inf")]})

    def test_plan_id_matches_the_returned_parameter_snapshot(self):
        parameters = {"nested": {"value": 1}}
        plan = self.plan(parameters=parameters)
        parameters["nested"]["value"] = 2
        self.assertEqual(
            plan["plan_id"],
            self.plan(parameters={"nested": {"value": 1}})["plan_id"],
        )


if __name__ == "__main__":
    unittest.main()
