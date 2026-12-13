# Generation Command-to-Implementation Audit (read-only)

## Scope and immutable evidence

This audit inspected source files at the backend revisions registered in the Suite:

- **next** — `Interested-Deving-1896/oa-tools@665afd89b7d77f2c8033654a0ff2a54ddf9005a0`
- **legacy** — `Interested-Deving-1896/penguins-eggs@6dec057e70b5069e60e3d8330824e9040a773a75`

The Git Trees API returned complete, non-truncated trees for both revisions. This is a source inspection, not a build or runtime test. No source checkout was executed, no host was inspected, and no command, adapter or migration was run.

## Findings

### 1. Command names are not a parity contract

The two generations expose some overlapping command concepts, but their implementations and runtime boundaries differ:

- Next uses a Go/C split: Cobra commands in `coa/pkg/cmd/` orchestrate a native C engine under `oa/src/`.
- Legacy is a Node.js >=22 TypeScript/oclif application. Its command implementations use Node APIs and a shared process-execution wrapper.
- The legacy root test tree contains distro detection, command-runner and Android-focused tests; the next tree exposes distribution build/install scripts under `tests/`. These are different evidence types and do not establish equivalent command semantics.
- The command candidates inspected below have no cited focused cross-generation acceptance test at these exact revisions. They remain unverified.

### 2. Remaster / produce is high-impact and not eligible for automatic mapping

**Next evidence**

- `coa/pkg/cmd/remaster.go` checks for root, detects the distribution, loads a profile, generates a JSON plan, ensures bootloaders, generates exclusions and launches the `oa` binary with that plan.
- `oa/src/main.c` parses the plan and dispatches task actions.
- `oa/src/actions/oa-shell.c` executes task-provided shell commands either on the host using `system()` or inside a chroot using `/bin/sh -c`.
- `oa/src/actions/oa-fs.c` performs directory creation, bind mounts, generic mounts and physical copies. The inspected implementation constructs shell command strings for mkdir/cp and calls `system()`; bind and generic mount operations call Linux mount APIs.
- `oa/src/actions/oa-mount.c` prepares a liveroot, copies `/etc` and `/boot`, creates bind/overlay mounts, and prepares API filesystems.

**Legacy evidence**

- `src/commands/produce.ts` describes live-image production and exposes options for clone/encryption, recovery, snapshots, SBOM/audit, LFS/IPFS tracking and optional Incus publication.
- The command imports `Ovary`, distro/compression helpers, configuration and plugin execution. The full execution path and each flag's effects still need a separate bounded audit.

**Assessment**

These are related product goals, not a demonstrated one-to-one operation. The next generation's JSON action plan can execute host shell commands and mount/copy filesystems; the legacy command has a different TypeScript class/plugin lifecycle and a broader flag surface in the inspected entrypoint. Do not create a shared `produce`/ `remaster` mapping until each option, dependency, privilege, filesystem effect, rollback boundary and artifact contract has been traced and tested. No generation migration should invoke either operation by default.

### 3. Export operations have remote and destructive effects

**Next evidence**

- `coa/pkg/cmd/export.go` defines remote export constants, including a root SSH destination and fixed remote ISO/package directories.
- `coa/pkg/cmd/export_iso.go` locates an ISO under `/home/eggs`, opens SSH multiplexing and copies it to the remote host. With the clean flag it issues a remote `rm -f` against prior ISO versions.
- `coa/pkg/cmd/export_pkg.go` selects package patterns by distro family, copies packages with SCP, and can issue remote deletion of older package files.

**Legacy evidence**

- `src/commands/export/iso.ts` loads remote transfer settings, mounts the configured remote path through sshfs, optionally removes prior artifacts, copies ISO/image/checksum files, syncs and unmounts.
- `src/commands/export/pkg.ts` selects package paths and patterns by distro family, mounts remote storage, optionally deletes old packages, copies package files and unmounts.
- `src/commands/export/tarballs.ts` similarly mounts a remote path and can remove prior tarballs before copying.

**Assessment**

