# Source Repository Inventory

This inventory covers the seven requested projects. Five code repositories are pinned in config/source-repositories.json for eventual history-preserving source import. The two distribution repositories are registered separately in config/distribution-feeds.json because they are external artifact/feed systems, not application source trees.

| Source | Suite role | Integration treatment |
|---|---|---|
| [penguins-eggs-integrations](https://github.com/Interested-Deving-1896/penguins-eggs-integrations) | Core/CLI and integrations | History-preserving source import candidate; audit integration catalog and FSA coupling |
| [eggs-gui](https://github.com/Interested-Deving-1896/eggs-gui) | Multi-interface frontend | Preserve daemon, TUI, desktop and web capabilities; resolve package/repository identity and submodule state |
| [penguins-gui](https://github.com/Interested-Deving-1896/penguins-gui) | Native desktop frontend | Assimilate Fyne workflows without feature loss; license evidence is currently missing |
| [oa-tools](https://github.com/Interested-Deving-1896/oa-tools) | Next-generation product backend | Preserve source lineage and implement a Suite backend adapter |
| [penguins-eggs](https://github.com/Interested-Deving-1896/penguins-eggs) | Legacy product backend | Protect All-features history and retain an independently usable backend |
| [penguins-eggs-repo](https://github.com/Interested-Deving-1896/penguins-eggs-repo) | Native package distribution | External feed integration only; no package-payload or signing-material import |
| [penguins-eggs-ppa](https://github.com/Interested-Deving-1896/penguins-eggs-ppa) | Ubuntu PPA distribution | External APT/PPA feed integration only; no package-pool, generated-index or signing-material import |

## Import and distribution registries

- config/source-repositories.json follows the FSA monorepo-import manifest v1.0 and contains only the five application/code source candidates.
- config/distribution-feeds.json records the native package repository and Ubuntu PPA as external feeds with immutable source revisions and an explicit no-bulk-import policy.
- schema/distribution-feeds.schema.json validates the separate feed registry.
- The seven-project portfolio remains visible here; moving the feed repositories out of the source manifest does not remove them from Suite scope.

## Audit observations

- The destination's manually created initial commit remains on main; migration work is isolated on a feature branch.
- The next and legacy product generations are peer backends managed by the Suite, not source trees to merge into one another.
- The legacy source has 15 gitlinks (14 integration dependencies and one test fixture). The eggs-gui .gitmodules file declares 15 external repositories, but the recursive tree did not expose matching gitlink commits; reconcile this before import. See SOURCE-SUBMODULE-AUDIT.md.
- The eggs-gui root README describes a multi-interface GUI, but its root package metadata identifies @openos-project/eggs-ai and a GitLab eggs-ai repository. Resolve this repository/package identity discrepancy before defining import boundaries.
- The legacy root LICENSE offers MIT or GPL-2.0, while root package metadata says MIT only. This remains a licensing blocker.
- The native package repository contains an armored PGP public-key block whose fingerprint is not yet verified. The PPA's KEY.gpg is zero-byte and unusable at the pinned revision. Connect the feeds through verification/publishing services only after a valid key and fingerprint/rotation policy are established; do not import package payloads or signing material into application source.
- All five code sources and both feeds remain pending full provenance/license review. See LICENSE-REVIEW.md.

## Initial non-goals

- Deleting or archiving any source repository.
- Rewriting source histories or changing default branches.
- Replacing upstream pieroproietti repositories.
- Bulk-copying package binaries, signed metadata, public/private signing key material or generated artifacts.
- Declaring the two GUI projects merged before a capability-by-capability parity audit.


## Generation repository naming and lineage

The current source repository names remain immutable provenance identifiers in this migration plan. The intended downstream naming transition is separate from the Suite import:

| Current downstream source | Intended downstream name after the separately reviewed rename | Suite backend |
|---|---|---|
| Interested-Deving-1896/oa-tools (main) | Interested-Deving-1896/penguins-eggs | next |
| Interested-Deving-1896/penguins-eggs (all-features) | Interested-Deving-1896/penguins-eggs-legacy | legacy |

At this audit, oa-tools/main is pinned at 665afd89b7d77f2c8033654a0ff2a54ddf9005a0. The legacy all-features branch is pinned at 6dec057e70b5069e60e3d8330824e9040a773a75 and is protected. Its preservation ref preservation/all-features-pre-upstream-2026-11-23 was independently verified at 12f271aafb310522f5c7282993f5535739039e62. Keep both refs intact.

Do not perform either repository rename as part of the source import. Before a rename, audit clone URLs, package metadata, workflow permissions, badges, release links, submodule URLs, FSA registries and mirror-chain references. Do not delete/recreate repositories or rewrite Git history. Do not push to pieroproietti upstream repositories during this migration; upstream publication remains a later, separately reviewed phase after generation and All-features work is complete.
