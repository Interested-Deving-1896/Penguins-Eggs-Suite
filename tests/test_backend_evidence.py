import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from backend_evidence import EvidenceError, validate_evidence_envelope

REGISTRY = load_registry(ROOT / "config/generation-backends.json")
BACKEND = REGISTRY["backends"][0]


def envelope():
    return {
        "schema_version": "1.0",
        "evidence_id": "next-source-audit-001",
        "backend_id": BACKEND["id"],
        "source_repository": BACKEND["source_repository"],
        "source_revision": BACKEND["source_commit"],
        "scope": "source-audit",
        "assessment": "unverified",
        "evidence": [{
            "kind": "source-file",
            "reference": "src/README.md",
            "sha256": "a" * 64,
            "source_revision": BACKEND["source_commit"],
        }],
        "test_runs": [],
        "limitations": [
            "The reference and digest are caller-supplied and have not been fetched or recomputed.",
            "This envelope does not qualify a capability or authorize backend execution.",
        ],
    }


def test_run():
    return {
        "provider": "github-actions",
        "repository": BACKEND["source_repository"],
        "run_id": 123,
        "run_url": f"https://github.com/{BACKEND['source_repository']}/actions/runs/123",
        "head_sha": BACKEND["source_commit"],
    }


class BackendEvidenceTests(unittest.TestCase):
    def test_valid_envelope_remains_unverified_and_non_promoting(self):
        result = validate_evidence_envelope(envelope(), REGISTRY)
        self.assertTrue(result["valid"])
        self.assertEqual("unverified", result["assessment"])
        self.assertFalse(result["capability_promotion"])
        self.assertFalse(result["evidence_references_verified"])
        self.assertFalse(result["evidence_digests_recomputed"])
        self.assertFalse(result["reviewer_attestation_verified"])

    def test_source_repository_must_match_registered_backend(self):
        item = envelope()
        item["source_repository"] = "someone/else"
        with self.assertRaisesRegex(EvidenceError, "source_repository"):
            validate_evidence_envelope(item, REGISTRY)

    def test_source_revision_must_match_exact_registry_pin(self):
        item = envelope()
        item["source_revision"] = "0" * 40
        with self.assertRaisesRegex(EvidenceError, "source_revision"):
            validate_evidence_envelope(item, REGISTRY)

    def test_each_evidence_item_must_bind_to_exact_revision(self):
        item = envelope()
        item["evidence"][0]["source_revision"] = "0" * 40
        with self.assertRaisesRegex(EvidenceError, "exact backend revision"):
            validate_evidence_envelope(item, REGISTRY)

    def test_malformed_digest_is_rejected(self):
        item = envelope()
        item["evidence"][0]["sha256"] = "A" * 64
        with self.assertRaisesRegex(EvidenceError, "lowercase SHA-256"):
            validate_evidence_envelope(item, REGISTRY)

    def test_capability_state_cannot_be_promoted_by_envelope(self):
        item = envelope()
        item["assessment"] = "reviewed"
        with self.assertRaisesRegex(EvidenceError, "must remain unverified"):
            validate_evidence_envelope(item, REGISTRY)

    def test_unknown_fields_are_rejected(self):
        item = envelope()
        item["reviewed"] = True
        with self.assertRaisesRegex(EvidenceError, "unknown evidence envelope fields"):
            validate_evidence_envelope(item, REGISTRY)

    def test_test_run_must_match_source_repo_and_revision(self):
        item = envelope()
        run = test_run()
        run["head_sha"] = "0" * 40
        item["test_runs"] = [run]
        with self.assertRaisesRegex(EvidenceError, "head_sha"):
            validate_evidence_envelope(item, REGISTRY)

    def test_test_run_url_must_be_canonical_and_repository_bound(self):
        item = envelope()
        run = test_run()
        run["run_url"] = "https://github.com.attacker.invalid/owner/repo/actions/runs/123"
        item["test_runs"] = [run]
        with self.assertRaisesRegex(EvidenceError, "canonical GitHub Actions URL"):
            validate_evidence_envelope(item, REGISTRY)

    def test_test_run_url_rejects_whitespace_prefix(self):
        item = envelope()
        run = test_run()
        run["run_url"] = " " + run["run_url"]
        item["test_runs"] = [run]
        with self.assertRaisesRegex(EvidenceError, "exactly match the canonical"):
            validate_evidence_envelope(item, REGISTRY)

    def test_test_run_id_must_be_positive_integer_not_boolean(self):
        item = envelope()
        run = test_run()
        run["run_id"] = True
        item["test_runs"] = [run]
        with self.assertRaisesRegex(EvidenceError, "positive integer"):
            validate_evidence_envelope(item, REGISTRY)

    def test_canonical_test_run_reference_is_accepted(self):
        item = envelope()
        item["test_runs"] = [test_run()]
        result = validate_evidence_envelope(item, REGISTRY)
        self.assertTrue(result["valid"])

    def test_limitations_are_mandatory(self):
        item = envelope()
        item["limitations"] = []
        with self.assertRaisesRegex(EvidenceError, "limitations"):
            validate_evidence_envelope(item, REGISTRY)

    def test_envelope_cannot_claim_unregistered_backend(self):
        item = envelope()
        item["backend_id"] = "other"
        with self.assertRaisesRegex(EvidenceError, "unknown backend_id"):
            validate_evidence_envelope(item, REGISTRY)

    def test_input_is_not_mutated(self):
        item = envelope()
        original = copy.deepcopy(item)
        validate_evidence_envelope(item, REGISTRY)
        self.assertEqual(original, item)


if __name__ == "__main__":
    unittest.main()
