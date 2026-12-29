import copy
import hashlib
import io
import sys
import unittest
import zipfile
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_evidence_artifact_binding import (
    ArtifactBindingError,
    verify_evidence_artifact_bindings,
)


class BackendEvidenceArtifactBindingTests(unittest.TestCase):
    revision = "a" * 40
    repository = "example/oa-tools"
    run_id = 12345
    artifact_id = 67890
    payload = b"evidence report bytes\n"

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
                "sha256": hashlib.sha256(self.payload).hexdigest(),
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
            "limitations": ["Synthetic artifact fixture; no backend execution."],
        }
        self.manifest = {
            "schema_version": "1.0",
            "evidence_id": "fixture-001",
            "backend_id": "next",
            "source_repository": self.repository,
            "source_revision": self.revision,
            "bindings": [{
                "run_id": self.run_id,
                "artifact_id": self.artifact_id,
                "artifact_name": "ci-evidence",
                "archive_path": "reports/report.txt",
                "evidence_reference": "reports/report.txt",
                "evidence_sha256": hashlib.sha256(self.payload).hexdigest(),
            }],
        }
        self.archive = self._make_archive()
        self.artifacts = {
            "artifacts": [{
                "id": self.artifact_id,
                "name": "ci-evidence",
                "expired": False,
                "digest": "sha256:" + hashlib.sha256(self.archive).hexdigest(),
            }]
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

    def _make_archive(self, payload=None, symlink=False):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("reports/", b"")
            archive.writestr("reports/report.txt", self.payload if payload is None else payload)
            if symlink:
                link = zipfile.ZipInfo("reports/link")
                link.create_system = 3
                link.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(link, "report.txt")
        return output.getvalue()

    def _verify(self, artifacts=None, archive=None, run=None):
        run_payload = copy.deepcopy(self.run if run is None else run)
        artifact_payload = copy.deepcopy(self.artifacts if artifacts is None else artifacts)
        archive_payload = self.archive if archive is None else archive

        def fetch_run(repository, run_id, token):
            return run_payload

        def fetch_artifacts(repository, run_id, token):
            return artifact_payload

        def download_artifact(repository, artifact_id, token):
            return archive_payload

        return verify_evidence_artifact_bindings(
            self.envelope,
            self.registry,
            self.manifest,
            "read-only-test-token",
            fetch_run,
            fetch_artifacts,
            download_artifact,
        )

    def test_verifies_run_artifact_and_exact_evidence_file(self):
        result = self._verify()
        self.assertTrue(result["valid"])
        self.assertTrue(result["workflow_run_provenance_verified"])
        self.assertTrue(result["artifact_archive_digests_verified"])
        self.assertTrue(result["evidence_artifact_binding_verified"])
        self.assertTrue(result["provenance_authenticated"])
        self.assertFalse(result["reviewer_attestation_verified"])
        self.assertFalse(result["capability_promotion"])
        self.assertEqual("unverified", result["assessment"])
        self.assertEqual(hashlib.sha256(self.payload).hexdigest(),
                         result["verified_artifact_evidence"][0]["sha256"])

    def test_rejects_archive_digest_mismatch(self):
        artifacts = copy.deepcopy(self.artifacts)
        artifacts["artifacts"][0]["digest"] = "sha256:" + "0" * 64
        with self.assertRaises(ArtifactBindingError):
            self._verify(artifacts=artifacts)

    def test_rejects_evidence_file_digest_mismatch(self):
        archive = self._make_archive(payload=b"tampered bytes")
        artifacts = {
            "artifacts": [{
                "id": self.artifact_id,
                "name": "ci-evidence",
                "expired": False,
                "digest": "sha256:" + hashlib.sha256(archive).hexdigest(),
            }]
        }
        with self.assertRaises(ArtifactBindingError):
            self._verify(artifacts=artifacts, archive=archive)

    def test_rejects_expired_artifact(self):
        artifacts = copy.deepcopy(self.artifacts)
        artifacts["artifacts"][0]["expired"] = True
        with self.assertRaises(ArtifactBindingError):
            self._verify(artifacts=artifacts)

    def test_rejects_artifact_not_attached_to_run(self):
        artifacts = {"artifacts": []}
        with self.assertRaises(ArtifactBindingError):
            self._verify(artifacts=artifacts)

    def test_rejects_missing_evidence_binding(self):
        self.manifest["bindings"] = []
        with self.assertRaises(ArtifactBindingError):
            self._verify()

    def test_rejects_archive_path_traversal(self):
        self.manifest["bindings"][0]["archive_path"] = "../report.txt"
        with self.assertRaises(ArtifactBindingError):
            self._verify()

    def test_rejects_symlink_member_in_archive(self):
        archive = self._make_archive(symlink=True)
        artifacts = {
            "artifacts": [{
                "id": self.artifact_id,
                "name": "ci-evidence",
                "expired": False,
                "digest": "sha256:" + hashlib.sha256(archive).hexdigest(),
            }]
        }
        with self.assertRaises(ArtifactBindingError):
            self._verify(artifacts=artifacts, archive=archive)

    def test_rejects_manifest_identity_mismatch(self):
        self.manifest["source_revision"] = "b" * 40
        with self.assertRaises(ArtifactBindingError):
            self._verify()

    def test_rejects_workflow_run_commit_mismatch(self):
        run = copy.deepcopy(self.run)
        run["head_sha"] = "c" * 40
        with self.assertRaises(ArtifactBindingError):
            self._verify(run=run)

    def test_requires_token(self):
        with self.assertRaises(ArtifactBindingError):
            verify_evidence_artifact_bindings(
                self.envelope, self.registry, self.manifest, ""
            )


if __name__ == "__main__":
    unittest.main()
