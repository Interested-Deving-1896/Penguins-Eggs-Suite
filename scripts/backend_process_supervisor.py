"""Constrained POSIX supervisor for explicitly pinned, read-only backend probes.

This is process containment at the application boundary, not an OS sandbox.
It does not restrict a child process's network or filesystem access; real
backend execution remains disabled until a verified disposable VM is available.
"""
from __future__ import annotations

import hashlib
import json
import os
import selectors
import signal
import stat
import subprocess
import time
from dataclasses import dataclass
from typing import Mapping, Sequence

from backend_process_protocol import ProtocolError, make_request, validate_response

_MAX_REQUEST_BYTES = 1024 * 1024
_MAX_STDOUT_BYTES = 1024 * 1024
_MAX_STDERR_BYTES = 64 * 1024
_ALLOWED_ENV = frozenset({"LANG", "LC_ALL", "TZ"})


class SupervisorError(RuntimeError):
    """A policy, launch, timeout, or protocol failure; never includes child output."""


@dataclass(frozen=True)
class BackendProcessPolicy:
    backend_id: str
    source_repository: str
    source_revision: str
    executable: str
    executable_sha256: str
    working_directory: str
    argv: tuple[str, ...] = ()
    environment: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class SupervisorLimits:
    timeout_seconds: float = 5.0
    stdout_bytes: int = _MAX_STDOUT_BYTES
    stderr_bytes: int = _MAX_STDERR_BYTES


def _validate_policy(policy: BackendProcessPolicy, backend: Mapping[str, object],
                     limits: SupervisorLimits) -> tuple[str, str, list[str], dict[str, str]]:
    if os.name != "posix":
        raise SupervisorError("the v1 supervisor currently supports POSIX only")
    expected = {
        "id": policy.backend_id,
        "source_repository": policy.source_repository,
        "source_commit": policy.source_revision,
    }
    for key, value in expected.items():
        if backend.get(key) != value:
            raise SupervisorError("configured backend identity does not match the pinned registry")
    executable = policy.executable
    cwd = policy.working_directory
    if not os.path.isabs(executable) or not os.path.isabs(cwd):
        raise SupervisorError("executable and working directory must be absolute paths")
    if len(policy.executable_sha256) != 64 or any(ch not in "0123456789abcdef" for ch in policy.executable_sha256):
        raise SupervisorError("executable SHA-256 must be 64 lowercase hexadecimal characters")
    try:
        executable_stat = os.stat(executable, follow_symlinks=False)
        cwd_stat = os.stat(cwd, follow_symlinks=False)
    except OSError as exc:
        raise SupervisorError("configured executable or working directory is unavailable") from exc
    if not stat.S_ISREG(executable_stat.st_mode) or not os.access(executable, os.X_OK):
        raise SupervisorError("configured executable must be a regular executable file")
    digest = hashlib.sha256()
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(executable, flags)
        with os.fdopen(descriptor, "rb") as artifact:
            opened_stat = os.fstat(artifact.fileno())
            if not stat.S_ISREG(opened_stat.st_mode) or (opened_stat.st_dev, opened_stat.st_ino) != (executable_stat.st_dev, executable_stat.st_ino):
                raise SupervisorError("executable changed while its artifact identity was checked")
            for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise SupervisorError("configured executable artifact could not be hashed") from exc
    if digest.hexdigest() != policy.executable_sha256:
        raise SupervisorError("configured executable SHA-256 does not match its approved pin")
    if not stat.S_ISDIR(cwd_stat.st_mode):
        raise SupervisorError("configured working directory must be a directory")
    if not (0 < limits.timeout_seconds <= 30):
        raise SupervisorError("timeout must be greater than zero and at most 30 seconds")
    if not (1 <= limits.stdout_bytes <= _MAX_STDOUT_BYTES):
        raise SupervisorError("stdout limit is outside the permitted range")
    if not (1 <= limits.stderr_bytes <= _MAX_STDERR_BYTES):
        raise SupervisorError("stderr limit is outside the permitted range")
    argv = [executable]
    for arg in policy.argv:
        if type(arg) is not str or "\x00" in arg:
            raise SupervisorError("argv entries must be NUL-free strings")
        argv.append(arg)
    env: dict[str, str] = {}
    for key, value in policy.environment:
        if key not in _ALLOWED_ENV or key in env or type(value) is not str or "\x00" in value:
            raise SupervisorError("environment contains an unsupported or duplicate entry")
        env[key] = value
    return executable, cwd, argv, env


