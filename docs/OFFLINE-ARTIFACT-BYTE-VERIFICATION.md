# Offline artifact-byte verification

Status: **implemented offline byte verifier; no manifest authentication or VM qualification**.

Run the focused tests:

```sh
python -m unittest discover -s tests -p 'test_backend_artifact_bytes.py' -v
```

The verifier first applies the existing structural manifest validator. It maps
each guest-absolute artifact path beneath a caller-supplied artifact root,
opens the root and each path component using POSIX descriptor-relative opens
with `O_NOFOLLOW`, requires a regular file, checks the declared size, streams
the bytes through SHA-256 with a fixed-size buffer, and checks file identity
and metadata before and after reading. It performs no writes and does not
launch artifacts.

## Security and scope limits

- The verifier checks bytes, size, regular-file type, and resistance to
  symlink traversal at open time. It does not verify declared owner or mode,
  ACLs, extended attributes, hard-link policy, mount provenance, or file
  immutability.
- A file can still be modified by a sufficiently privileged concurrent actor.
  Before/after metadata checks detect common changes but are not a proof of
  race freedom. The artifact store and its parent directories must be made
  immutable/read-only by a separately accepted isolation profile.
- The manifest's signature and provenance fields remain unauthenticated
  metadata. This code does not choose or establish a trust root, verify
  signatures, establish build provenance, or prove dependency completeness.
- The caller is responsible for supplying the correct artifact root and
  matching manifest. No host paths are inferred from the manifest.
- POSIX `O_NOFOLLOW`, `O_DIRECTORY`, and descriptor-relative open support
  are required. Unsupported platforms fail closed.
- This utility is not connected to the supervisor and cannot authorize or
  enable a backend. No real backend artifacts are being verified here.

This is a bounded-read, offline verification component—not a substitute for
the verified disposable VM, immutable artifact-store, cryptographic signature,
provenance, licensing, or operation-authorization gates.
