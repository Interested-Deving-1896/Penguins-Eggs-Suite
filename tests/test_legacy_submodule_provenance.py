import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "config" / "legacy-submodule-provenance.json"
LICENSE_EVIDENCE = ROOT / "config" / "legacy-submodule-root-license-evidence.json"


class LegacySubmoduleProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.license_evidence = json.loads(LICENSE_EVIDENCE.read_text(encoding="utf-8"))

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
                self.assertIn(item["branch_reachability"], {"reachable_from_current_default_branch", "not_reachable_from_current_default_branch"})


    def test_branch_reachability_snapshot_is_explicit_and_fail_closed(self):
        deps = self.data["dependencies"]
        reachable = [d for d in deps if d["branch_reachability"] == "reachable_from_current_default_branch"]
        not_reachable = [d for d in deps if d["branch_reachability"] == "not_reachable_from_current_default_branch"]
        self.assertEqual(9, len(reachable))
        self.assertEqual(6, len(not_reachable))
        unrelated = {d["repository"].split("/", 1)[1] for d in deps if d["default_branch_comparison"] == "unrelated"}
        self.assertEqual({"eggs-ai", "penguins-over-the-air"}, unrelated)
        diverged = {d["repository"].split("/", 1)[1] for d in deps if d["default_branch_comparison"] == "diverged"}
        self.assertEqual({
            "penguins-immutable-framework",
            "penguins-kernel-manager",
            "penguins-powerwash",
            "penguins-recovery",
        }, diverged)
        for item in deps:
            self.assertTrue(item["default_branch"])
            self.assertIn(item["default_branch_comparison"], {"identical", "behind", "diverged", "unrelated"})
            if item["default_branch_comparison"] in {"identical", "behind"}:
                self.assertEqual("reachable_from_current_default_branch", item["branch_reachability"])
            else:
                self.assertEqual("not_reachable_from_current_default_branch", item["branch_reachability"])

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


    def test_root_license_evidence_is_pinned_to_each_gitlink_commit(self):
        evidence = self.license_evidence
        records = evidence["repositories"]
        self.assertEqual(15, len(records))
        self.assertEqual(15, len({item["repository_id"] for item in records}))
        self.assertEqual("blocked", evidence["policy"]["import_status"])
        self.assertTrue(evidence["policy"]["root_license_presence_is_not_legal_clearance"])
        dependency_by_id = {item["repository_id"]: item for item in self.data["dependencies"]}
        for item in records:
            with self.subTest(repository=item["repository"]):
                dependency = dependency_by_id[item["repository_id"]]
                self.assertEqual(dependency["repository"], item["repository"])
                self.assertEqual(dependency["commit"], item["pinned_commit"])
                if item["root_license_path"] is None:
                    self.assertIsNone(item["root_license_blob_sha"])
                    self.assertEqual("not_found_at_root", item["observed_text"])
                    self.assertFalse(dependency["root_license_file_present"])
                else:
                    self.assertEqual("LICENSE", item["root_license_path"])
                    self.assertRegex(item["root_license_blob_sha"], re.compile(r"^[0-9a-f]{40}$"))
                    self.assertIn(item["observed_text"], {"Apache-2.0", "MIT", "GPL-3.0"})
                    self.assertTrue(dependency["root_license_file_present"])
                self.assertEqual("pending", dependency["license_review"])
                self.assertEqual("blocked", dependency["import_status"])


    def test_recursive_license_notice_inventory_is_complete_and_pinned(self):
        records = self.license_evidence["repositories"]
        self.assertEqual(15, len(records))
        for item in records:
            with self.subTest(repository=item["repository"]):
                self.assertFalse(item["recursive_tree_truncated"])
                candidates = item["license_notice_candidates"]
                paths = [entry["path"] for entry in candidates]
                self.assertEqual(len(paths), len(set(paths)))
                for entry in candidates:
                    self.assertRegex(entry["blob_sha"], re.compile(r"^[0-9a-f]{40}$"))
                    self.assertTrue(entry["observed_text"])
        by_name = {item["repository"].split("/", 1)[1]: item for item in records}
        self.assertEqual(
            {"distrobuilder/AUTHORS", "distrobuilder/COPYING", "menu/LICENSE"},
            {entry["path"] for entry in by_name["penguins-distrobuilder"]["license_notice_candidates"]},
        )
        self.assertEqual(
            {"LICENSE", "pkg/debian/copyright"},
            {entry["path"] for entry in by_name["penguins-kernel-manager"]["license_notice_candidates"]},
        )
        self.assertEqual(10, len(by_name["penguins-recovery"]["license_notice_candidates"]))
        for name in {"penguins-eggs-stage3", "penguins-immutable-framework",
                     "penguins-over-the-air", "penguins-pivot"}:
            self.assertEqual([], by_name[name]["license_notice_candidates"])


    def test_root_license_text_inspections_and_embedded_component_gaps_are_recorded(self):
        by_name = {
            item["repository"].split("/", 1)[1]: item
            for item in self.license_evidence["repositories"]
        }
        for name in {"eggs-ai", "os_release", "penguins-eggs-audit",
                     "penguins-eggs-integrations", "penguins-eggs-prefix"}:
            self.assertEqual(
                "text_inspected_at_exact_pinned_commit",
                by_name[name]["content_inspection_status"],
            )
            self.assertTrue(by_name[name]["license_notice_candidates"][0]["blob_sha"])
        self.assertIn("Eggs-AI Contributors", by_name["eggs-ai"]["content_inspection"])
        self.assertIn("myclaw", by_name["eggs-ai"]["content_inspection"])
        self.assertIn("unresolved", by_name["eggs-ai"]["content_inspection"])
        self.assertIn("Apache License 2.0", by_name["os_release"]["content_inspection"])
        self.assertIn("penguins-eggs-integrations", by_name["penguins-eggs-audit"]["content_inspection"])
        self.assertIn("author", by_name["penguins-eggs-audit"]["content_inspection"])
        self.assertIn("Interested-Deving-1896", by_name["penguins-eggs-prefix"]["content_inspection"])
        for dependency in self.data["dependencies"]:
            self.assertEqual("pending", dependency["license_review"])
            self.assertEqual("blocked", dependency["import_status"])

    def test_nested_license_text_inspections_are_recorded_without_clearing_import(self):
        by_name = {
            item["repository"].split("/", 1)[1]: item
            for item in self.license_evidence["repositories"]
        }
        for name in {"penguins-distrobuilder", "penguins-incus-platform",
                     "penguins-kernel-manager", "penguins-recovery"}:
            self.assertEqual(
                "text_inspected_at_exact_pinned_commit",
                by_name[name]["content_inspection_status"],
            )
        distrobuilder = {
            item["path"]: item
            for item in by_name["penguins-distrobuilder"]["license_notice_candidates"]
        }
        self.assertIn("Apache License 2.0", distrobuilder["distrobuilder/COPYING"]["content_inspection"])
        self.assertIn("Stuart Cardall, 2023", distrobuilder["menu/LICENSE"]["content_inspection"])
        incus = {
            item["path"]: item
            for item in by_name["penguins-incus-platform"]["license_notice_candidates"]
        }
        self.assertIn("GNU GPL version 3", incus["LICENSE"]["content_inspection"])
        kernel = {
            item["path"]: item
            for item in by_name["penguins-kernel-manager"]["license_notice_candidates"]
        }
        self.assertIn("lkm contributors", kernel["pkg/debian/copyright"]["content_inspection"])
        recovery = {
            item["path"]: item
            for item in by_name["penguins-recovery"]["license_notice_candidates"]
        }
        self.assertIn("European Union Public Licence v1.2", recovery["builders/uki/LICENSE"]["content_inspection"])
        self.assertIn("CC0 1.0", recovery["gui/base/LICENSES/CC0-1.0.txt"]["content_inspection"])
        self.assertIn("unresolved", recovery["gui/base/LICENSES/MIT.txt"]["content_inspection"])
        for dependency in self.data["dependencies"]:
            self.assertEqual("pending", dependency["license_review"])
            self.assertEqual("blocked", dependency["import_status"])


if __name__ == "__main__":
    unittest.main()
