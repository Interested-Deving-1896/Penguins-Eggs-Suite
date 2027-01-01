# Offline artifact operation binding

Status: **exact identity/target/operation binding validator implemented; no policy authentication or execution authorization**.

A binding document associates one explicit operation with the exact backend ID, source repository and full immutable source commit; exact target OS, architecture, ABI and runtime-image SHA-256; one allowlisted operation (identity or diagnostics); and a non-empty explicit list of runtime root artifact IDs.

The validator requires exact equality between the binding backend and target objects and the corresponding manifest objects. It rejects unknown fields, incomplete identity, target substitution, undeclared operations and invalid roots. It then invokes the declared dependency-closure check and returns reachable artifact IDs in manifest order.

## Important limits

- The binding is caller-supplied data. It is not signed or authenticated.
- This layer does not decide who may create or approve a binding.
- Root reachability covers only dependencies already declared in the manifest; it cannot discover omitted dynamic or conditional dependencies.
- The validator does not verify artifact bytes, signatures, build provenance, trust roots, owner/mode metadata or VM isolation.
- No process is launched and no filesystem, network, package manager, provider or host mutation occurs.
- A valid binding is not an execution grant. Real backends remain disabled pending authenticated provenance, complete dependency evidence, immutable artifact storage, cryptographic verification under separately governed trust material, and independent acceptance of the required disposable VM.

Run focused tests with: python -m unittest discover -s tests -p 'test_backend_artifact_operation_binding.py' -v
