import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from bdfs_artifact_contract import (\n    ArtifactRecordError,\n    validate_bdfs_artifact_record,\n    validate_bdfs_verifier_result,\n)


def fixture_record():
    return {
        "schema_version": "1.0.0",
        "artifact_id": "fixture-image-001",
        "kind": "iso",
        "path": "/srv/bdfs/artifacts/fixture.iso",
        "size_bytes": 1234,
        "sha256": "a" * 64,
        "read_only": True,
        "source": {
            "project": "oa-tools",
            "generation": "next",
            "revision": "665afd89b7d77f2c8033654a0ff2a54ddf9005a0",
            "backend_id": "next",
            "backend_revision": "665afd89b7d77f2c8033654a0ff2a54ddf9005a0",
        },
        "validation": {"state": "not-run", "evidence": []},
    }


class BDFSArtifactContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry(ROOT / "config" / "generation-backends.json")

    def test_valid_pinned_backend_record_remains_unverified(self):
        result = validate_bdfs_artifact_record(fixture_record(), self.registry)
        self.assertEqual("metadata-valid", result["result"])
        self.assertEqual("unverified", result["assessment"])
        self.assertFalse(result["byte_integrity_verified"])
        self.assertFalse(result["provenance_authenticated"])
        self.assertFalse(result["execution_allowed"])
        self.assertFalse(result["writes_performed"])

    def test_suite_generated_record_can_preserve_backend_provenance(self):
        record = fixture_record()
        record["source"].update({
            "project": "penguins-eggs-suite",
            "revision": "c" * 40,
        })
        result = validate_bdfs_artifact_record(record, self.registry)
        self.assertEqual("next", result["backend_id"])
        self.assertEqual("unverified", result["assessment"])

    def test_legacy_backend_pin_is_bound_to_registry(self):
        record = fixture_record()
        record["source"] = {
            "project": "penguins-eggs",
            "generation": "legacy",
            "revision": "6dec057e70b5069e60e3d8330824e9040a773a75",
            "backend_id": "legacy",
            "backend_revision": "6dec057e70b5069e60e3d8330824e9040a773a75",
        }
        self.assertEqual("legacy", validate_bdfs_artifact_record(record, self.registry)["backend_id"])

    def test_unknown_fields_fail_closed(self):
        record = fixture_record()
        record["trusted"] = True
        with self.assertRaisesRegex(ArtifactRecordError, "unknown"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_non_read_only_record_is_rejected(self):
        record = fixture_record()
        record["read_only"] = False
        with self.assertRaisesRegex(ArtifactRecordError, "read_only"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_stale_backend_revision_is_rejected(self):
        record = fixture_record()
        record["source"]["backend_revision"] = "b" * 40
        with self.assertRaisesRegex(ArtifactRecordError, "immutable pin"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_generation_mismatch_is_rejected(self):
        record = fixture_record()
        record["source"]["generation"] = "legacy"
        with self.assertRaisesRegex(ArtifactRecordError, "generation"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_source_project_mismatch_is_rejected(self):
        record = fixture_record()
        record["source"]["project"] = "penguins-eggs"
        with self.assertRaisesRegex(ArtifactRecordError, "source project"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_backend_source_requires_identity(self):
        record = fixture_record()
        record["source"].pop("backend_id")
        record["source"].pop("backend_revision")
        with self.assertRaisesRegex(ArtifactRecordError, "require explicit backend"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_backend_identity_fields_must_be_paired(self):
        record = fixture_record()
        record["source"].pop("backend_revision")
        with self.assertRaisesRegex(ArtifactRecordError, "supplied together"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_null_backend_identity_fields_are_rejected(self):
        record = fixture_record()
        record["source"]["backend_id"] = None
        record["source"]["backend_revision"] = None
        with self.assertRaises(ArtifactRecordError):
            validate_bdfs_artifact_record(record, self.registry)

    def test_wrong_typed_enum_fields_fail_closed(self):
        for field, value in (("kind", []),):
            record = fixture_record()
            record[field] = value
            with self.subTest(field=field), self.assertRaises(ArtifactRecordError):
                validate_bdfs_artifact_record(record, self.registry)
        record = fixture_record()
        record["source"]["project"] = []
        with self.assertRaises(ArtifactRecordError):
            validate_bdfs_artifact_record(record, self.registry)
        record = fixture_record()
        record["validation"]["state"] = []
        with self.assertRaises(ArtifactRecordError):
            validate_bdfs_artifact_record(record, self.registry)

    def test_path_must_be_normalized_absolute(self):
        for path in ("relative.iso", "/", "/srv/../etc/passwd", "/srv//image.iso"):
            record = fixture_record()
            record["path"] = path
            with self.subTest(path=path), self.assertRaises(ArtifactRecordError):
                validate_bdfs_artifact_record(record, self.registry)

    def test_boolean_is_not_a_valid_size(self):
        record = fixture_record()
        record["size_bytes"] = True
        with self.assertRaisesRegex(ArtifactRecordError, "non-negative integer"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_invalid_digest_is_rejected(self):
        record = fixture_record()
        record["sha256"] = "A" * 64
        with self.assertRaisesRegex(ArtifactRecordError, "lowercase"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_unrecognized_validation_state_is_rejected(self):
        record = fixture_record()
        record["validation"]["state"] = "trusted"
        with self.assertRaisesRegex(ArtifactRecordError, "validation.state"):
            validate_bdfs_artifact_record(record, self.registry)

    def test_validation_claim_does_not_upgrade_assessment(self):
        record = fixture_record()
        record["validation"] = {"state": "pass", "evidence": [{"check": "sha256", "result": "pass"}]}
        result = validate_bdfs_artifact_record(record, self.registry)
        self.assertEqual("unverified", result["assessment"])
        self.assertFalse(result["byte_integrity_verified"])

    def test_source_revision_for_backend_project_must_match_pin(self):
        record = fixture_record()
        record["source"]["revision"] = "b" * 40
        with self.assertRaisesRegex(ArtifactRecordError, "source revision"):
            validate_bdfs_artifact_record(record, self.registry)


    def verifier_result(self, record=None):
        record = record or fixture_record()
        return {
            "result": "verified",
            "artifact_id": record["artifact_id"],
            "path": record["path"],
            "size_bytes": record["size_bytes"],
            "sha256": record["sha256"],
            "read_only": True,
            "writes_performed": False,
        }

    def test_matching_verifier_result_is_consistent_but_untrusted(self):
        record = fixture_record()
        result = validate_bdfs_verifier_result(
            record, self.verifier_result(record), self.registry
        )
        self.assertEqual("claim-consistent", result["result"])
        self.assertEqual("unverified", result["assessment"])
        self.assertFalse(result["verifier_claim_authenticated"])
        self.assertFalse(result["byte_integrity_verified"])
        self.assertFalse(result["provenance_authenticated"])
        self.assertFalse(result["execution_allowed"])
        self.assertFalse(result["writes_performed"])

    def test_verifier_result_must_match_artifact_identity_and_bytes(self):
        for field, value in (
            ("artifact_id", "different-artifact"),
            ("path", "/srv/other.iso"),
            ("size_bytes", 1235),
            ("sha256", "b" * 64),
        ):
            record = fixture_record()
            result = self.verifier_result(record)
            result[field] = value
            with self.subTest(field=field), self.assertRaises(ArtifactRecordError):
                validate_bdfs_verifier_result(record, result, self.registry)

    def test_verifier_result_requires_exact_strict_fields(self):
        record = fixture_record()
        result = self.verifier_result(record)
        result["signature_valid"] = True
        with self.assertRaisesRegex(ArtifactRecordError, "strict result contract"):
            validate_bdfs_verifier_result(record, result, self.registry)

    def test_verifier_result_requires_read_only_no_write_claims(self):
        for field, value in (("read_only", False), ("writes_performed", True)):
            record = fixture_record()
            result = self.verifier_result(record)
            result[field] = value
            with self.subTest(field=field), self.assertRaises(ArtifactRecordError):
                validate_bdfs_verifier_result(record, result, self.registry)

    def test_verifier_result_must_explicitly_claim_verified(self):
        record = fixture_record()
        result = self.verifier_result(record)
        result["result"] = "rejected"
        with self.assertRaisesRegex(ArtifactRecordError, "result=verified"):
            validate_bdfs_verifier_result(record, result, self.registry)

    def test_verifier_result_boolean_size_is_rejected(self):
        record = fixture_record()
        result = self.verifier_result(record)
        result["size_bytes"] = True
        with self.assertRaisesRegex(ArtifactRecordError, "size_bytes"):
            validate_bdfs_verifier_result(record, result, self.registry)

    def test_input_is_not_mutated(self):
        record = fixture_record()
        original = deepcopy(record)
        validate_bdfs_artifact_record(record, self.registry)
        self.assertEqual(original, record)


if __name__ == "__main__":
    unittest.main()
