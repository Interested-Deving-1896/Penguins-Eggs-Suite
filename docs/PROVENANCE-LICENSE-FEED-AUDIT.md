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
