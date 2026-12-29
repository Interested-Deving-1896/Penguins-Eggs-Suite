# Backend executable and dependency closure manifest

Status: **contract specification only — no real backend artifact is approved**.

The supervisor's executable SHA-256 field pins one file at pre-launch time.
It does not pin an interpreter, dynamic loader, shared libraries, plugins,
configuration, data files, helper executables, or transitive dependencies.
A source commit and a binary digest are not a complete runtime identity.

## Manifest requirements

Each backend and each approved operation must have a separately reviewed,
immutable manifest. The manifest must be stored in a trusted, access-controlled
artifact location and authenticated by a trust mechanism established outside
the guest. A digest in an unsigned, mutable policy file is not an independent
trust anchor.

The manifest must identify:

- schema version and manifest ID;
- backend ID, source repository, full immutable source commit, and operation
  allowlist;
- target OS, architecture, ABI, kernel compatibility range, and runtime image
  digest;
- executable path, file type, mode, owner, SHA-256, and expected interpreter;
- interpreter and dynamic loader paths and SHA-256 values;
- every shared library, plugin, helper executable, runtime data file, and
  configuration input, each with canonical guest path, type, mode, owner,
  size, and SHA-256;
- dependency edges (parent artifact to required artifact), including optional
  dependencies and the conditions under which they load;
- build provenance, toolchain identity, build recipe digest, and source-to-
  artifact evidence;
- manifest signer identity, signature algorithm, signature, and trust-root
  reference;
- review status, reviewer evidence, and approval scope.

No wildcard paths, floating tags, unpinned package versions, implicit host
libraries, network-fetched dependencies, or unresolved dependency edges are
permitted for an approved probe.

## Verification and launch rules

1. Resolve the complete dependency graph before the VM is started. Reject
   missing, cyclic, ambiguous, dynamically discovered, or unpinned dependencies.
2. Verify manifest authenticity against a trust root configured outside the
   guest. The guest must not be able to replace the manifest or trust root.
3. Materialize artifacts into a read-only image or immutable artifact store.
   All executable and dependency parent directories must be non-writable by
   the guest process and remain so until the process exits.
4. Verify path, type, owner, mode, size, and digest for every listed artifact.
   Reject symlinks and path traversal unless a separately reviewed manifest
   rule defines the exact target and proves it remains within the immutable
   store.
5. Restrict loader and plugin search paths to the manifest closure. Remove
   ambient search paths and environment overrides; do not rely on the host
   loader cache or host filesystem.
6. Disable runtime package installation and all network retrieval. A missing
   dependency is a hard failure, not a reason to download or substitute one.
7. Record the manifest digest, verification report, VM image digest, and
   exact operation identity in the run evidence.
8. If any artifact changes, regenerate and re-review the manifest; never
   silently update a digest or auto-approve a newly built artifact.

## Limitations of the current supervisor

The current POSIX supervisor hashes an opened executable descriptor, compares
its inode/device to path metadata, and then launches by pathname. This leaves
a pathname replacement window between verification and exec. Read-only
executable storage and immutable parent directories reduce that exposure but
do not by themselves prove race-free descriptor execution. The VM profile
must be accepted independently, and any stronger descriptor-based launch
mechanism must be implemented and tested before treating the race as closed.

The current policy also has no dependency-closure manifest parser or verifier.
This document does not claim that such verification exists. Real backend
execution remains disabled.
