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
