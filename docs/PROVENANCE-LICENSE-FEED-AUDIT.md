# Cross-repository provenance, licensing and feed audit

Audit date: 2026-12-10  
Method: read-only GitHub tree and file inspection at the immutable revisions listed below. No source files, package feeds, keys, repository settings or upstream repositories were changed.

## Revisions inspected

| Repository | Branch/tree revision |
|---|---|
| `oa-tools` | `665afd89b7d77f2c8033654a0ff2a54ddf9005a0` |
| `penguins-eggs` | `6dec057e70b5069e60e3d8330824e9040a773a75` |
| `penguins-eggs-integrations` | `7a3a35757c9c18ddd23465b13735cf55ac8431a2` |
| `eggs-gui` | `9115d7a71be0c0b3ac62c5b80abd3edb10481cfa` |
| `penguins-gui` | `795f5b18ee5b6db919c79a249e0f164f253e59d9` |
| `penguins-eggs-repo` | `4f570975a06d540a4947ea160fbe3161670dc09f` |
| `penguins-eggs-ppa` | `1d3e4063d66e7913ee8d42846154c90abaaec9a1` |

These are audit snapshots, not approval to import or release.

## License and package identity findings

1. `oa-tools` has a root MIT license.
2. The legacy `penguins-eggs` root LICENSE explicitly offers MIT or GPL-2.0, while its root `package.json` declares only `MIT`. This is a material metadata/license-expression discrepancy. Do not rewrite either declaration without the copyright holder's direction and a complete notice/dependency review.
3. `penguins-eggs-integrations` has a root MIT license and package metadata.
4. `eggs-gui` does have a root MIT LICENSE. Its root `package.json`, however, names the package `@openos-project/eggs-ai`, describes an AI agent, and points its repository/homepage/bugs metadata at a GitLab eggs-ai project. That conflicts with the repository's `eggs-gui` identity and GUI-oriented repository documentation. Resolve whether this is a misplaced package manifest, a repo naming error, or an intentional co-location before import.
5. `penguins-gui` has no root `LICENSE` or `COPYING` entry in the inspected complete recursive tree. Do not import or redistribute its source until provenance and licensing are supplied and reviewed.

## Git submodule provenance

### Legacy `penguins-eggs`

The root `.gitmodules` declares 15 submodules. The recursive Git tree at the pinned revision contains 15 corresponding mode-160000 gitlinks, including:
- `integrations/eggs-ai` → `b51a9d2270783b79fb6febdb1c60ddec6213cf39`
- `integrations/eggs-gui` → `aa1888d9e5e4be83fbe434757cf5b7c6f6700cfd`
- `integrations/penguins-eggs-integrations` → `38a91ce6859098a913660388f0b931378029d497`
- `test/fixtures/os_release` → `8ddecbe7965ec069e439b81e9c9db849e0b579c1`

The other gitlinks and URLs remain part of the source audit. Each must be checked for repository identity, availability, license, recursive submodules, and whether the pinned commit is reachable before history-preserving import. A gitlink proves the recorded object ID, not that the target is currently accessible or legally importable.

### `eggs-gui`

Its root `.gitmodules` declares 15 integrations (including GitLab-hosted and upstream GitHub projects), but the inspected recursive tree contains no mode-160000 gitlink entries. Treat the declarations as unresolved dependency intent, not pinned provenance. Determine whether the submodule directories are absent, uninitialized, or represented by another mechanism before any import.

## Distribution feeds (external artifacts only)

- `penguins-eggs-repo` contains a non-empty armored public key at `KEY.asc` (3171 bytes) and an APT `InRelease` file. Presence is not verification: fingerprint, expiry/revocation status, signature validity, key ownership and package-to-index hashes must be independently checked before trusting the feed.
- `penguins-eggs-ppa` has a zero-byte `KEY.gpg` at the inspected revision. Its `InRelease` contains a detached clear-signature block, but the feed repository's published key file is empty. The key must not be marked verified or used for client trust on this evidence. The fact that another repository contains an armored key is not proof that it is the correct PPA key.
- Feed repositories remain outside the monorepo source import manifest. Do not import package payloads, generated indexes or signing material into the source tree.

## Safe next steps

