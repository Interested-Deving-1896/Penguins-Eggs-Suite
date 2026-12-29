# Backend evidence content verification

`scripts/backend_evidence_content.py` adds a local, read-only content-verification
step for evidence envelopes.

## Invocation

```sh
python scripts/backend_evidence_content.py \
  --registry config/generation-backends.json \
  --envelope path/to/evidence-envelope.json \
  --evidence-root path/to/evidence-root
```

Each evidence `reference` must be a POSIX relative path beneath the supplied
evidence root. The verifier opens the root and every path component without
following symlinks, accepts only regular files, enforces a 64 MiB per-file
limit, streams SHA-256 over the opened file descriptor, and checks file identity
and size before/after reading. The computed digest must equal the envelope's
lowercase SHA-256 and each evidence entry must bind to the exact immutable
backend revision in the Suite registry.

## Trust boundary

A successful result establishes only that the supplied local files existed under
the selected evidence root at verification time and their bytes matched the
declared digests and pinned revision metadata. It does **not** authenticate who
created the files, prove GitHub workflow provenance, verify a remote URL, attest
a reviewer, establish source checkout contents, or qualify a backend capability.
The result deliberately remains `assessment: unverified`; capability promotion
is always false.

The tool does not download remote evidence, invoke GitHub APIs, execute/import
either generation backend, run image generation, mutate hosts, or write to
production destinations. The evidence root and envelope are caller-selected
inputs and must be retained as part of any later provenance review.

## Tests

`tests/test_backend_evidence_content.py` uses synthetic temporary files to cover
matching bytes, digest mismatch, path traversal, absolute paths, symlinked files
and directories, symlinked roots, immutable revision mismatch, and attempted
assessment promotion. These fixtures do not constitute backend execution or
provenance acceptance.
