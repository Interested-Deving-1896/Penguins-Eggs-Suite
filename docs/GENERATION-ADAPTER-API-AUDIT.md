# Generation Adapter API Audit

**Audit date:** 2026-12-28  
**Suite base:** `main` at `045206b7ccd43ca2d27657207b1007ef94218110a54aea51d8a0078fb4c2fafe`  
**Next-generation source:** `Interested-Deving-1896/oa-tools` at `665afd89b7d77f2c8033654a0ff2a54ddf9005a0`  
**Legacy source:** `Interested-Deving-1896/penguins-eggs` ref `all-features` at `6dec057e70b5069e60e3d8330824e9040a773a75`

## Decision

The two source trees expose materially different runtime architectures and must remain independent backends. This audit records their observed entry points and operation boundaries. It does **not** implement or enable either runtime adapter, import source files, execute backend code, or approve source licensing.

The capability catalog must remain `inventory_status: unverified` with empty capability lists until exact-revision evidence is produced through a reviewed, isolated process. A command's existence is not evidence that it is safe, supported on a given host, or suitable for unattended orchestration.

## Next generation: oa-tools

### Observed architecture

The pinned tree contains two cooperating components:

- `coa`: Go orchestration layer, using Cobra commands. Its entry point is `coa/main.go`; command registration is under `coa/pkg/cmd`.
- `oa`: C execution engine. Its entry point is `oa/src/main.c`, with action implementations including `oa/src/actions/oa-mount.c`, `oa-shell.c`, `oa-umount.c`, and `oa-users.c`.

The Go engine represents a plan as `engine.OAPlan`, containing `[]engine.OATask`. Each task embeds `pilot.Step` and may carry `type`, `opts`, `readonly`, and `pathLiveFs`. The embedded step includes `name`, `description`, `action`, `run_command`, `chroot`, `path`, `src`, `dst`, and user records. `engine.GeneratePlan` serializes this plan to `/tmp/coa/oa-plan.json`.

### Observed command and side-effect boundaries

| Entry point | Observed behavior | Suite classification |
|---|---|---|
| `coa remaster` | Requires root; detects host distro; loads a profile; generates a plan; ensures bootloaders; generates exclusions; launches `oa` with the plan path. | Mutating / privileged; disabled |
| `oa <plan-file>` | Executes task actions from a generated JSON plan; action implementations include mount, shell, unmount, and user operations. | Arbitrary host mutation boundary; disabled |
| `coa sysinstall calamares` / `krill` | Installer orchestration entry point; separate installer implementations are registered below `sysinstall`. | Mutating / privileged; disabled |
| `coa export iso` | Finds a local ISO, opens SSH multiplexing, may remove remote ISO files when clean mode is selected, then transfers with SCP. | Remote mutation / network; disabled |
| `coa adapt` | Runs `xrandr --output ... --auto` for candidate virtual outputs. | Host display mutation; disabled |
| `coa detect` / `coa version` | Command names exist; this audit has not established complete side-effect and output-sensitivity contracts. | Not yet approved as read-only |

The important adapter boundary is not merely the `coa` executable: `coa remaster` delegates to a separate `oa` executable using a plan file whose task schema can contain shell commands and filesystem/device paths. The Suite must never translate an untrusted or merely planned Suite operation directly into an OA task.

## Legacy generation: penguins-eggs

### Observed architecture

The pinned tree is a Node.js / TypeScript application using the Oclif command framework. The executable entry point is `bin/run.js`; the package metadata declares the `eggs` command and Node.js `>=22`. Commands live under `src/commands`. The source tree also contains an `integrations` workspace with its own package metadata, plugin catalog, and tests.

### Observed command and side-effect boundaries

| Entry point | Observed behavior | Suite classification |
|---|---|---|
| `eggs produce` | Creates a live image; command options include clone/encryption modes, recovery, SBOM, distrobuilder export, publication, snapshot, and audit-related switches. The command imports system, filesystem, plugin, and image-building classes. | Mutating / privileged; disabled |
| `eggs calamares` | Can install/remove Calamares and dependencies, configure policies, and configure the installer. | Mutating / privileged; disabled |
| `eggs adapt` | Runs `xrandr` against virtual outputs. | Host display mutation; disabled |
| `eggs status` | Calls the legacy information component. Its full output and credential-redaction behavior are not accepted as safe for Suite exposure by this audit. | Read-only intent, output sensitivity unverified |
| `eggs setup install` / `purge` | Setup commands exist in the command tree. | Host package/filesystem mutation; disabled |