1. Obtain copyright-holder clarification for the legacy dual-license versus MIT package metadata.
2. Obtain licensing/provenance evidence for `penguins-gui`.
3. Reconcile the `eggs-gui` repository/package identity and resolve all declared dependencies to actual pinned commits.
4. Audit every legacy gitlink target and commit, including transitive submodules and notices.
5. Independently verify feed key fingerprints, validity, signatures and package hashes; repair the PPA key publication only through its separately authorized feed-maintenance process.
6. Only after those gates, run the pinned FSA preflight and design history-preserving imports plus explicit runtime adapters.

No licenses were changed, keys imported or trusted, packages downloaded or installed, source histories imported, or repository names/refs modified.


## Legacy submodule target resolution follow-up (2026-12-11)

The 15 legacy gitlinks were resolved against GitHub repository metadata and exact commit endpoints. This establishes that each target repository and pinned commit object is currently addressable through the GitHub API; it does **not** establish that the commit is reachable from a protected branch, that all historical objects are complete, or that the code is legally cleared for import.

| Legacy path | Target repository ID | Pinned commit | GitHub license metadata | Root LICENSE/COPYING at pinned tree |
|---|---:|---|---|---|
| `test/fixtures/os_release` | 1027403878 | `8ddecbe7965ec069e439b81e9c9db849e0b579c1` | Apache-2.0 | LICENSE present |
| `integrations/eggs-ai` | 1167999281 | `b51a9d2270783b79fb6febdb1c60ddec6213cf39` | MIT | LICENSE present |
| `integrations/eggs-gui` | 1167034536 | `aa1888d9e5e4be83fbe434757cf5b7c6f6700cfd` | MIT | LICENSE present |
| `integrations/penguins-distrobuilder` | 1200148898 | `6d297ea0563b9cceeff77bdefc3eb81d960f073c` | GPL-3.0 | no root LICENSE/COPYING found |
| `integrations/penguins-eggs-audit` | 1193064558 | `eda8e8fb4e00ed902fc5bff26dffa76303185e7b` | MIT | LICENSE present |
| `integrations/penguins-eggs-integrations` | 1169663441 | `38a91ce6859098a913660388f0b931378029d497` | MIT | LICENSE present |
| `integrations/penguins-eggs-prefix` | 1252460445 | `ffbefd5e122952fe5df61eede62e7d3c33d56d65` | MIT | LICENSE present |
| `integrations/penguins-eggs-stage3` | 1251978870 | `7462cc81a066d0797c9110423a83d33904a64aba` | GPL-3.0 | no root LICENSE/COPYING found |
| `integrations/penguins-immutable-framework` | 1196660640 | `716bd33f7d88d554a2b511e045762d2d1dc662c8` | GPL-3.0 | no root LICENSE/COPYING found |
| `integrations/penguins-incus-platform` | 1200957214 | `bdffaed456f4d2733f40d2d457949afe3eabedfc` | GPL-3.0 | LICENSE present |
| `integrations/penguins-kernel-manager` | 1196660618 | `58619c555129a7b170dd51c260623f1f1b745082` | GPL-3.0 | LICENSE present |
| `integrations/penguins-over-the-air` | 1251945555 | `a83055d5773b3762058714ea9a6979293cf434bf` | GPL-3.0 | no root LICENSE/COPYING found |
| `integrations/penguins-pivot` | 1252585574 | `7c76689c48d3849d925a0e6a9416838984e3fd3c` | GPL-3.0 | no root LICENSE/COPYING found |
| `integrations/penguins-powerwash` | 1196660629 | `0d6e638ae480b0aaa506797af4e0a29d4400e8a4` | NOASSERTION | LICENSE present |
| `integrations/penguins-recovery` | 1166696311 | `4c61520a5fb593e8e5c69adfb789849f51bb7fff` | NOASSERTION | LICENSE present |

All 15 exact commit objects returned successfully from their respective repository commit endpoints. Recursive trees were complete (not truncated) for the inspected pins. Fourteen target trees have no nested gitlinks; `penguins-over-the-air` contains one additional gitlink, `linux-over-the-air` at `456b54eb0778da0cb24e0f13f2c5e37a34338ec6`. That nested repository has ID 1251910257 and GitHub license metadata GPL-3.0; its commit object is addressable. However, the parent `penguins-over-the-air` pin has no `.gitmodules` file at that revision, so the nested gitlink's declared URL/configuration is unresolved. This is a dependency-integrity blocker.

