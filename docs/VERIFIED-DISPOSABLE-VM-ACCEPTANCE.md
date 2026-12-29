# Verified disposable VM acceptance profile

Status: **specification only — no VM has been provisioned or verified**.

This profile is the mandatory acceptance gate before any real `oa-tools` or
`penguins-eggs` process is launched by the Suite. The constrained supervisor
is not a sandbox. A privileged BDFS container runner is not an acceptable
substitute for the disposable VM required by the project owner.

## Required trust boundary

The VM must be newly provisioned from a pinned, independently identified base
image for each test session. The VM is disposable and must be destroyed after
the session, including on failure. The host must not share writable paths,
credentials, sockets, devices, or privileged control interfaces with the guest.

The VM profile must record:

- provider and VM identity, provisioner version, host platform, and creation
  and destruction evidence;
- base image publisher, immutable image identifier, image digest/signature,
  OS release, kernel version, architecture, and boot configuration;
- guest firmware/virtualization mode and whether nested virtualization is used;
- vCPU, memory, disk, process, file-descriptor, and wall-clock limits;
- exact network policy and evidence that the policy is enforced;
- immutable artifact-store identity and read-only mount configuration;
- the test-run identifier and the exact backend/operation identity under test.

No credential material may be placed in the guest. Do not mount the host
filesystem, container runtime socket, hypervisor management socket, SSH agent,
cloud metadata endpoint, package-manager credentials, signing keys, or other
host/provider control interfaces.

## Mandatory isolation acceptance tests

A VM is **not accepted** until each test has recorded a reproducible pass:

1. **Freshness and disposal:** create from the pinned image; prove the guest is
   not a reused persistent workspace; destroy it; verify the VM and attached
   writable volumes are absent afterward.
2. **Host separation:** guest cannot enumerate or mount host filesystems,
   access host process namespaces, host devices, host sockets, or hypervisor
   management interfaces.
3. **Credential absence:** inspect environment, files, mounts, process list,
   metadata routes, and guest agent channels; prove no host, CI, GitHub,
   GitLab, cloud, signing, or package credentials are available.
4. **Network deny by default:** deny outbound and inbound traffic by default.
   Prove DNS, metadata, loopback-bound host forwarding, private networks, and
   public endpoints are unreachable except explicitly enumerated test-local
   endpoints. A claimed firewall configuration without negative tests is not
   evidence.
5. **Filesystem boundary:** root filesystem and executable/artifact parents
   are immutable or read-only during verification and launch. Writable paths
   are limited to dedicated per-run scratch storage with quotas; no host bind
   mounts are present.
6. **Privilege and device boundary:** no privileged guest mode, host device
   passthrough, raw block access, mount capability, nested container daemon,
   or unrestricted kernel interface is exposed to the test process.
7. **Syscall and resource boundary:** apply and test syscall policy, unprivileged
   UID/GID, capability drop, seccomp or equivalent, namespaces, CPU/memory/PID/
   file-size/FD limits, and process-tree cleanup. Confirm forbidden syscalls
   and resource exhaustion fail closed.
8. **Artifact integrity:** verify every executable and dependency against a
   signed or otherwise trusted manifest before execution; ensure artifact
   storage and all parent directories remain immutable throughout launch.
9. **Failure cleanup:** force timeout, guest crash, output overflow, and
   cancellation; prove the VM, descendants, scratch data, and writable volumes
   are cleaned up.
10. **Evidence integrity:** retain a redacted machine-readable report with
    image digest, policy version, test results, and log digests. Never retain
    guest secrets or unrestricted child output.

## Acceptance record

The acceptance report must include the test harness source revision, VM image
digest, policy digest, all test outcomes, timestamps, and an independent
verification of destruction. Any missing, skipped, inconclusive, or
environment-dependent test is a failure. Re-run acceptance whenever the base
image, kernel, hypervisor, provisioner, isolation policy, artifact store, or
network policy changes.

## Backend execution gate

Even after VM acceptance, this profile does not authorize real backend
execution. Before a read-only probe, separately require:

- approved per-backend executable and complete dependency-closure manifests;
- exact source revision and file-level provenance/licensing review;
- operation-specific side-effect classification and explicit allowlisting;
- an immutable executable/dependency store and launch-time integrity
  verification;
- a reviewed guest image and a test-local network policy;
- explicit authorization for the specific probe.

Mutating operations, installer/image production, package management, mounts,
remote export, feed/signing changes, publishing, deployment, and production
network access remain disabled absent separate authorization.

## Current disposition

No VM provider or provisioning tool is currently connected to this workstream,
and no disposable VM acceptance test has been run. This document is a testable
specification, not proof that an environment exists or has passed. Keep all
real backend execution disabled.
