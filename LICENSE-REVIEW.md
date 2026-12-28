# Initial License and Notice Review

## Scope and decision

This is a first-pass root-license evidence check at the exact source commits pinned in `config/source-repositories.json`. It is not a legal opinion or a complete software-composition analysis. **No source is approved for import by this document.** Every record remains `review_status: pending` until file-level provenance, dependency licenses, notices, submodules, generated assets and redistribution obligations are reviewed.

## Pinned root evidence

| Source | Pinned revision | Root evidence | Initial SPDX interpretation | State |
|---|---|---|---|---|
| penguins-eggs-integrations | `7a3a35757c9c18ddd23465b13735cf55ac8431a2` | [LICENSE](https://github.com/Interested-Deving-1896/penguins-eggs-integrations/blob/7a3a35757c9c18ddd23465b13735cf55ac8431a2/LICENSE) states MIT | `MIT` | Pending full review |
| eggs-gui | `9115d7a71be0c0b3ac62c5b80abd3edb10481cfa` | [LICENSE](https://github.com/Interested-Deving-1896/eggs-gui/blob/9115d7a71be0c0b3ac62c5b80abd3edb10481cfa/LICENSE) states MIT and attributes Piero Proietti | `MIT` | Pending full review |
| penguins-gui | `795f5b18ee5b6db919c79a249e0f164f253e59d9` | No root `LICENSE`, `LICENSE.md`, `COPYING` or `COPYING.md` found in the initial check | `NOASSERTION` | Block import pending evidence |
| oa-tools | `665afd89b7d77f2c8033654a0ff2a54ddf9005a0` | [LICENSE](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/LICENSE) states MIT | `MIT` | Pending full review |
| penguins-eggs | `6dec057e70b5069e60e3d8330824e9040a773a75` | [LICENSE](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/LICENSE) offers MIT or GNU GPL version 2 | `MIT OR GPL-2.0-only` (provisional; confirm exact SPDX expression) | Pending full review |
| penguins-eggs-repo | `4f570975a06d540a4947ea160fbe3161670dc09f` | No root `LICENSE`, `LICENSE.md`, `COPYING` or `COPYING.md` found in the initial check | `NOASSERTION` | Artifact/provenance review required |
| penguins-eggs-ppa | `1d3e4063d66e7913ee8d42846154c90abaaec9a1` | No root `LICENSE`, `LICENSE.md`, `COPYING` or `COPYING.md` found in the initial check | `NOASSERTION` | Artifact/provenance review required |

## Required before any source import

1. Inspect all files and nested license/notice documents at the exact pinned commit; preserve copyright and attribution notices.
2. Inventory dependencies, vendored code, submodules, Git LFS objects, generated files, fonts, icons, images, templates and other non-code assets.
3. Generate and review an SBOM and dependency-license report for each independently built backend/frontend.
4. Check license compatibility for the intended monorepo distribution model, including the legacy backend's dual-license terms.
5. For distribution repositories, identify package ownership, upstream provenance, repository metadata and signing boundaries; do not import private keys or generated package indexes.
6. Record an explicit reviewed decision and only then change the corresponding manifest status from `pending` to `approved` or `blocked`.

Until these gates are complete, FSA preflight should correctly report the manifest as blocked. Root LICENSE presence alone is not approval.


## Additional pinned-tree findings (2026-12-04)

- **Legacy license metadata conflict:** at the pinned penguins-eggs commit, root LICENSE expressly offers MIT or GNU GPL version 2, but root package.json declares only MIT. This is unresolved; retain the provisional MIT OR GPL-2.0-only evidence only as a description of the root LICENSE, not as a settled project-wide SPDX decision.
- **Legacy submodules:** the pinned penguins-eggs tree contains 15 gitlinks declared in .gitmodules (14 integration dependencies and one test fixture). Exact gitlink commit SHAs and paths are recorded in SOURCE-SUBMODULE-AUDIT.md. Each dependency needs its own license/provenance review.
- **eggs-gui submodule declarations:** its pinned .gitmodules declares 15 external repositories. The recursive tree response did not expose matching gitlink commit objects, so checkout state and pinned commits must be reconciled. Its root README describes a four-interface GUI, while root package.json names @openos-project/eggs-ai and points to a GitLab eggs-ai repository. Resolve the repository/package identity and component boundaries before import. Several nested vendor/infra-dashboard/**/LICENSE files also require component-level review.
- **penguins-gui:** no root license file was found; its Go module path is github.com/pieroproietti/penguins-gui. Establish the intended license and upstream/fork provenance before import.
- **Distribution feeds:** penguins-eggs-repo contains architecture/package-feed directories and KEY.asc; penguins-eggs-ppa contains APT release/index metadata and KEY.gpg. These are external distribution systems, not application source roots. They have been moved out of the FSA source-import manifest into config/distribution-feeds.json; keep package payloads, generated indexes, signing operations and all signing material outside the source monorepo. Public key files are trust anchors and must be verified through a separately documented key-rotation/fingerprint policy.

The feed repositories still lack root license evidence in the inspected common locations. Their feed metadata, package artifacts, publication scripts, trademarks and other assets need provenance and redistribution review before reuse. This does not block treating them as external feeds, but it does block copying or redistributing their contents.

All five code-source records and both external feed records remain pending. No source import is approved.

- **Distribution key-file check:** the native repository's KEY.asc begins with an armored PGP public-key block, but its fingerprint/expiry/revocation status has not been verified. The PPA repository's KEY.gpg is a zero-byte file at the pinned commit and is not a usable verification key. Do not treat the PPA Release.gpg signature as verified until a valid public key and independently checked fingerprint/rotation policy are supplied.