Important qualifications:
- GitHub's repository `license.spdx_id` is metadata, not a substitute for reviewing the complete license text, copyright notices, file-level headers, third-party notices, or dependency licenses.
- Five target trees lack a root LICENSE/COPYING file (`penguins-distrobuilder`, `penguins-eggs-stage3`, `penguins-immutable-framework`, `penguins-over-the-air`, and `penguins-pivot`), despite SPDX metadata being present. Treat those as unresolved until authoritative license text/provenance is located.
- `penguins-powerwash` and `penguins-recovery` have root LICENSE files but GitHub reports NOASSERTION; inspect the actual license texts and notices before determining terms.
- Commit-object availability is not proof of branch reachability or importability. A comparison against the current default branch did not establish a common ancestor for at least one independently initialized target, so no blanket ancestry claim is made.
- No submodule was initialized, copied, rewritten, or imported. No target repository was modified.

The immediate next gate is a file-level license/notice and transitive dependency review for all 15 repositories, with particular attention to the five missing root license files, the two NOASSERTION repositories, and the unresolved nested OTA gitlink configuration. Keep all 15 dependencies blocked from automated source import until those reviews are complete.


## Upstream GUI license and unpinned integration follow-up (2026-12-11)

A comparison against the upstream `pieroproietti/penguins-gui` repository confirms that the missing-license condition is not limited to the Interested-Deving fork: the upstream repository also has no root LICENSE/COPYING entry and GitHub reports no detected license metadata. The fork and upstream recursive trees both contain 91 entries and no root license file. This does not prove that no license terms exist elsewhere, but there is no repository-level license evidence suitable for clearing redistribution. Keep `penguins-gui` blocked from source import pending copyright-holder documentation.

The `eggs-gui` tree contains ordinary tracked files under several `integrations/` directories, but no mode-160000 entries at the audited revision. Its 15 `.gitmodules` declarations therefore do not pin the content present in those directories. The files are part of the repository tree as ordinary blobs/trees, not independently pinned submodule commits. Their provenance, origin revisions, licenses and notices must be established from file-level history and metadata; do not assume the .gitmodules URLs describe the actual bytes currently committed in those paths. No directories were deleted, replaced, or initialized.


### Nested license-file scope follow-up (2026-12-11)

A deeper path-level scan refined the `penguins-distrobuilder` finding: while it has no root LICENSE/COPYING, the pinned tree contains `distrobuilder/COPYING` with Apache License 2.0 text and `menu/LICENSE` with MIT text (copyright notice names Stuart Cardall). GitHub repository metadata reports GPL-3.0. These nested texts may cover different components; their presence does not establish the license of the whole repository or resolve the metadata discrepancy. Preserve both notices and obtain component-level provenance/coverage clarification before import. The other four root-license-missing targets (`penguins-eggs-stage3`, `penguins-immutable-framework`, `penguins-over-the-air`, `penguins-pivot`) have no LICENSE/LICENCE/COPYING/NOTICE/COPYRIGHT files anywhere in their complete inspected recursive trees. The machine-readable provenance manifest now records nested notice paths separately from root-license presence.


## Current default-branch reachability and license-text verification (2026-12-12)

The 15 parent gitlink commits were compared with each target repository's current default branch using GitHub's commit-comparison API. Results are a point-in-time snapshot; branch tips can move.

- **9/15 pins are reachable from their current default branch** (one identical, eight behind).
- **4/15 pins are on diverged histories**: `penguins-immutable-framework` (default branch 4 commits ahead and 155 behind the pin), `penguins-kernel-manager` (134 ahead, 160 behind), `penguins-powerwash` (130 ahead, 143 behind), and `penguins-recovery` (139 ahead, 218 behind). The pin is not an ancestor of the current default branch in these cases.
- **2/15 pins have no common ancestor with the current default branch**: `eggs-ai` and `penguins-over-the-air`. Their exact commit objects are retrievable, but their relationship to the current default branch is unproven and cannot be treated as a normal fast-forward import.
- The nested `linux-over-the-air` gitlink commit is reachable from its current `main` branch (257 commits ahead of the pin), but its parent still lacks `.gitmodules` at the pinned OTA revision, so the origin URL is unresolved.

The full per-repository comparison status, default branch, ahead/behind counts and merge-base (where available) are recorded in `config/legacy-submodule-provenance.json`. This is stronger than commit-object availability alone, but does not prove historical provenance, authorship, complete object closure or legal clearance.

