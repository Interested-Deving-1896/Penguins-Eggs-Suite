# Offline artifact-byte and metadata verification

Status: **implemented offline verifier; no manifest authentication or VM qualification**.

Run the focused tests:

```sh
python -m unittest discover -s tests -p 'test_backend_artifact_bytes.py' -v
```

The verifier first applies the strict structural manifest validator. It maps
each guest-absolute artifact path beneath a caller-supplied artifact root,
opens the root and each path component using POSIX descriptor-relative opens
with `O_NOFOLLOW`, and requires a regular file. It checks exact declared
size, POSIX permission/special-mode bits, caller-mapped UID/GID ownership,
and SHA-256 bytes. Reads use a fixed-size buffer; file identity and metadata
are checked before and after reading. It performs no writes and launches no
artifacts.

## Explicit ownership mapping

Manifest owner labels (for example, `root:root`) are not assumed to name
accounts on the verifier host. The caller must supply an explicit mapping
from each label to a numeric `(uid, gid)` tuple. This makes guest-to-host
ownership translation visible and reviewable rather than relying on implicit
name-service lookups. No ownership changes are attempted. A missing mapping
or mismatch fails closed.

## Security and scope limits

- This verifies the file's observed owner/group and mode at verification
  time; it does not verify ACLs, extended attributes, hard-link policy,
  mount provenance, or immutability.
- A sufficiently privileged concurrent actor can still mutate an artifact.
  Before/after metadata checks are not a proof of race freedom. The artifact
  store and its parent directories must be made immutable/read-only by a
  separately accepted isolation profile.
- Manifest signature and provenance fields remain unauthenticated metadata.
  This code does not choose or establish a trust root, verify signatures,
  establish build provenance, or prove dependency completeness.
- The caller supplies both the artifact root and owner mapping. No host paths
  or identity translations are inferred from the manifest.
- POSIX `O_NOFOLLOW`, `O_DIRECTORY`, and descriptor-relative open support
  are required. Unsupported platforms fail closed.
- This utility is not connected to the supervisor and cannot authorize or
  enable a backend. No real backend artifacts are being verified here.

This remains an offline verification component—not a substitute for the
verified disposable VM, immutable artifact store, cryptographic signature,
provenance, licensing, or operation-authorization gates.
