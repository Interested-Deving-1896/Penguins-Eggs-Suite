# Backend source qualification: initial static review

Scope: source inspection only. No backend commands were executed. This is not
a capability approval, runtime test, or authorization to operate on a host.
Both inventories remain unverified until independently reviewed.

## Pinned sources

- next: Interested-Deving-1896/oa-tools at 665afd89b7d77f2c8033654a0ff2a54ddf9005a0
- legacy: Interested-Deving-1896/penguins-eggs at 6dec057e70b5069e60e3d8330824e9040a773a75

## Observations (not capability declarations)

- next: [remaster command](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/remaster.go) declares a remaster command and references the engine and pilot packages. Its presence does not establish a successful build or boot.
- next: [ISO export command](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/export_iso.go) includes remote storage operations. Do not treat export as read-only or invoke it during discovery.
- legacy: [produce command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/produce.ts) declares image production and clone/encryption options. These are not evidence of verified support for a given environment.
- legacy: [ISO export command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/export/iso.ts) declares remote export and optional cleanup; these are mutating operations, not metadata discovery.

## Qualification remaining

For each proposed capability, trace the command to its implementation, record
supported distributions and architectures, dependencies, privilege requirements,
side effects and failure behavior, and obtain independent review against the
exact pinned revision. Record source evidence in the catalogue only after review.
Distinguish static evidence from runtime evidence; neither command presence nor
an example in a README proves successful execution. Empty inventory means
unknown, not unsupported. Requalify on every source revision change.

Keep the metadata-only adapter and execution-disabled boundary in force.
Real image creation, export, cleanup, restore and publishing require separately
approved environments and authorization. No automatic generation fallback.
