# Source Submodule and Embedded-Dependency Audit

This is a revision-pinned structural inventory, not approval to import any submodule or vendored dependency. Preserve gitlinks and .gitmodules declarations as source relationships; do not flatten them into copied files. Each dependency must be checked for reachability, pinned commit identity, license/notices, dependency closure, and upstream/write authority before import.

## Legacy generation: penguins-eggs

Pinned source commit: 6dec057e70b5069e60e3d8330824e9040a773a75

The pinned tree contains 15 gitlinks declared in .gitmodules: 14 integration dependencies and one test fixture.

| Path | Pinned gitlink commit |
|---|---|
| integrations/eggs-ai | b51a9d2270783b79fb6febdb1c60ddec6213cf39 |
| integrations/eggs-gui | aa1888d9e5e4be83fbe434757cf5b7c6f6700cfd |
| integrations/penguins-distrobuilder | 6d297ea0563b9cceeff77bdefc3eb81d960f073c |
| integrations/penguins-eggs-audit | eda8e8fb4e00ed902fc5bff26dffa76303185e7b |
| integrations/penguins-eggs-integrations | 38a91ce6859098a913660388f0b931378029d497 |
| integrations/penguins-eggs-prefix | ffbefd5e122952fe5df61eede62e7d3c33d56d65 |
| integrations/penguins-eggs-stage3 | 7462cc81a066d0797c9110423a83d33904a64aba |
| integrations/penguins-immutable-framework | 716bd33f7d88d554a2b511e045762d2d1dc662c8 |
| integrations/penguins-incus-platform | bdffaed456f4d2733f40d2d457949afe3eabedfc |
| integrations/penguins-kernel-manager | 58619c555129a7b170dd51c260623f1f1b745082 |
| integrations/penguins-over-the-air | a83055d5773b3762058714ea9a6979293cf434bf |
| integrations/penguins-pivot | 7c76689c48d3849d925a0e6a9416838984e3fd3c |
| integrations/penguins-powerwash | 0d6e638ae480b0aaa506797af4e0a29d4400e8a4 |
| integrations/penguins-recovery | 4c61520a5fb593e8e5c69adfb789849f51bb7fff |
| test/fixtures/os_release | 8ddecbe7965ec069e439b81e9c9db849e0b579c1 |

The root package.json declares license MIT, while the root LICENSE explicitly offers MIT or GNU GPL version 2. This metadata discrepancy remains unresolved. Do not normalize the license declaration or approve redistribution until ownership and intended licensing are confirmed.

## Multi-interface frontend: eggs-gui

Pinned source commit: 9115d7a71be0c0b3ac62c5b80abd3edb10481cfa

The pinned .gitmodules declares 15 external repositories:

| Path | Declared URL |
|---|---|
| integrations/frzr-meta-root | https://gitlab.com/openos-project/linux-kernel_filesystem_deving/frzr-meta-root.git |
| integrations/btr-fs-git | https://gitlab.com/openos-project/linux-kernel_filesystem_deving/btr-fs-git.git |
| integrations/btrfs-assistant | https://gitlab.com/openos-project/linux-kernel_filesystem_deving/btrfs-assistant.git |
| integrations/ashos | https://gitlab.com/openos-project/linux-kernel_filesystem_deving/ashos.git |
| integrations/gitlab-enhanced | https://gitlab.com/openos-project/git-management_deving/gitlab-enhanced.git |
| integrations/devcontainers-spec | https://github.com/devcontainers/spec.git |
| integrations/devcontainers-features | https://github.com/devcontainers/features.git |
| integrations/devcontainers-cli | https://github.com/devcontainers/cli.git |
| integrations/devcontainers-templates | https://github.com/devcontainers/templates.git |
| integrations/devcontainers-images | https://github.com/devcontainers/images.git |
| integrations/devcontainers-action | https://github.com/devcontainers/action.git |
| integrations/devcontainers-ci | https://github.com/devcontainers/ci.git |
| integrations/ostree-upstream | https://github.com/ostreedev/ostree.git |
| integrations/bootc-upstream | https://github.com/bootc-dev/bootc.git |
| integrations/incus-os-upstream | https://github.com/lxc/incus-os.git |

The recursive tree response did not expose corresponding gitlink commit objects for these paths, so checkout state and exact pinned commits still require reconciliation. The root README describes a Go daemon, BubbleTea TUI, NodeGUI desktop and NiceGUI web frontend. However, root package.json identifies the package as @openos-project/eggs-ai and points its package repository/homepage to a GitLab eggs-ai project. Treat this as a repository identity/composition discrepancy to resolve before deciding import boundaries; do not assume root package metadata describes the entire GUI repository.

The pinned tree also contains nested vendor LICENSE files under vendor/infra-dashboard/. These require component-level attribution and license review in addition to the root MIT license.

## Other pinned components

- penguins-eggs-integrations: root MIT evidence; package metadata also declares MIT. Review plugin-specific vendored code and runtime dependencies.
- oa-tools: root MIT evidence; the coa Go module has its own dependency graph. Generate an SBOM and license report for the Go workspace and other build surfaces.
- penguins-gui: no root LICENSE/COPYING file found in the initial tree scan. Its go.mod module path is github.com/pieroproietti/penguins-gui; establish licensing and fork/upstream provenance before import.

## Import gate

All source and dependency review states remain pending. No source history, gitlink, package artifact, vendored directory or signing material is approved for import by this inventory.