The two `NOASSERTION` repositories' actual root license texts were also inspected: both `penguins-powerwash/LICENSE` and `penguins-recovery/LICENSE` contain GNU GPL version 3 text. This resolves the *license-text identification* for those root files, but does not resolve GitHub's missing SPDX detection or establish that every file/dependency is covered by GPL-3.0. Keep the overall review pending until notices, file headers, dependencies and rights-holder provenance are checked.

The legacy `penguins-eggs/LICENSE` text explicitly grants a choice of MIT or GPL-2.0. Its package metadata declares MIT, which is one of the offered choices rather than an obviously incompatible license; the metadata is nevertheless narrower than the repository-level dual-license offer and should be made intentional/documented by the maintainer, not automatically rewritten.

No commits were fetched into working trees, no branches were changed, and no imports were performed.


## Distribution-feed cryptographic verification follow-up (2026-12-12)

The armored `penguins-eggs-repo/KEY.asc` was imported into an isolated temporary GnuPG home and its pinned `deb/dists/stable/InRelease` was checked locally. GnuPG reports a **good cryptographic signature** from primary-key fingerprint:

`F677 3EA7 D2F3 09BA 3E5D E08A 45B1 0F27 1525 403F`

The primary key is RSA-4096, created 2021-10-20, with no expiration timestamp encoded in the inspected key. The signed InRelease metadata is dated 2025-10-31. GnuPG also reports that the signature is **not certified/trusted** in the isolated trust database. No independent owner/fingerprint channel, revocation check, current keyserver status, package download or package-index-to-payload verification was performed. Therefore the signature is cryptographically valid against the published key, but the key's real-world trust and current revocation status remain unverified. Do not treat this as a trusted system-wide apt key.

The PPA's pinned `KEY.gpg` remains zero bytes. Its `InRelease` contains a signature whose issuer key ID corresponds to the same primary key ID shown above, suggesting both feeds may be signed by that key; however, the PPA's own published key file is unusable and the PPA signature was not independently verified in this audit. Do not enable PPA trust or silently substitute the other repository's key without maintainer confirmation and a documented trust-anchor policy.

The feed metadata also shows the PPA's `Packages` index is empty (zero bytes) at the pinned revision. The compressed index is present but was not downloaded or independently decompressed/hash-checked here. This is a feed-content availability issue separate from signature verification.

No repository key, APT source, trust store, package index, or feed configuration was changed. The temporary GnuPG home was isolated and not installed into the host trust store.

### Immutable root-license evidence for all 15 legacy gitlinks (2026-12-12)

Added `config/legacy-submodule-root-license-evidence.json`, which records each legacy gitlink's repository ID, exact pinned commit, root-level `LICENSE` path (when present), Git blob SHA, and observed license-text family. The snapshot was collected from root-directory listings and exact pinned-commit LICENSE blobs.

- Ten of the 15 pinned dependency trees contain a root `LICENSE`: one Apache-2.0, five MIT, and four GPL-3.0 text files.
- Five have no root `LICENSE` at the exact pinned commit: `penguins-distrobuilder`, `penguins-eggs-stage3`, `penguins-immutable-framework`, `penguins-over-the-air`, and `penguins-pivot`.
- The two `NOASSERTION` repositories with root license files (`penguins-powerwash` and `penguins-recovery`) have GPL-3.0 text; the blob SHAs are pinned in the evidence manifest.
- The manifest links each evidence record back to the corresponding repository ID and exact gitlink SHA in `config/legacy-submodule-provenance.json`.

This is a stronger, reproducible file-presence/content-identity record, not a complete legal review. A root license file does not establish that every file, vendored component, generated asset, contributor contribution, or transitive dependency is covered. The five missing-root cases may have nested license files, but their scope must be mapped before import. All 15 dependencies remain `license_review: pending` and `import_status: blocked`; no license text was added or changed.

The same regression suite now checks all 15 immutable evidence records, their repository-ID and commit alignment, blob-SHA shape, missing-root classifications, and the fail-closed import status.

### Temporal identity check for eggs-gui and license-history check for penguins-gui (2026-12-12)

A commit-specific check refines the earlier `eggs-gui` identity warning:

