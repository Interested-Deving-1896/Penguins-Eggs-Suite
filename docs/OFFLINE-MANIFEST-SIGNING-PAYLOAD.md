# Canonical artifact-manifest signing payload

Status: **deterministic payload construction implemented; cryptographic
signature verification and trust-root governance remain unimplemented**.

`scripts/backend_artifact_signing.py` validates a manifest using the existing
strict structural validator, removes only `signature.value`, and serializes
the remaining object as deterministic UTF-8 JSON (sorted keys, compact
separators, no non-standard numeric constants). The signer, algorithm, and
trust-root reference remain inside the signed payload so that those metadata
cannot be substituted without changing the payload bytes.

The helper also exposes a SHA-256 digest of those exact bytes. This digest is
an identifier for the canonical payload; it is **not** a signature and does
not authenticate the manifest.

## Deliberate boundaries

- No cryptographic algorithm is selected or implemented here.
- No public key, certificate, trust root, signer identity, or key rotation
  policy is selected or trusted.
- The `trust_root_reference` field is covered as metadata only; it is not
  dereferenced.
- No network, filesystem, subprocess, or provider operations occur.
- A successful structural validation or canonicalization is not evidence that
  a signature is valid, that provenance is authentic, or that artifacts are
  complete or safe to execute.

The next cryptographic-verification layer must accept trust material through
an independently governed, caller-supplied interface and verify the exact
canonical payload bytes. It must fail closed on unknown signers, algorithms,
key status, revocation, and malformed signatures. Trust-root changes remain
a separate authorization decision.
