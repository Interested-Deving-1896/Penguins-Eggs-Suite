# Generation Process Envelope v1

**Status:** fixture-tested envelope validator; no process launcher or backend implementation exists.

This protocol slice defines data envelopes only. It does not specify transport framing, start either backend, invoke a shell, or enable execution. The initial operation allowlist is intentionally limited to `identity` and `diagnostics`; neither operation is yet approved for a real backend until its side effects and output sensitivity have been reviewed.

## Request

Every request binds an explicit operation to the backend identity already pinned in `config/generation-backends.json`.

```json
{
  "protocol_version": "v1",
  "request_id": "suite-req-001",
  "backend_id": "next",
  "source_repository": "Interested-Deving-1896/oa-tools",
  "source_revision": "665afd89b7d77f2c8033654a0ff2a54ddf9005a0",
  "operation": "identity",
  "parameters": {}
}
```

Rules:

- No implicit backend selection or cross-generation fallback.
- Revision must be a full lowercase 40- or 64-character Git object ID.
- Unknown, mutating, or arbitrary command operations are rejected.
- Parameters must be strict JSON values; non-finite floats, tuples, custom objects, and non-string object keys are rejected.
- The request is an isolated snapshot; later caller mutation cannot change it.

## Response

Responses must repeat the exact request ID and pinned backend identity. A response is either successful with an object result and null error, or failed with null result and a structured error.

```json
{
  "protocol_version": "v1",
  "request_id": "suite-req-001",
  "backend_id": "next",
  "source_repository": "Interested-Deving-1896/oa-tools",
  "source_revision": "665afd89b7d77f2c8033654a0ff2a54ddf9005a0",
  "status": "ok",
  "result": {"version": "fixture-only"},
  "error": null
}
```

Unexpected fields, identity mismatches, mixed success/error payloads, invalid error codes, and non-JSON values are rejected.

## Events

Events carry the same request and backend identity plus a positive, integer sequence number. The only event types are `started`, `progress`, `completed`, and `failed`. Event payloads are strict JSON objects. Sequence ordering and terminal-event policy must be enforced by a future process supervisor.

## Implementation

- `scripts/backend_process_protocol.py` implements strict request creation and response/event validation.
- `tests/test_backend_process_protocol.py` exercises identity binding, read-only operation allowlisting, strict JSON snapshots, response exclusivity, event sequencing, and rejection of arbitrary command fields.
- Tests use the pinned registry and in-memory fixture envelopes only.

## Explicit non-capabilities

This increment does not launch a process, select an executable, inspect the host, validate binary provenance, sanitize an operating-system environment, capture stdout/stderr, enforce timeouts, terminate process groups, cancel operations, or redact secrets. It is therefore **not a process supervisor and not a runtime adapter**.

A future supervisor must separately implement executable pinning, argument-array invocation without a shell, minimal environment inheritance, output limits/redaction, timeouts, cancellation, and disposable-VM acceptance. Real backend probes remain disabled until those controls and each probe's side-effect profile are reviewed.
