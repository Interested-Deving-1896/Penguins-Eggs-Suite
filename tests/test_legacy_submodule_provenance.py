import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "config" / "legacy-submodule-provenance.json"


class LegacySubmoduleProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_snapshot_has_exactly_fifteen_legacy_gitlinks(self):
        deps = self.data["dependencies"]
        self.assertEqual(15, len(deps))
        self.assertEqual(15, len({item["path"] for item in deps}))
        self.assertEqual(15, len({item["repository_id"] for item in deps}))

    def test_all_pins_are_immutable_sha_objects_and_resolved(self):
        for item in self.data["dependencies"]:
            with self.subTest(path=item["path"]):
                self.assertRegex(item["commit"], re.compile(r"^[0-9a-f]{40}$"))
                self.assertTrue(item["commit_object_resolved"])
                self.assertEqual("unverified", item["branch_reachability"])

    def test_every_dependency_remains_blocked_pending_review(self):
        self.assertEqual("blocked", self.data["import_policy"]["default"])
        for item in self.data["dependencies"]:
            with self.subTest(path=item["path"]):
                self.assertEqual("pending", item["license_review"])
                self.assertEqual("blocked", item["import_status"])

    def test_missing_root_license_evidence_is_not_overridden_by_spdx_metadata(self):
        missing = {
            item["repository"].split("/", 1)[1]
            for item in self.data["dependencies"]
            if not item["root_license_file_present"]
        }
        self.assertEqual({
            "penguins-distrobuilder",
            "penguins-eggs-stage3",
            "penguins-immutable-framework",
            "penguins-over-the-air",
            "penguins-pivot",
        }, missing)

    def test_nested_distrobuilder_license_text_is_not_misclassified_as_root_license(self):
        item = next(
            dep for dep in self.data["dependencies"]
            if dep["repository"].endswith("/penguins-distrobuilder")
        )
        self.assertFalse(item["root_license_file_present"])
        self.assertIn("distrobuilder/COPYING (Apache-2.0 text)", item["license_notice_paths"])
        self.assertIn("menu/LICENSE (MIT; scope appears nested)", item["license_notice_paths"])
        self.assertEqual("pending", item["license_review"])

    def test_noassertion_repositories_remain_pending(self):
        noassertion = [
            item for item in self.data["dependencies"]
            if item["github_spdx_id"] == "NOASSERTION"
        ]
        self.assertEqual({"penguins-powerwash", "penguins-recovery"},
                         {item["repository"].split("/", 1)[1] for item in noassertion})
        self.assertTrue(all(item["license_review"] == "pending" for item in noassertion))

    def test_nested_ota_gitlink_fails_closed_without_parent_configuration(self):
        nested = self.data["nested_dependencies"]
        self.assertEqual(1, len(nested))
        self.assertFalse(nested[0]["parent_gitmodules_present"])
        self.assertIsNone(nested[0]["declared_url"])
        self.assertEqual("blocked", nested[0]["import_status"])


if __name__ == "__main__":
    unittest.main()