Both generations have an export concept, but they use different remote configuration, transport and selection logic. A name-level mapping would hide remote destination differences and destructive cleanup behavior. Treat export as unverified and side-effectful; any future adapter must produce a destination-specific preview, exact file list, deletion list, and separately approved remote write plan. Never infer the next-generation hardcoded SSH target is the intended target for legacy export.

### 4. Config / setup / install are not interchangeable

**Legacy evidence**

- `src/commands/config.ts` requires root for its mutating path. Its `--clean` branch removes `/etc/penguins-eggs.d`; installation can update APT metadata, install/copy distro configuration and templates, and install UEFI support.
- `src/commands/setup/install.ts` is AppImage-specific. When run as root and confirmed, it may move the AppImage to `/usr/bin/eggs`, install autocomplete/manpages/configuration and distro meta-packages.
- `src/classes/pacman.ts` selects package-manager behavior by distro family and invokes distro-specific package installation routines.

**Next evidence**

- The inspected next command set includes separate `sysinstall` orchestration commands and distro/profile machinery, but this audit has not yet traced their complete installer paths or tests.

**Assessment**

No config/setup/install parity claim is justified. These operations modify system configuration, packages and potentially installation targets. Keep unverified until distro-specific behavior, privilege checks, package sets, prompts/noninteractive modes and rollback are mapped independently.

### 5. Adapt is a narrow candidate, not yet verified

- Next `coa/pkg/cmd/adapt.go` attempts `xrandr --output Virtual-0..3 --auto` and ignores per-output errors.
- Legacy `src/commands/adapt.ts` invokes the same four xrandr output adjustments through the legacy execution helper.

The intent and commands appear similar, but there is no focused test evidence in the inspected tree, and display-server availability, VM device naming, permissions and failure reporting are not validated. This is a candidate for a future low-risk adapter fixture, not a supported capability declaration.

## Test evidence and gaps

- Next has distro-oriented build/install shell scripts and Vagrant definitions under `tests/`; the inspected test tree does not show a focused Go unit-test or C action conformance suite for the command paths above.
- Legacy root tests include `test/run-command.test.ts`, `test/distro-detection.test.ts`, settings-path and Android tests. These do not by themselves prove produce/export/config/adapt correctness or cross-generation parity.
- The legacy `integrations` workspace has a separate test tree, but those tests are not evidence for core CLI operations unless the exact behavior and dependency are directly covered.
- No tests were run during this read-only audit. Test names and directory presence are not treated as pass evidence.

## Security and execution gates

Before any capability is marked supported, require:

1. source-level trace from CLI entrypoint through every invoked implementation and subprocess;
2. schema validation for all plan/task fields before C dereferences or command execution;
3. safe argument passing (no untrusted interpolation into `system()` or shell command strings);
4. explicit privilege requirements and host/distro/architecture constraints;
5. read-only environment validation and faithful dry-run output;
6. complete filesystem, mount, package, remote-write, deletion, publication and signing side-effect inventory;
7. cancellation and cleanup semantics, including partial-failure behavior;
8. positive, negative, regression and fixture-backed tests on the exact pinned source revision;
9. manual approval for any destructive or privileged execution, plus a tested rollback/recovery strategy.

The inspected C engine's shell and mount primitives make these gates mandatory; a Suite adapter must not call them merely because a plan validates syntactically.

## Capability registry decision

**No capability statuses are changed by this audit.** The Suite registry remains empty and `unverified` for both backends. In particular, `adapt`, `produce/remaster`, `export`, `config` and `setup/install` are audit subjects, not declared supported capabilities.

## Exact source references

All links below identify the exact immutable revisions inspected:

### Next generation

