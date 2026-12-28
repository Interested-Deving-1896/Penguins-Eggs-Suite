# Fake Backend Orchestration Contract

## Purpose

The Suite orchestration layer binds one explicitly selected generation backend to
its immutable repository and revision identity. This increment adds deterministic
contract tests using in-memory fake adapters only.

## Safety boundary

- The orchestrator accepts adapter factories by explicit backend ID. It does not
  import modules by name, discover plugins, spawn processes, connect to hosts, or
  load either real generation.
- There is no default backend and no cross-generation fallback. A missing selected
  adapter, identity mismatch, or planning failure is an error.
- Adapter identity and every returned plan must match the registry's repository
  and immutable source revision.
- Plans must declare `dry_run: true` and `execution_allowed: false`.
- The orchestration `execute` entry point always raises
  `ExecutionUnavailable`. Cancellation, health and event streaming are not added.
- Fake adapters are test fixtures, not runtime implementations or evidence of
  backend capability support.

## Contract-conformance coverage

The fake suite verifies explicit routing, missing-backend refusal, unknown-ID
refusal, immutable identity binding, deterministic planning, failure propagation,
no implicit fallback, rejection of executable plans, and unconditional execution
refusal. Tests do not prove real-backend compatibility, host safety, legal
provenance, dependency closure, feed trust, or release readiness.

Run with:

```sh
python -m unittest discover -s tests -v
```

## Next gated stages

Real adapters require separate generation-specific implementation and review,
source/license/dependency clearance, host/environment threat modelling, rollback
design, and explicit authorization before any isolated real-backend acceptance
test. No such gate is changed by this contract.
