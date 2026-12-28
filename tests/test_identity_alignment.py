import unittest

from scripts.validate_identity_alignment import validate_identity_alignment


class IdentityAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.identity = {"repositories": [
            {"provider": "github", "host": "github.com", "identity": {"repository_id": 10}, "current_full_name": "Interested-Deving-1896/Penguins-Eggs-Suite", "role": "control-plane"},
            {"provider": "github", "host": "github.com", "identity": {"repository_id": 11}, "current_full_name": "Interested-Deving-1896/oa-tools", "role": "generation-backend", "generation": "next"},
            {"provider": "github", "host": "github.com", "identity": {"repository_id": 12}, "current_full_name": "Interested-Deving-1896/penguins-eggs", "role": "generation-backend", "generation": "legacy"},
            {"provider": "github", "host": "github.com", "identity": {"repository_id": 13}, "current_full_name": "Interested-Deving-1896/penguins-eggs-repo", "role": "distribution-feed"},
            {"provider": "github", "host": "github.com", "identity": {"repository_id": 14}, "current_full_name": "Interested-Deving-1896/penguins-eggs-ppa", "role": "distribution-feed"},
        ]}
        self.manifest = {"sources": [
            {"url": "https://github.com/Interested-Deving-1896/oa-tools", "commit_sha": "a" * 40, "path": "products/next"},
            {"url": "https://github.com/Interested-Deving-1896/penguins-eggs", "commit_sha": "b" * 40, "path": "products/legacy"},
        ]}
        self.generation = {"backends": [
            {"generation": "next", "source_repository": "Interested-Deving-1896/oa-tools", "source_commit": "a" * 40, "mount_path": "products/next"},
            {"generation": "legacy", "source_repository": "Interested-Deving-1896/penguins-eggs", "source_commit": "b" * 40, "mount_path": "products/legacy"},
        ]}
        self.feeds = {"feeds": [
            {"source_repository": "Interested-Deving-1896/penguins-eggs-repo"},
            {"source_repository": "Interested-Deving-1896/penguins-eggs-ppa"},
        ]}

    def test_aligned_registries_pass(self):
        self.assertEqual([], validate_identity_alignment(self.identity, self.manifest, self.generation, self.feeds))

    def test_name_does_not_override_wrong_generation(self):
        self.identity["repositories"][1]["generation"] = "legacy"
        self.assertTrue(any("role/generation mismatch" in item for item in validate_identity_alignment(self.identity, self.manifest, self.generation, self.feeds)))

    def test_feed_cannot_become_code_source(self):
        self.manifest["sources"].append({"url": "https://github.com/Interested-Deving-1896/penguins-eggs-repo", "commit_sha": "c" * 40, "path": "feed"})
        self.assertTrue(any("distribution feed must not appear" in item for item in validate_identity_alignment(self.identity, self.manifest, self.generation, self.feeds)))

    def test_duplicate_immutable_id_fails(self):
        self.identity["repositories"][2]["identity"]["repository_id"] = 11
        self.assertTrue(any("duplicate immutable identity" in item for item in validate_identity_alignment(self.identity, self.manifest, self.generation, self.feeds)))


if __name__ == "__main__":
    unittest.main()
