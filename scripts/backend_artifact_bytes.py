"""Offline verification of manifest-declared artifact bytes.

This verifies regular-file bytes, sizes, and SHA-256 digests beneath an artifact
root. It does not authenticate the manifest, verify ownership/modes/provenance,
prove dependency completeness, or establish a race-free immutable store.
"""
from __future__ import annotations

import hashlib
import os
import stat
from typing import Any

from backend_artifact_manifest import ManifestError, validate_manifest

_CHUNK_SIZE = 1024 * 1024


class ArtifactVerificationError(ValueError):
    """Raised when an artifact cannot be safely opened or does not match."""


def _require_posix_safe_open() -> None:
    required = ("O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC")
    if os.name != "posix" or any(not hasattr(os, flag) for flag in required):
        raise ArtifactVerificationError(
            "artifact verification requires POSIX O_NOFOLLOW and O_DIRECTORY support"
        )
    if os.open not in os.supports_dir_fd:
        raise ArtifactVerificationError("platform does not support descriptor-relative open")


def _open_artifact(root_fd: int, guest_path: str) -> int:
    """Open a guest-absolute path beneath root without following symlinks."""
    parts = guest_path.lstrip("/").split("/")
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise ArtifactVerificationError("artifact path is not canonical")
    current_fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            next_fd = os.open(
                component,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=current_fd,
            )
            os.close(current_fd)
            current_fd = next_fd
        result_fd = os.open(
            parts[-1],
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | getattr(os, "O_NONBLOCK", 0),
            dir_fd=current_fd,
        )
        return result_fd
    finally:
        os.close(current_fd)


def _stable_file_identity(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev, info.st_ino, info.st_mode, info.st_size,
        info.st_mtime_ns, info.st_ctime_ns,
    )


def verify_artifact_bytes(manifest: Any, artifact_root: str) -> list[dict[str, Any]]:
    """Verify every declared artifact beneath artifact_root; perform no writes.

    Manifest paths such as /opt/backend/runner map to
    artifact_root/opt/backend/runner. Every path component is opened relative
    to a pinned directory descriptor with symlink following disabled.
    """
    try:
        validate_manifest(manifest)
    except ManifestError:
        raise
    _require_posix_safe_open()

    try:
        root_fd = os.open(
            artifact_root,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
        )
    except OSError as exc:
        raise ArtifactVerificationError("artifact root is not a safely openable directory") from exc

    verified: list[dict[str, Any]] = []
    try:
        for artifact in manifest["artifacts"]:
            path = artifact["path"]
            try:
                fd = _open_artifact(root_fd, path)
            except OSError as exc:
                raise ArtifactVerificationError(
                    f"artifact {artifact['id']} could not be opened without following symlinks"
                ) from exc
            try:
                before = os.fstat(fd)
                if not stat.S_ISREG(before.st_mode):
                    raise ArtifactVerificationError(
                        f"artifact {artifact['id']} is not a regular file"
                    )
                expected_size = artifact["size"]
                if before.st_size != expected_size:
                    raise ArtifactVerificationError(
                        f"artifact {artifact['id']} size mismatch: expected {expected_size}, got {before.st_size}"
                    )

                digest = hashlib.sha256()
                total = 0
                while True:
                    chunk = os.read(fd, _CHUNK_SIZE)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > expected_size:
                        raise ArtifactVerificationError(
                            f"artifact {artifact['id']} grew beyond its declared size"
                        )
                    digest.update(chunk)

                after = os.fstat(fd)
                if _stable_file_identity(before) != _stable_file_identity(after):
                    raise ArtifactVerificationError(
                        f"artifact {artifact['id']} changed while being read"
                    )
                actual_digest = digest.hexdigest()
                if total != expected_size:
                    raise ArtifactVerificationError(
                        f"artifact {artifact['id']} size changed while being read"
                    )
                if actual_digest != artifact["sha256"]:
                    raise ArtifactVerificationError(
                        f"artifact {artifact['id']} SHA-256 digest mismatch"
                    )
                verified.append({
                    "id": artifact["id"],
                    "path": path,
                    "size": total,
                    "sha256": actual_digest,
                })
            finally:
                os.close(fd)
    finally:
        os.close(root_fd)
    return verified
