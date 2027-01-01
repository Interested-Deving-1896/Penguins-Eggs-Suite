# Offline declared artifact dependency-closure check

Status: **declared-graph reachability check implemented; dependency discovery
and completeness evidence remain unimplemented**.

`scripts/backend_artifact_dependency_closure.py` validates the manifest with
the strict structural validator, then requires the caller to supply the
explicit runtime root artifact IDs for the operation being qualified. It
traverses dependency edges (from requiring artifact to required artifact)
iteratively and rejects any declared artifact that cannot be reached from
those roots.

This catches orphaned manifest entries and ensures that every artifact
already listed in the manifest belongs to the declared root closure. It does
not prove that the manifest lists every dependency the program may load.

## Required upstream evidence still missing

A complete artifact closure still requires independently collected and
reviewed evidence for interpreters, dynamic loaders, shared libraries,
plugins, helpers, data/configuration, optional dependencies and conditional
load behavior. Static and dynamic dependency discovery must be reconciled;
unresolved or environment-dependent loads must fail closed. Root IDs must be
bound to the exact backend, operation, target ABI, and immutable source/build
identity by a later policy layer.

## Boundaries

- The caller supplies roots explicitly; no default executable or implicit
  backend selection is made.
- This utility performs no file reads, writes, process execution, network
  access, package resolution, or provider operations.
- A passing reachability check validates only the declared graph.
- It does not authenticate signatures or provenance, inspect binaries,
  discover omitted dependencies, establish an immutable store, qualify a
  disposable VM, or authorize backend execution.