- [Go CLI root](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/root.go)
- [Adapt command](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/adapt.go)
- [Remaster orchestration](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/remaster.go)
- [Export parent](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/export.go)
- [ISO export](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/export_iso.go)
- [Package export](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/export_pkg.go)
- [C plan dispatcher](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/oa/src/main.c)
- [C filesystem/mount/copy actions](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/oa/src/actions/oa-fs.c)
- [C liveroot mount preparation](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/oa/src/actions/oa-mount.c)
- [C shell execution](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/oa/src/actions/oa-shell.c)
- [C unmount cleanup](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/oa/src/actions/oa-umount.c)
- [Go dependencies](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/go.mod)
- [Distro build/install test inventory](https://github.com/Interested-Deving-1896/oa-tools/tree/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/tests)

### Legacy generation

- [CLI package metadata and test scripts](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/package.json)
- [Adapt command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/adapt.ts)
- [Produce command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/produce.ts)
- [Config command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/config.ts)
- [Setup/install command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/setup/install.ts)
- [ISO export](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/export/iso.ts)
- [Package export](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/export/pkg.ts)
- [Tarball export](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/export/tarballs.ts)
- [Process execution and filesystem helpers](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/lib/utils.ts)
- [Package-manager abstraction](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/classes/pacman.ts)
- [Root test inventory](https://github.com/Interested-Deving-1896/penguins-eggs/tree/6dec057e70b5069e60e3d8330824e9040a773a75/test)


### 6. Read-only detection and status need separate contracts

**Next evidence**

- `coa/pkg/cmd/detect.go` invokes `distro.NewDistro()` and prints the host distro, family, ID-like value, codename and release. It does not print the architecture, despite the command description mentioning architecture.
- `coa/pkg/distro/distro.go` reads `/etc/os-release` directly and maps a limited set of IDs/ID_LIKE values into Debian, Arch, Manjaro and Fedora families; other values fall back to `generic`. Its `Arch` field is not populated by the inspected constructor; `GetISOPrefix()` falls back to Go's `runtime.GOARCH` for naming.
- `coa/pkg/cmd/version.go` prints the build-injected `AppVersion`.

**Legacy evidence**

- `eggs status` calls `src/krill/components/information.tsx`, which loads settings and reports distro, architecture, UEFI, host/container/chroot, init system, installer availability and CPU information. It also renders configured live-user and root passwords in the status display. This is a sensitive-information disclosure and makes the existing status output unsuitable as a Suite diagnostic surface until the password fields are removed or securely redacted.
- `src/classes/distro.ts` contains broader distro-specific mapping logic than the inspected next-generation `distro.NewDistro()` implementation.
- `test/distro-detection.test.ts` includes fixture-based parser and distro-identification assertions for multiple Linux distributions. This is evidence for legacy distro detection tests, not evidence of next-generation detection parity.

**Assessment**

Treat `coa detect`, `eggs status` and version reporting as distinct read-only diagnostic capabilities. Do not map `eggs status` directly to `coa detect`: the status command has a broader host-inspection surface and currently exposes password values. A safe shared diagnostic DTO must use an explicit allowlist and must never include passwords, tokens, private keys or other secret configuration. The next-generation distro family map and architecture reporting also need tests and reconciliation before a parity claim.


Additional exact-revision references for diagnostics:

- [Next detect command](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/detect.go)
- [Next distro detection](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/distro/distro.go)
- [Next version command](https://github.com/Interested-Deving-1896/oa-tools/blob/665afd89b7d77f2c8033654a0ff2a54ddf9005a0/coa/pkg/cmd/version.go)
- [Legacy status command](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/commands/status.ts)
- [Legacy status information component](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/krill/components/information.tsx)
- [Legacy distro mapping](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/src/classes/distro.ts)
- [Legacy distro detection tests](https://github.com/Interested-Deving-1896/penguins-eggs/blob/6dec057e70b5069e60e3d8330824e9040a773a75/test/distro-detection.test.ts)


## Follow-up security tracking

The legacy status credential disclosure has been recorded in [Interested-Deving-1896/penguins-eggs#38](https://github.com/Interested-Deving-1896/penguins-eggs/issues/38). A proposed remediation is available in [draft PR #39](https://github.com/Interested-Deving-1896/penguins-eggs/pull/39): it removes the credential panel from the status component and adds a dependency-free Node.js regression test plus an isolated workflow. The focused regression workflow passed ([run #1](https://github.com/Interested-Deving-1896/penguins-eggs/actions/runs/48365127312)). The PR remains open/draft; repository-wide CI is still blocked by the missing pnpm lockfile entry for `@oclif/plugin-version@2.2.36` and other existing validator failures. Until the remediation is reviewed/merged and broader validation is available, `eggs status` remains blocked from a shared Suite diagnostics adapter.