def _kill_group(process: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run_read_only_probe(
    backend: Mapping[str, object],
    policy: BackendProcessPolicy,
    *,
    allowed_policies: Mapping[str, BackendProcessPolicy],
    request_id: str,
    operation: str = "identity",
    parameters: dict | None = None,
    limits: SupervisorLimits = SupervisorLimits(),
) -> dict:
    """Run one pinned identity/diagnostics request and validate its sole JSON response.

    The child receives only a small explicit environment, one JSON line on stdin,
    and no shell. stdout/stderr are drained concurrently with hard byte limits.
    stderr is deliberately discarded and never returned or persisted.
    """
    if type(allowed_policies) is not dict or allowed_policies.get(policy.backend_id) != policy:
        raise SupervisorError("process policy is not in the exact executable allowlist")
    executable, cwd, argv, env = _validate_policy(policy, backend, limits)
    request = make_request(
        dict(backend), request_id=request_id, operation=operation, parameters=parameters
    )
    payload = json.dumps(request, ensure_ascii=False, allow_nan=False,
                         separators=(",", ":")).encode("utf-8") + b"\n"
    if len(payload) > _MAX_REQUEST_BYTES:
        raise SupervisorError("request exceeds the maximum input size")

    try:
        process = subprocess.Popen(
            argv,
            executable=executable,
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            close_fds=True,
            start_new_session=True,
            bufsize=0,
        )
    except OSError as exc:
        raise SupervisorError("configured probe process could not be started") from exc

    assert process.stdin is not None and process.stdout is not None and process.stderr is not None
    selector = selectors.DefaultSelector()
    stdout = bytearray()
    stderr_size = 0
    input_view = memoryview(payload)
    deadline = time.monotonic() + limits.timeout_seconds
    try:
        os.set_blocking(process.stdin.fileno(), False)
        os.set_blocking(process.stdout.fileno(), False)
        os.set_blocking(process.stderr.fileno(), False)
        selector.register(process.stdin, selectors.EVENT_WRITE, "stdin")
        selector.register(process.stdout, selectors.EVENT_READ, "stdout")
        selector.register(process.stderr, selectors.EVENT_READ, "stderr")
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SupervisorError("probe timed out")
            events = selector.select(min(remaining, 0.1))
            for key, _ in events:
                stream = key.fileobj
                kind = key.data
                if kind == "stdin":
                    try:
                        written = os.write(stream.fileno(), input_view[:65536])
                    except BrokenPipeError:
                        written = len(input_view)
                    input_view = input_view[written:]
                    if not input_view:
                        selector.unregister(stream)
                        stream.close()
                else:
                    chunk = os.read(stream.fileno(), 65536)
                    if not chunk:
                        selector.unregister(stream)
                        stream.close()
                    elif kind == "stdout":
                        if len(stdout) + len(chunk) > limits.stdout_bytes:
                            raise SupervisorError("probe stdout exceeded its byte limit")
                        stdout.extend(chunk)
                    else:
                        stderr_size += len(chunk)
                        if stderr_size > limits.stderr_bytes:
                            raise SupervisorError("probe stderr exceeded its byte limit")
            if process.poll() is not None and not events:
                # Continue until both output pipes reach EOF; descendants holding
                # inherited descriptors remain subject to the same deadline.
                continue
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SupervisorError("probe timed out")
        return_code = process.wait(timeout=remaining)
        if return_code != 0:
            raise SupervisorError("probe exited unsuccessfully")
        # The leader may exit successfully while a forked descendant closes all
        # inherited pipes and keeps running in this session. Retire the entire
        # process group before accepting the response so the probe cannot leave
        # background work behind after an apparently successful completion.
        _kill_group(process)
    except (OSError, subprocess.TimeoutExpired) as exc:
        _kill_group(process)
        raise SupervisorError("probe I/O or shutdown failed") from exc
    except SupervisorError:
        _kill_group(process)
        raise
    finally:
        selector.close()
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream and not stream.closed:
                stream.close()
        if process.poll() is None:
            _kill_group(process)
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass

    try:
        if stdout.count(b"\n") != 1 or not stdout.endswith(b"\n"):
            raise SupervisorError("probe must emit exactly one newline-terminated JSON response")
        response = json.loads(stdout[:-1].decode("utf-8"), parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise SupervisorError("probe stdout is not strict UTF-8 JSON") from exc
    try:
        return validate_response(response, request)
    except ProtocolError as exc:
        raise SupervisorError("probe response failed protocol validation") from exc