- At the exact legacy gitlink pin `aa1888d9e5e4be83fbe434757cf5b7c6f6700cfd`, the root README describes a unified Penguins-Eggs GUI, and the root MIT LICENSE names Piero Proietti. A root `package.json` is absent at that pinned commit (the Contents API returned 404 for that path).
- On the repository's current default branch, a root `package.json` exists and identifies `@openos-project/eggs-ai`, with repository/homepage/bugs metadata pointing to the GitLab `eggs-ai` project. The current README still describes the GUI. Its license section attributes MIT to Interested-Deving-1896, while the inspected root LICENSE text names Piero Proietti.
- Therefore the package identity seen on the current default branch must not be projected backwards onto the older legacy gitlink. The pinned historical snapshot appears to be a GUI source snapshot; the current branch has a package-identity/metadata conflict that needs maintainer reconciliation. The 15 `.gitmodules` URLs remain declarations only: no corresponding gitlink pins were found in the inspected `eggs-gui` tree.

For `penguins-gui`, GitHub commit-history queries scoped to root paths `LICENSE` and `COPYING` returned no matching commits, in addition to the missing root license and absent GitHub license metadata in the inspected fork/upstream trees. This makes a simple deleted-root-license explanation less likely, but it is not a license grant. Do not add a license file or import the application without authoritative copyright-holder evidence.

No package metadata, README, LICENSE, submodule, or source file was modified. Both frontend candidates remain blocked from source assimilation pending identity/provenance and license/notice review.

### Recursive license/notice path inventory for legacy gitlink trees (2026-12-12)

Extended the immutable evidence manifest with complete recursive-tree path inventories for filenames matching license, copying, notice, copyright, or authorship conventions. All 15 GitHub recursive tree responses reported `truncated: false`; each listed path is pinned to its Git blob SHA and the corresponding legacy gitlink commit. This is a path inventory, not a claim that every file's license has been interpreted or that every transitive dependency is covered.

The recursive scan found important nested evidence beyond the root files:

- `penguins-distrobuilder` has no root license, but its pinned tree contains `distrobuilder/COPYING`, `distrobuilder/AUTHORS`, and `menu/LICENSE`. These have distinct component scopes and must not be treated as one project-wide license.
- `penguins-incus-platform` has a root GPL-3.0 license and also contains the same nested distrobuilder/menu license candidates. Its embedded components therefore need separate scope and notice review.
- `penguins-kernel-manager` includes `pkg/debian/copyright` in addition to its root GPL-3.0 license.
- `penguins-recovery` has a root GPL-3.0 license plus nine additional nested license/copying files, including CC0-1.0, GPL-2.0-or-later, LGPL-2.0-or-later and MIT text files. These are component-level notices, not evidence that the entire repository is uniformly GPL-3.0.

Four pinned trees have neither a root license nor any recursively discovered license/notice candidate: `penguins-eggs-stage3`, `penguins-immutable-framework`, `penguins-over-the-air`, and `penguins-pivot`. The fifth root-missing repository, `penguins-distrobuilder`, has only the nested candidates listed above. The nested OTA dependency remains separately blocked because its parent pinned revision has no `.gitmodules` configuration.

The regression suite now verifies all 15 tree snapshots are untruncated, every candidate path has a 40-character Git blob SHA, and the expected nested-path inventories remain pinned. No import status has been relaxed: all dependencies remain blocked pending file-level review, notices, transitive dependency analysis and explicit authorization.

### Nested component-license text inspection (2026-12-12)

Inspected the contents of the nested license/notice blobs identified in the recursive inventory, rather than relying on filenames alone:

- `penguins-distrobuilder`: `distrobuilder/COPYING` is Apache-2.0 text; `distrobuilder/AUTHORS` states that code is Apache-2.0 unless a file header says otherwise; `menu/LICENSE` is MIT text with a separate copyright attribution. This is a mixed-scope tree, not a single root license.
- `penguins-incus-platform`: its own root LICENSE is GPL-3.0 text, while its embedded distrobuilder/menu paths carry the same Apache-2.0 and MIT notices. The component boundary and file headers need to be preserved.
- `penguins-kernel-manager`: `pkg/debian/copyright` identifies upstream as `lkm`, points to the GitLab lkm project, and declares `Files: *` under GPL-3.0-or-later. This is useful packaging provenance, but does not independently establish all contributor rights or dependency coverage.
- `penguins-recovery`: nested texts include GPL-3.0, EUPL-1.2, CC0-1.0, GPL-2.0-or-later, LGPL-2.0-or-later and an MIT template whose year/copyright-holder placeholders are unresolved. The repository is therefore demonstrably multi-license at component level; the root GPL-3.0 text must not be applied indiscriminately to every nested component.

