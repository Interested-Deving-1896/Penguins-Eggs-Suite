import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_evidence_content import EvidenceContentError, verify_evidence_content


class BackendEvidenceContentTests(unittest.TestCase):
    revision = "a" * 40

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "evidence"
        self.root.mkdir()
        (self.root / "reports").mkdir()
        self.payload = b"fixture evidence bytes\n"
        (self.root / "reports" / "report.txt").write_bytes(self.payload)
        self.registry = {
            "backends": [{
                "id": "next",
                "source_repository": "example/oa-tools",
                "source_commit": self.revision,
            }]
        }
        self.envelope = {
            "schema_version": "1.0",
            "evidence_id": "fixture-001",
            "backend_id": "next",
            "source_repository": "example/oa-tools",
            "source_revision": self.revision,
            "scope": "fixture-test",
            "assessment": "unverified",
            "evidence": [{
                "kind": "test-report",
                "reference": "reports/report.txt",
                "sha256": hashlib.sha256(self.payload).hexdigest(),
                "source_revision": self.revision,
            }],
            "test_runs": [],
            "limitations": ["Synthetic fixture only; no backend execution."],
        }

    def test_verifies_bytes_and_keeps_capability_unverified(self):
        result = verify_evidence_content(self.envelope, self.registry, self.root)
        self.assertTrue(result["valid"])
        self.assertTrue(result["evidence_digests_recomputed"])
        self.assertTrue(result["evidence_references_verified"])
        self.assertFalse(result["provenance_authenticated"])
        self.assertFalse(result["capability_promotion"])
        self.assertEqual("unverified", result["assessment"])
        self.assertEqual(len(self.payload), result["verified_evidence_files"][0]["size_bytes"])

    def test_rejects_digest_mismatch(self):
        self.envelope["evidence"][0]["sha256"] = "0" * 64
        with self.assertRaises(EvidenceContentError):
            verify_evidence_content(self.envelope, self.registry, self.root)

    def test_rejects_path_traversal_and_absolute_paths(self):
        for reference in ("../outside", "/etc/passwd", "reports/../../outside", "reports/\x00bad"):
            with self.subTest(reference=reference):
                self.envelope["evidence"][0]["reference"] = reference
                with self.assertRaises(EvidenceContentError):
                    verify_evidence_content(self.envelope, self.registry, self.root)

    def test_rejects_symlinked_file(self):
        target = self.root / "reports" / "real.txt"
        target.write_bytes(self.payload)
        link = self.root / "reports" / "linked.txt"
        link.symlink_to(target)
        self.envelope["evidence"][0]["reference"] = "reports/linked.txt"
        with self.assertRaises(EvidenceContentError):
            verify_evidence_content(self.envelope, self.registry, self.root)

    def test_rejects_symlinked_directory_component(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "report.txt").write_bytes(self.payload)
        (self.root / "linked-dir").symlink_to(outside, target_is_directory=True)
        self.envelope["evidence"][0]["reference"] = "linked-dir/report.txt"
        with self.assertRaises(EvidenceContentError):
            verify_evidence_content(self.envelope, self.registry, self.root)

    def test_rejects_source_revision_mismatch(self):
        self.envelope["source_revision"] = "b" * 40
        with self.assertRaises(EvidenceContentError):
            verify_evidence_content(self.envelope, self.registry, self.root)

    def test_rejects_non_unverified_assessment(self):
        self.envelope["assessment"] = "supported"
        with self.assertRaises(EvidenceContentError):
            verify_evidence_content(self.envelope, self.registry, self.root)

    def test_rejects_symlinked_evidence_root(self):
        alias = Path(self.temp.name) / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(EvidenceContentError):
            verify_evidence_content(self.envelope, self.registry, alias)


if __name__ == "__main__":
    unittest.main()
