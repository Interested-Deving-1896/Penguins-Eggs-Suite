# Generation Capability Audit — Initial Source-Tree Pass

## Scope and evidence boundary

This is a read-only source-tree inventory at the exact generation revisions already pinned in `config/generation-backends.json`. It identifies implementation and test locations to inspect next. **It does not establish that any capability is supported, portable, safe to invoke, or behaviorally equivalent across generations.** The capability catalogue therefore remains empty and unverified for both backends.

| Backend | Repository | Immutable source revision | Tree entries observed |
|---|---|---|---:|
| `next` | `Interested-Deving-1896/oa-tools` | `665afd89b7d77f2c8033654a0ff2a54ddf9005a0` | 489 |
| `legacy` | `Interested-Deving-1896/penguins-eggs` | `6dec057e70b5069e60e3d8330824e9040a773a75` | 1,526 |

Tree inventories were retrieved recursively from GitHub's Git Trees API with `truncated: false` for both revisions.

## Next-generation tree observations

The next-generation source is heterogeneous rather than a single-language CLI:

- Go orchestration/CLI candidates under `coa/pkg/cmd/`, including `adapt.go`, `detect.go`, `export.go`, `export_iso.go`, `export_pkg.go`, `remaster.go`, `sysinstall.go`, `tools.go`, and the `wardrobe_*.go` commands.
- C workhorse candidates under `oa/src/`, including filesystem, mount, shell, unmount and user actions, plus the `oa-yocto.c` vendor implementation.
- Multi-distribution test candidates under `tests/`, including Ubuntu, Debian 13, AlmaLinux, Alpine, Arch, CentOS Stream, Fedora, openSUSE, Rocky, Manjaro and Ubuntu 26.04 Vagrant/build test directories.
- A substantial workflow and automation surface under `.github/workflows/`, including build, hardware-detection, quota, mirror, import, release-adjacent and validation workflows.

These paths are discovery leads only. A command file or test directory is not proof that a feature works on every platform or is exposed through a stable backend interface.

## Legacy-generation tree observations

The legacy source is a TypeScript/oclif application with broad system-remastering and packaging internals:

- CLI command candidates under `src/commands/`, including adapt, produce, status, config, export, setup, tools, Android, IPFS, LFS, and wardrobe command families.
- Core implementation candidates under `src/classes/`, including distro/package management, system users, settings, networking, initrd/kernel and image/ISO/squashfs/EFI production, LUKS, PXE and Android-specific code.
- Installer integration interfaces under `src/interfaces/calamares/`.
- A separate integrations workspace under `integrations/src/` with build-infra, config-management, decentralized, dev-workflow, distribution and packaging areas.
- Tests are split across root `test/` and integration-specific `integrations/test/`; the latter contains phase-grouped tests for LFS, IPFS/Brig, wardrobe, Btrfs snapshots, Git workflow and sharing.

These paths are discovery leads only. The existence of a source module, plugin, or test file does not prove the behavior is complete, enabled, portable, or equivalent to the next generation.

## Immediate capability-audit work

For each proposed capability, inspect the command registration and implementation, its dependencies and side effects, and tests at the same immutable source revision. Record:
1. stable capability ID and precise behavioral scope;
2. source entrypoint and implementation files;
3. positive and negative test evidence, including exact test command/result;
4. required host OS, architecture, privileges, packages and external services;
5. filesystem, partition, bootloader, network, package, signing and publication side effects;
6. whether the behavior is native, equivalent, partial, unavailable or still unverified;
7. evidence references tied to the exact source revision.

Do not mark a capability `supported` or `unsupported` based only on path names, README descriptions, command names or cross-generation similarity. Keep lossy reverse mappings and generation-specific behavior separate. Any operation with destructive or privileged effects remains unavailable to the Suite execution path until authorization, review, dry-run fidelity, rollback and host-side conformance are implemented.

## Current conclusion

The source trees expose substantial candidate domains in both generations, but the initial pass does not validate behavioral parity. The next step is a focused command-to-implementation-to-test audit, starting with low-risk read-only inspection and metadata operations before image creation, installation, partitioning, bootloader, signing or distribution workflows.


## Focused command audit

A first command-to-implementation source audit is now recorded in [GENERATION-COMMAND-AUDIT.md](GENERATION-COMMAND-AUDIT.md). It traces the initial `adapt`, `produce/remaster`, `export`, `config` and `setup/install` candidates at the exact immutable backend pins. It identifies materially different runtimes, shell/mount/filesystem operations, remote export and cleanup effects, and gaps in focused tests. These findings are not runtime-test results and do not establish parity. No capability was promoted: both inventories remain empty and `unverified`.
