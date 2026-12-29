# Backend process event-stream validation

The v1 envelope validator checks each event independently. Consumers that
receive more than one event must additionally enforce stream ordering and
lifecycle state. `scripts/backend_process_event_stream.py` provides that
stateful, in-memory check.

## Accepted lifecycle

- The first event must be `started`, with sequence 1.
- Zero or more `progress` events may follow.
- Exactly one terminal event, `completed` or `failed`, ends the stream.
- Sequence values must be contiguous and strictly increasing.
- Every event remains bound to the request's backend ID, repository and
  immutable source revision.
- Replays, gaps, repeated `started` events, and any event after a terminal
  event are rejected.

The validator accepts event objects supplied by a caller; it does not read a
process pipe or manage a child process. It is not a process supervisor, timeout
or cancellation mechanism, output redactor, sandbox, provenance verifier, or
authorization mechanism. It does not execute either generation backend.
Backend capability status remains unverified.
