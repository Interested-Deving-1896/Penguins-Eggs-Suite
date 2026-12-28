# Read-only Diagnostic Snapshot Contract

## Scope

`scripts/diagnostic_snapshot.py` is a pure parser for caller-supplied
`os-release` text. It does not open `/etc/os-release`, inspect the host,
invoke `uname`, execute a backend, or infer a distribution family. CI must
use fixtures. A future adapter must separately establish its own read-only
input boundary and authorization.

## DTO policy

The normalized DTO contains only:

- distribution `ID`, `ID_LIKE`, `NAME`, `VERSION_ID`,
  `VERSION_CODENAME`, and `PRETTY_NAME`;
- an optional caller-supplied architecture identifier;
- explicit status, source, limitations, and negative assertions that the
  parser did not inspect the host and did not include secrets.

All other keys are discarded. Passwords, tokens, private keys, arbitrary
configuration, URLs, environment dumps and unrestricted backend status output
must not be copied into the DTO. The parser rejects malformed/duplicate keys,
control characters, invalid identifiers, overlong input and invalid quoting.
It parses values as data; it never evaluates shell syntax or substitutions.

## Non-claims

A valid DTO means only that supplied text was parsed under this allowlist. It
does not prove the text came from a host, establish distro family or hardware
architecture, verify runtime compatibility, establish generation parity, or
qualify any capability. The registry remains `unverified`; the orchestration
execution boundary remains disabled.

## Tests

Run:

```sh
python -m unittest discover -s tests -p 'test_diagnostic_snapshot.py' -v
```

The tests use synthetic strings only. They do not read host files or execute
either Penguins-Eggs generation.
