import copy
import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from backend_registry import RegistryError, load_registry, resolve_backend, validate_registry

REGISTRY = {
    "schema_version": "1.0",
    "contract_version": "v1",
    "selection_policy": "explicit",
    "default_backend": None,
    "backends": [
        {
            "id": "next", "generation": "next", "display_name": "Next",
            "source_repository": "org/next", "source_ref": "main",
            "source_commit": "a" * 40, "mount_path": "products/next",
            "independent_lifecycle": True,
        },
        {
            "id": "legacy", "generation": "legacy", "display_name": "Legacy",
            "source_repository": "org/legacy", "source_ref": "all-features",
            "source_commit": "b" * 40, "mount_path": "products/legacy",
            "independent_lifecycle": True,
        },
    ],
}


class BackendRegistryTests(unittest.TestCase):
    def test_checked_in_registry_resolves_both_generations(self):
        checked_in = load_registry(ROOT / "config/generation-backends.json")
        self.assertEqual(resolve_backend(checked_in, "next")["source_repository"], "Interested-Deving-1896/oa-tools")
        self.assertEqual(resolve_backend(checked_in, "legacy")["source_repository"], "Interested-Deving-1896/penguins-eggs")

    def test_explicit_backend_resolution(self):
        self.assertEqual(resolve_backend(REGISTRY, "next")["source_repository"], "org/next")
        self.assertEqual(resolve_backend(REGISTRY, "legacy")["source_repository"], "org/legacy")

    def test_missing_selection_never_uses_default_or_fallback(self):
        with self.assertRaisesRegex(RegistryError, "backend_id is required"):
            resolve_backend(REGISTRY, None)

    def test_unknown_backend_is_rejected(self):
        with self.assertRaisesRegex(RegistryError, "unknown backend_id"):
            resolve_backend(REGISTRY, "other")

    def test_duplicate_ids_are_rejected(self):
        registry = copy.deepcopy(REGISTRY)
        registry["backends"][1]["id"] = "next"
        with self.assertRaisesRegex(RegistryError, "unique"):
            validate_registry(registry)

    def test_invalid_or_mutable_revision_is_rejected(self):
        registry = copy.deepcopy(REGISTRY)
        registry["backends"][0]["source_commit"] = "main"
        with self.assertRaisesRegex(RegistryError, "immutable revision"):
            validate_registry(registry)

    def test_unsafe_mount_path_is_rejected(self):
        registry = copy.deepcopy(REGISTRY)
        registry["backends"][0]["mount_path"] = "../outside"
        with self.assertRaisesRegex(RegistryError, "unsafe"):
            validate_registry(registry)

    def test_default_backend_is_rejected_by_current_explicit_policy(self):
        registry = copy.deepcopy(REGISTRY)
        registry["default_backend"] = "next"
        with self.assertRaisesRegex(RegistryError, "must remain unset"):
            validate_registry(registry)

    def test_load_registry_from_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(REGISTRY), encoding="utf-8")
            self.assertEqual(load_registry(path)["contract_version"], "v1")


if __name__ == "__main__":
    unittest.main()
