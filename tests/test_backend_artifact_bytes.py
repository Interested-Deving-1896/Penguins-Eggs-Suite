import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_artifact_bytes import ArtifactVerificationError, verify_artifact_bytes
from test_backend_artifact_manifest import valid_manifest


class ArtifactByteVerificationTests(unittest.TestCase):
    def _tree(self, root: Path, manifest):
        for artifact, content in zip(manifest["artifacts"], (b"runner bytes", b"library bytes")):
            target = root / artifact["path"].lstrip("/")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            artifact["size"] = len(content)
            artifact["sha256"] = hashlib.sha256(content).hexdigest()

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_verifies_all_declared_regular_file_bytes(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            result = verify_artifact_bytes(manifest, str(root))
        self.assertEqual(["runner", "runtime"], [item["id"] for item in result])
        self.assertEqual(manifest["artifacts"][0]["sha256"], result[0]["sha256"])

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_digest_mismatch(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            manifest["artifacts"][0]["sha256"] = "0" * 64
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_bytes(manifest, str(root))

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_size_mismatch(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            manifest["artifacts"][0]["size"] += 1
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_bytes(manifest, str(root))

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_symlinked_artifact(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            target = root / manifest["artifacts"][0]["path"].lstrip("/")
            target.unlink()
            target.symlink_to(root / "not-the-artifact")
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_bytes(manifest, str(root))

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_symlinked_parent_directory(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            (root / "opt").rename(root / "opt-real")
            (root / "opt").symlink_to(root / "opt-real", target_is_directory=True)
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_bytes(manifest, str(root))

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_symlinked_artifact_root(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            real_root = base / "real"
            real_root.mkdir()
            self._tree(real_root, manifest)
            alias = base / "alias"
            alias.symlink_to(real_root, target_is_directory=True)
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_bytes(manifest, str(alias))


if __name__ == "__main__":
    unittest.main()
