import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_artifact_operation_binding import OperationBindingError, validate_operation_binding
from test_backend_artifact_manifest import valid_manifest


def valid_binding():
    manifest = valid_manifest()
    return {"schema_version": "1.0", "binding_id": "backend-diagnostics-v1",
            "backend": dict(manifest["backend"]), "target": dict(manifest["target"]),
            "operation": "diagnostics", "root_artifact_ids": ["runner"]}


class ArtifactOperationBindingTests(unittest.TestCase):
    def test_accepts_exact_backend_target_operation_and_roots(self):
        self.assertEqual(["runner", "runtime"], validate_operation_binding(valid_manifest(), valid_binding()))

    def test_rejects_backend_identity_substitution(self):
        for field, value in (("id", "other"), ("source_repository", "other/repo"), ("source_commit", "b" * 40)):
            binding = valid_binding(); binding["backend"][field] = value
            with self.subTest(field=field), self.assertRaises(OperationBindingError):
                validate_operation_binding(valid_manifest(), binding)

    def test_rejects_target_substitution(self):
        for field, value in (("os", "other-os"), ("architecture", "other-arch"), ("abi", "other-abi"), ("runtime_image_sha256", "f" * 64)):
            binding = valid_binding(); binding["target"][field] = value
            with self.subTest(field=field), self.assertRaises(OperationBindingError):
                validate_operation_binding(valid_manifest(), binding)

    def test_rejects_undeclared_or_disallowed_operation(self):
        binding = valid_binding(); binding["operation"] = "build"
        with self.assertRaises(OperationBindingError):
            validate_operation_binding(valid_manifest(), binding)
        manifest = valid_manifest(); manifest["operations"] = ["identity"]
        with self.assertRaises(OperationBindingError):
            validate_operation_binding(manifest, valid_binding())

    def test_rejects_missing_extra_or_malformed_fields(self):
        for change in ("missing", "extra", "backend"):
            binding = valid_binding()
            if change == "missing": del binding["root_artifact_ids"]
            elif change == "extra": binding["trust_me"] = True
            else: binding["backend"] = {"id": "x"}
            with self.subTest(change=change), self.assertRaises(OperationBindingError):
                validate_operation_binding(valid_manifest(), binding)

    def test_rejects_unreachable_root_closure(self):
        manifest = valid_manifest(); manifest["dependency_edges"] = []
        with self.assertRaises(OperationBindingError):
            validate_operation_binding(manifest, valid_binding())


if __name__ == "__main__":
    unittest.main()
