# Generation Process Envelope v1

**Status:** fixture-tested envelope and event-stream validators; no process launcher or backend implementation exists.

This protocol slice defines data envelopes only. It does not specify transport framing, start either backend, invoke a shell, or enable execution. The initial operation allowlist is intentionally limited to `identity` and `diagnostics`; neither operation is approved for a real backend until its side effects and output sensitivity have been reviewed.

## Request

Every request binds an explicit operation to the backend identity pinned in `config/generation-backends.json`. A request includes protocol version, request ID, backend ID, source repository, immutable source revision, operation, and strict-JSON parameters.

Unknown, mutating, or arbitrary command operations are rejected. Revisions must be full lowercase 40- or 64-character Git object IDs. Parameters are isolated snapshots; non-finite floats, tuples, custom objects, and non-string object keys are rejected.

## Response and events

Responses repeat the exact request ID and pinned backend identity. A response is either successful with an object result and null error, or failed with null result and a structured error. Unexpected fields, identity mismatches, mixed success/error payloads, invalid error codes, and non-JSON values are rejected.

Events carry the same identity plus a positive integer sequence number. The stateful validator requires `started` first, contiguous sequence numbers, zero or more `progress` events, and exactly one terminal `completed` or `failed` event. Replays, gaps, repeated starts, and post-terminal events are rejected. The stream validator snapshots the request identity at construction; subsequent caller mutation of the original request mapping cannot retarget the stream.

## Explicit non-capabilities

These validators do not launch processes, select executables, inspect the host, validate binary provenance, sanitize an operating-system environment, capture stdout/stderr, enforce timeouts, terminate process groups, cancel operations, or redact secrets. They are **not a process supervisor and not a runtime adapter**.

Real backend probes remain disabled until executable pinning, argument-array invocation without a shell, minimal environment, bounded output/redaction, timeout/cancellation, side-effect review, and disposable-VM acceptance are implemented and verified.
