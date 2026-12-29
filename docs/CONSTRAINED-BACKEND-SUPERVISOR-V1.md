# Constrained backend process supervisor v1

The supervisor is a deliberately narrow POSIX process runner for future
read-only `identity` and `diagnostics` probes. It is not a general command
runner and it does not enable either generation backend.

## Enforced at the application boundary

- The backend id, source repository, and full source revision must match the
  selected registry identity and immutable process policy. The exact policy
  object must also be present in the caller's explicit per-backend allowlist;
  altered executable, argv, cwd, or environment settings are rejected.
- The executable and working directory must be absolute paths; the executable
  must be a regular executable file and the working directory a directory.
- The command is an argv vector with a fixed executable, `shell=False`, and
  no shell interpolation.
- The child receives no inherited environment. Only explicitly configured
  `LANG`, `LC_ALL`, and `TZ` entries are accepted.
- stdin is one bounded JSON request. stdout is drained concurrently and capped
  at 1 MiB by default; stderr is drained and capped at 64 KiB by default but
  discarded. Child stderr is never returned in errors or persisted.
- The default wall-clock limit is five seconds (maximum policy limit: 30
  seconds). A timeout or output-limit violation kills the process group.
- stdout must contain exactly one newline-terminated UTF-8 JSON response and
  pass the v1 response identity and status validator.

## Explicit limitations

This implementation currently supports POSIX only. It does not provide
filesystem, network, syscall, CPU, memory, privilege, or namespace isolation.
A child process can still access resources available to its OS identity.
Process-group termination is best-effort for descendants that deliberately
escape their process group. This is therefore not a substitute for a verified
disposable VM or a hardened OS sandbox.

No real `coa`, `oa`, `eggs`, installer, package manager, mount helper, or
host-mutating command is configured or invoked. The tests use only temporary
fixture executables. No backend capability is considered runtime-supported
because this supervisor and its contract tests pass.

## Still required before any real backend probe

1. Review and pin the exact executable artifact and its complete dependency
   closure; a source revision alone does not pin a built executable.
2. Establish the verified disposable VM execution environment, with no host
   mounts, credentials, privileged device access, or production network path.
3. Add OS-level resource and syscall restrictions and validate cancellation,
   descendant cleanup, and hostile-output behavior in that VM.
4. Complete provenance/licensing and side-effect review for each candidate
   operation before enabling even a read-only probe.
