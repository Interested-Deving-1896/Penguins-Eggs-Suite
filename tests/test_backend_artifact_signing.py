import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_artifact_manifest import ManifestError
from backend_artifact_signing import (
    canonical_manifest_signing_digest,
    canonical_manifest_signing_payload,
)
from test_backend_artifact_manifest import valid_manifest


class ArtifactManifestSigningPayloadTests(unittest.TestCase):
    def test_payload_is_deterministic_across_object_key_order(self):
        manifest = valid_manifest()
        reordered = dict(reversed(list(manifest.items())))
        reordered["backend"] = dict(reversed(list(manifest["backend"].items())))
        self.assertEqual(
            canonical_manifest_signing_payload(manifest),
            canonical_manifest_signing_payload(reordered),
        )

    def test_signature_value_is_excluded_but_signer_metadata_is_bound(self):
        original = valid_manifest()
        changed_signature = copy.deepcopy(original)
        changed_signature["signature"]["value"] = "different-signature"
        self.assertEqual(
            canonical_manifest_signing_payload(original),
            canonical_manifest_signing_payload(changed_signature),
        )
        changed_signer = copy.deepcopy(original)
        changed_signer["signature"]["signer"] = "other-signer"
        self.assertNotEqual(
            canonical_manifest_signing_payload(original),
            canonical_manifest_signing_payload(changed_signer),
        )

    def test_manifest_content_changes_payload_and_digest(self):
        original = valid_manifest()
        changed = copy.deepcopy(original)
        changed["artifacts"][0]["sha256"] = "9" * 64
        self.assertNotEqual(
            canonical_manifest_signing_payload(original),
            canonical_manifest_signing_payload(changed),
        )
        self.assertNotEqual(
            canonical_manifest_signing_digest(original),
            canonical_manifest_signing_digest(changed),
        )

    def test_invalid_manifest_is_rejected_before_canonicalization(self):
        manifest = valid_manifest()
        manifest["signature"].pop("trust_root_reference")
        with self.assertRaises(ManifestError):
            canonical_manifest_signing_payload(manifest)

    def test_digest_is_sha256_of_exact_payload(self):
        manifest = valid_manifest()
        import hashlib
        payload = canonical_manifest_signing_payload(manifest)
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         canonical_manifest_signing_digest(manifest))


if __name__ == "__main__":
    unittest.main()