The machine-readable evidence now records an observed-text classification alongside each nested path and blob SHA. These labels describe the inspected notice text only; they are not legal conclusions, do not identify every source file's applicable license, and do not clear import. All 15 gitlink targets remain blocked pending file-level scope mapping, copyright/notice review and dependency closure.



### Exact pinned nested license text inspection (2026-12-13)

The candidate files listed above were fetched by exact repository and pinned commit, and their contents—not just filenames—were inspected. The machine-readable evidence now records a concise content-inspection note for each reviewed candidate, alongside its immutable blob SHA.

- **`penguins-distrobuilder`:** `distrobuilder/AUTHORS` states Apache-2.0 applies unless a specific file header says otherwise; `distrobuilder/COPYING` contains the Apache License 2.0 text; and `menu/LICENSE` contains an MIT grant with a distinct 2023 Stuart Cardall copyright notice. The latter notice must remain with the menu component.
- **`penguins-incus-platform`:** its root file contains GNU GPL version 3 text. Its embedded distrobuilder and menu paths carry the same Apache-2.0 and MIT evidence above. The root notice must not erase the embedded component boundaries or their notices.
- **`penguins-kernel-manager`:** `pkg/debian/copyright` uses Debian copyright-format 1.0, identifies upstream as `lkm`, points to `https://gitlab.com/OSPF1896/lkm`, and declares `Files: *` under GPL-3.0-or-later for 2025 lkm contributors. This is packaging-level provenance evidence, not independent proof of every contributor's rights or all dependency coverage.
- **`penguins-recovery`:** the inspected files contain root and component GNU GPL version 3 text, EUPL v1.2 for the UKI subtree, CC0 1.0, GPL-2.0-or-later, LGPL-2.0-or-later, and an MIT template whose year and copyright-holder placeholders remain unresolved. Treat this as a multi-license tree; do not flatten every component under the root GPL notice. The unresolved MIT template is not a completed attribution record.

This inspection improves text identification and notice preservation, but does not map each source file to its applicable license, establish contributor authority, or complete transitive dependency closure. The four trees with no license/notice candidate remain unresolved, as do all other source-file/header and third-party dependency checks. All 15 dependencies remain `license_review: pending` and `import_status: blocked`. No license files, source files, feed metadata, trust anchors or upstream repositories were changed.


### Exact root license and embedded package inspection (2026-12-13)

Inspected five additional root license blobs at their exact legacy gitlink commits and cross-checked the associated package metadata and complete recursive filename inventory:

- **`eggs-ai`:** the root MIT grant names Eggs-AI Contributors (2026), consistent with the root package's declared MIT license and author. However, the same tree contains `myclaw/package.json` for the separately named `@sworddut/myclaw` component. It points to the independent `sworddut/myclaw` repository, omits a license field, and has no corresponding nested license/notice candidate in the pinned recursive inventory. The root MIT notice is not evidence that it covers this vendored component; keep this component blocked pending rights-holder/license evidence.
- **`os_release`:** the root file contains the full Apache License 2.0 text. No separate NOTICE/AUTHORS/COPYING candidate appeared in the untruncated recursive inventory. Applicable file headers, attribution notices and third-party dependency notices still need mapping.
- **`penguins-eggs-audit`:** the root MIT notice names `penguins-eggs-integrations` (2025), while package metadata names the package and author `penguins-eggs-audit`. This may be intentional, but the copyright-holder/package-author distinction needs rights-holder confirmation.
- **`penguins-eggs-integrations`:** the root MIT notice names `penguins-eggs-integrations` (2025), consistent with its package name and author.
- **`penguins-eggs-prefix`:** the root MIT notice names `Interested-Deving-1896` (2025).

The machine-readable manifest records these text observations at the exact pinned commits. A matching package `license` field is metadata, not a substitute for the actual license text or contributor-rights evidence. The recursive inventory found no additional license/notice filename candidates in these five trees, but it does not prove that file headers or transitive dependency notices are absent. In particular, the embedded `myclaw` component in `eggs-ai` remains an explicit provenance gap.

Regression coverage now checks the new exact-commit observations and ensures that every dependency remains `license_review: pending` and `import_status: blocked`. No source, license, package metadata, upstream repository, feed or trust configuration was changed.
