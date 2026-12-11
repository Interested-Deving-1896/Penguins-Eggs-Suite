import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from capability_registry import (
    CapabilityError,
    get_backend_capabilities,
    load_capability_catalog,
    validate_capability_catalog,
)

REGISTRY = load_registry(ROOT / "config/generation-backends.json")
CATALOG = load_capability_catalog(ROOT / "config/backend-capabilities.json", REGISTRY)


class CapabilityRegistryTests(unittest.TestCase):
    def test_checked_in_catalog_marks_both_generations_unverified(self):
        for backend_id in ("next", "legacy"):
            result = get_backend_capabilities(CATALOG, backend_id)
            self.assertEqual(result["inventory_status"], "unverified")
            self.assertEqual(result["capabilities"], [])

    def test_empty_inventory_is_not_misreported_as_unsupported(self):
        result = get_backend_capabilities(CATALOG, "next")
        self.assertNotEqual(result["inventory_status"], "unsupported")

    def test_backend_selection_is_explicit(self):
        with self.assertRaisesRegex(CapabilityError, "backend_id is required"):
            get_backend_capabilities(CATALOG, "")
        with self.assertRaisesRegex(CapabilityError, "unknown backend_id"):
            get_backend_capabilities(CATALOG, "other")

    def test_source_pin_must_match_registered_backend(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["backends"][0]["source_revision"] = "f" * 40
        with self.assertRaisesRegex(CapabilityError, "does not match registry"):
            validate_capability_catalog(catalog, REGISTRY)

    def test_supported_claim_requires_revision_bound_evidence(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["backends"][0]["capabilities"] = [
            {"id": "image.build", "status": "supported", "evidence": []}
        ]
        with self.assertRaisesRegex(CapabilityError, "requires evidence"):
            validate_capability_catalog(catalog, REGISTRY)

    def test_evidence_must_match_exact_backend_revision(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["backends"][0]["capabilities"] = [{
            "id": "image.build",
            "status": "supported",
            "evidence": [{
                "kind": "test",
                "evidence_ref": "tests/test-image-build.py",
                "source_revision": "0" * 40
            }]
        }]
        with self.assertRaisesRegex(CapabilityError, "stale or mismatched"):
            validate_capability_catalog(catalog, REGISTRY)

    def test_valid_revision_bound_evidence_is_accepted(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["backends"][0]["capabilities"] = [{
            "id": "image.build",
            "status": "partial",
            "evidence": [{
                "kind": "test",
                "evidence_ref": "tests/test-image-build.py",
                "source_revision": REGISTRY["backends"][0]["source_commit"]
            }]
        }]
        validate_capability_catalog(catalog, REGISTRY)

    def test_duplicate_capability_ids_are_rejected(self):
        catalog = copy.deepcopy(CATALOG)
        descriptor = {
            "id": "image.build",
            "status": "unverified",
            "evidence": []
        }
        catalog["backends"][0]["capabilities"] = [descriptor, descriptor]
        with self.assertRaisesRegex(CapabilityError, "duplicate capability IDs"):
            validate_capability_catalog(catalog, REGISTRY)


if __name__ == "__main__":
    unittest.main()
