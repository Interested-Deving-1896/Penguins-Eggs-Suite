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
    def setUp(self):
        self.owner_map = {"root:root": (os.geteuid(), os.getegid())}

    def _tree(self, root: Path, manifest):
        for artifact, content in zip(manifest["artifacts"], (b"runner bytes", b"library bytes")):
            target = root / artifact["path"].lstrip("/")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            target.chmod(int(artifact["mode"]))
            artifact["size"] = len(content)
            artifact["sha256"] = hashlib.sha256(content).hexdigest()

    def _verify(self, manifest, root, **kwargs):
        return verify_artifact_bytes(
            manifest, str(root), owner_map=kwargs.get("owner_map", self.owner_map)
        )

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_verifies_bytes_mode_and_explicit_owner_mapping(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            result = self._verify(manifest, root)
        self.assertEqual(["runner", "runtime"], [item["id"] for item in result])
        self.assertEqual(manifest["artifacts"][0]["sha256"], result[0]["sha256"])
        self.assertEqual(0o555, result[0]["mode"])
        self.assertEqual(os.geteuid(), result[0]["uid"])
        self.assertEqual(os.getegid(), result[0]["gid"])

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_accepts_schema_integral_float_mode(self):
        manifest = valid_manifest()
        manifest["artifacts"][0]["mode"] = float(manifest["artifacts"][0]["mode"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            result = self._verify(manifest, root)
        self.assertEqual(0o555, result[0]["mode"])

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_digest_mismatch(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            manifest["artifacts"][0]["sha256"] = "0" * 64
            with self.assertRaises(ArtifactVerificationError):
                self._verify(manifest, root)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_size_mismatch(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            manifest["artifacts"][0]["size"] += 1
            with self.assertRaises(ArtifactVerificationError):
                self._verify(manifest, root)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_mode_mismatch(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            target = root / manifest["artifacts"][0]["path"].lstrip("/")
            target.chmod(0o444)
            with self.assertRaises(ArtifactVerificationError):
                self._verify(manifest, root)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_owner_mapping_mismatch(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            wrong = {"root:root": (os.geteuid() + 1, os.getegid())}
            with self.assertRaises(ArtifactVerificationError):
                self._verify(manifest, root, owner_map=wrong)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_requires_explicit_owner_mapping(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_bytes(manifest, str(root), owner_map={})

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
                self._verify(manifest, root)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "requires POSIX no-follow opens")
    def test_rejects_symlinked_parent_directory(self):
        manifest = valid_manifest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._tree(root, manifest)
            (root / "opt").rename(root / "opt-real")
            (root / "opt").symlink_to(root / "opt-real", target_is_directory=True)
            with self.assertRaises(ArtifactVerificationError):
                self._verify(manifest, root)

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
                self._verify(manifest, alias)


if __name__ == "__main__":
    unittest.main()
