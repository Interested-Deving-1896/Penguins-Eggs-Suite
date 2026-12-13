import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_suite_config import validate_documents

def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))

class SuiteRegistryTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load("config/source-repositories.json")
        self.generation = load("config/generation-backends.json")
        self.feeds = load("config/distribution-feeds.json")

    def test_checked_in_registries_are_consistent(self):
        self.assertEqual(validate_documents(self.manifest, self.generation, self.feeds), [])

    def test_duplicate_source_id_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["sources"].append(copy.deepcopy(manifest["sources"][0]))
        self.assertTrue(any("duplicate source IDs" in e for e in validate_documents(manifest, self.generation, self.feeds)))

    def test_backend_pin_mismatch_is_rejected(self):
        generation = copy.deepcopy(self.generation)
        generation["backends"][0]["source_commit"] = "0" * 40
        self.assertTrue(any("source pin does not match" in e for e in validate_documents(self.manifest, generation, self.feeds)))

    def test_distribution_payload_copy_is_rejected(self):
        feeds = copy.deepcopy(self.feeds)
        feeds["policy"]["bulk_copy_artifacts"] = True
        self.assertTrue(any("must not be bulk-copied" in e for e in validate_documents(self.manifest, self.generation, feeds)))

    def test_global_default_is_rejected(self):
        generation = copy.deepcopy(self.generation)
        generation["default_backend"] = "next"
        self.assertTrue(any("must remain unset" in e for e in validate_documents(self.manifest, generation, self.feeds)))

    def test_feed_cannot_be_added_to_code_manifest(self):
        manifest = copy.deepcopy(self.manifest)
        feed = self.feeds["feeds"][0]
        manifest["sources"].append({"id": feed["id"], "url": feed["source_url"], "path": "distribution/feed", "commit_sha": feed["source_commit"], "license_evidence": {"review_status": "pending", "spdx_expression": "NOASSERTION", "evidence_url": feed["source_url"]}})
        self.assertTrue(any("must not appear as a code source" in e for e in validate_documents(manifest, self.generation, self.feeds)))

    def test_empty_ppa_key_cannot_be_marked_verified(self):
        feeds = copy.deepcopy(self.feeds)
        ppa = next(item for item in feeds["feeds"] if item["id"] == "ubuntu-ppa")
        ppa["key_file_evidence"][0]["verification_status"] = "verified"
        self.assertTrue(any("empty key file" in e for e in validate_documents(self.manifest, self.generation, feeds)))

if __name__ == "__main__":
    unittest.main()
