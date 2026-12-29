import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_evidence_provenance import ProvenanceError, verify_workflow_provenance


class BackendEvidenceProvenanceTests(unittest.TestCase):
    revision = "a" * 40
    repository = "example/oa-tools"
    run_id = 12345

    def setUp(self):
        self.registry = {
            "backends": [{
                "id": "next",
                "source_repository": self.repository,
                "source_ref": "main",
                "source_commit": self.revision,
            }]
        }
        self.envelope = {
            "schema_version": "1.0",
            "evidence_id": "fixture-001",
            "backend_id": "next",
            "source_repository": self.repository,
            "source_revision": self.revision,
            "scope": "ci-validation",
            "assessment": "unverified",
            "evidence": [{
                "kind": "test-report",
                "reference": "reports/report.txt",
                "sha256": "b" * 64,
                "source_revision": self.revision,
            }],
            "test_runs": [{
                "provider": "github-actions",
                "repository": self.repository,
                "run_id": self.run_id,
                "run_url": "https://github.com/{}/actions/runs/{}".format(
                    self.repository, self.run_id
                ),
                "head_sha": self.revision,
            }],
            "limitations": ["Synthetic API fixture; no backend execution."],
        }
        self.run = {
            "id": self.run_id,
            "repository": {"full_name": self.repository},
            "head_sha": self.revision,
            "head_branch": "main",
            "event": "push",
            "status": "completed",
            "conclusion": "success",
        }

    def _fetch(self, payload=None):
        response = copy.deepcopy(self.run if payload is None else payload)
        calls = []

        def fetch(repository, run_id, token):
            calls.append((repository, run_id, token))
            return response

        return fetch, calls

    def test_verifies_exact_successful_pinned_workflow_run(self):
        fetch, calls = self._fetch()
        result = verify_workflow_provenance(
            self.envelope, self.registry, "read-only-test-token", fetch
        )
        self.assertTrue(result["valid"])
        self.assertTrue(result["workflow_run_provenance_verified"])
        self.assertFalse(result["evidence_artifact_binding_verified"])
        self.assertFalse(result["provenance_authenticated"])
        self.assertFalse(result["reviewer_attestation_verified"])
        self.assertFalse(result["capability_promotion"])
        self.assertEqual("unverified", result["assessment"])
        self.assertEqual(1, len(result["verified_workflow_runs"]))
        self.assertEqual(
            [(self.repository, self.run_id, "read-only-test-token")], calls
        )

    def test_rejects_repository_mismatch(self):
        payload = copy.deepcopy(self.run)
        payload["repository"]["full_name"] = "other/repo"
        fetch, _ = self._fetch(payload)
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "token", fetch)

    def test_rejects_commit_mismatch(self):
        payload = copy.deepcopy(self.run)
        payload["head_sha"] = "c" * 40
        fetch, _ = self._fetch(payload)
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "token", fetch)

    def test_rejects_branch_mismatch(self):
        payload = copy.deepcopy(self.run)
        payload["head_branch"] = "untrusted-branch"
        fetch, _ = self._fetch(payload)
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "token", fetch)

    def test_rejects_pull_request_event(self):
        payload = copy.deepcopy(self.run)
        payload["event"] = "pull_request"
        fetch, _ = self._fetch(payload)
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "token", fetch)

    def test_rejects_unsuccessful_or_incomplete_runs(self):
        for field, value in (
            ("status", "in_progress"),
            ("conclusion", "failure"),
            ("conclusion", None),
        ):
            with self.subTest(field=field, value=value):
                payload = copy.deepcopy(self.run)
                payload[field] = value
                fetch, _ = self._fetch(payload)
                with self.assertRaises(ProvenanceError):
                    verify_workflow_provenance(
                        self.envelope, self.registry, "token", fetch
                    )

    def test_rejects_duplicate_run_ids(self):
        self.envelope["test_runs"].append(copy.deepcopy(self.envelope["test_runs"][0]))
        fetch, _ = self._fetch()
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "token", fetch)

    def test_rejects_invalid_run_reference(self):
        self.envelope["test_runs"][0]["run_id"] = True
        fetch, _ = self._fetch()
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "token", fetch)

    def test_requires_token(self):
        fetch, _ = self._fetch()
        with self.assertRaises(ProvenanceError):
            verify_workflow_provenance(self.envelope, self.registry, "", fetch)


if __name__ == "__main__":
    unittest.main()