The legacy CLI is not a wrapper around the next-generation Go/C engine. Its command model, plugin system, dependencies, lifecycle, and runtime assumptions are distinct. The adapter must preserve this separation rather than treating similarly named commands as interchangeable.

## Cross-generation operation mapping

No direct operation equivalence is approved by this audit.

| Suite concept | Next-generation evidence | Legacy evidence | Current disposition |
|---|---|---|---|
| Image production | `coa remaster` → generated OA task plan → `oa` | `eggs produce` → TypeScript classes and plugins | Separate backend-specific implementations required |
| Installer configuration | `coa sysinstall` with Calamares/Krill paths | `eggs calamares` | Similar domain, different semantics; no shared execution mapping |
| Host adaptation | `coa adapt` | `eggs adapt` | Both change display state; not a safe discovery operation |
| Status / diagnostics | `coa detect` exists; output contract not audited | `eggs status` delegates to legacy information component | No status output may be surfaced until redaction and stability are tested |
| Artifact export | `coa export iso` uses SSH/SCP and optional remote cleanup | Legacy produce options include several export/publication integrations | Keep outside generic operation execution; separately authorize any network or remote write |

## Adapter design requirements

The first real adapter increment should be a **read-only, versioned process protocol**, not a direct import of either runtime into the Suite Python control plane.

1. **Immutable identity:** adapter metadata must match the repository and commit SHA in `config/generation-backends.json`. A branch name, tag, version string, or mutable checkout is insufficient.
2. **Separate launchers:** use distinct next and legacy launchers with explicit executable paths, pinned working directories, and per-generation protocol versions. No fallback between them.
3. **Argument safety:** invoke processes with argument arrays, never shell interpolation. Do not accept arbitrary command strings, arbitrary OA task JSON, arbitrary paths, or arbitrary environment variables from a Suite request.
4. **Read-only bootstrap:** initially expose only version/build identity and a narrowly allowlisted diagnostics operation after source-level review. Do not assume `detect` or `status` is safe until outputs and side effects are tested.
5. **Secret isolation:** use a minimal environment allowlist; never inherit connector tokens, CI secrets, SSH agent state, cloud credentials, or unrelated host environment variables. Redact stdout/stderr before persistence or event publication.
6. **Resource controls:** define timeout, output-size limits, process-group termination, cancellation semantics, and structured event envelopes before adding a mutating operation.
7. **Authorization separation:** planning is not authorization. Mutating operations need a distinct approval object bound to the exact plan digest, backend identity, operation, parameters, and target environment.
8. **No implicit elevation:** adapters must not invoke `sudo`, setuid helpers, package managers, mounts, SSH/SCP, network publication, or privileged helper services as part of discovery.
9. **Disposable acceptance environment:** build and test each backend only in a verified disposable VM with snapshots and rollback evidence. A privileged container runner is not an equivalent substitute.
10. **Independent conformance:** test each backend against its own operation contract first. Add a shared semantic mapping only where behavior, preconditions, side effects, and rollback are demonstrably equivalent.

## Work deliberately not performed

- No source repository was cloned into or imported into the Suite.
- No backend executable, script, package manager, installer, mount, or host command was run.
- No source branch, upstream repository, feed, signing key, credential, release, or deployment was changed.
- No capability was marked supported.
- No source license or provenance gate was waived.

## Next implementation sequence

1. Add static protocol schemas and fixture-only tests for version, identity, diagnostics, error, and event envelopes.
2. Implement a process supervisor that can only launch explicitly registered, pinned executables in a controlled environment; test it with harmless fake child processes.
3. Add source-specific read-only probes only after each probe's side effects and output sensitivity are reviewed.
4. Establish the verified disposable-VM runner and capture build, isolation, cancellation, and rollback evidence.
5. Only then design individually authorized mutating operations and backend-specific conformance suites.

The runtime adapter status remains **not implemented**. This document is an API and safety-boundary audit, not runtime interoperability evidence.
