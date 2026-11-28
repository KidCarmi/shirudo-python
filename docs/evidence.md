# Status capture evidence

The JSON files in `tests/fixtures/upstream/` are stdout from the upstream
binary. The capture commands gave each disposable environment a public test
hostname before running Shirudo. The files retain the producer's original
bytes, including its trailing newline. The nearby `target-ok.json` fixture
is a synthetic excerpt.

## Producer and environment

The compatibility baseline is
[`shirudo-dev/shirudo@dbdb125`](https://github.com/shirudo-dev/shirudo/tree/dbdb125edbdf2cc83344669cd50f8c07d723668a).
The `version_id` in a report identifies a binary build. Source provenance is
recorded separately because a build ID can vary across package and VM builds.

The packaged binary came from artifact `15233157097` of the upstream
[package build](https://github.com/shirudo-dev/shirudo/actions/runs/46070930160).
The capture workflow verified the package ZIP's SHA-256
(`832ccb6cd6a0516508ff7e95d1de4270fe55527a824c37efbc62a57e7449c069`),
extracted the static `/usr/bin/shirudo` from the target Debian package and
ran it on an ephemeral x86-64 Linux runner.

| Report | Observation | SHA-256 of raw JSON |
| --- | --- | --- |
| [uninitialized.json](../tests/fixtures/upstream/uninitialized.json) | Before initialization, both role flags were false. The producer reported `lsm-off`, seven conditions, unreachable TPM and null counters. | `ac3fa24c138b3e19ec829644742a1a6816162f9ca0673b9413be46d89a25ff6d` |
| [operator.json](../tests/fixtures/upstream/operator.json) | After upstream `genkey`, the host reported both role flags true and `lsm-off`. The primary certificate existed on disk while the BPF keyring was absent. | `2deb7a82b637a658b9011158998eb8395050025ccd7c6189472640c8624f15a1` |
| [target-boot.json](../tests/fixtures/upstream/target-boot.json) | Initialized guest with sealed keyrings, active config and an initrd-bound register. All seven conditions were `OK`. | `81a0d63a37d24e1b635d299a7ca17f4450919abd5be24f89f0d387fc31224d33` |
| [target-inventory.json](../tests/fixtures/upstream/target-inventory.json) | The same guest with `--include-system --include-eventlog`. Inventory contains 2,527 kernel configuration entries and the log contains one init event. | `a13ce673c1eea2f1641d8801c5d7017307fcfef04dc05a4bbbfd8938506c624c` |
| [target-loaded.json](../tests/fixtures/upstream/target-loaded.json) | Signed no-op `basic` loaded at `fentry/do_nanosleep` with zero maps. The producer reported a changed chain and recorded the load as the second event. | `7c594edd894cce8c5e9b40e7769f250e1b551d3ffdcfe6cf41d25bcdea6daf91` |
| [target-unloaded.json](../tests/fixtures/upstream/target-unloaded.json) | Zero loaded upatches after the signed unload. The third event names the same payload, and the producer reports a third distinct chain value. | `bbe08d5c0cb2b3450d50c7dd61dd513a31fa5e572ba64b8410fa0b1cc8f6b362` |

The [first package job](https://github.com/KidCarmi/shirudo-python/actions/runs/46111887767/job/140877022641)
captured the uninitialized report. An [independent replay](https://github.com/KidCarmi/shirudo-python/actions/runs/46112095146/job/140877662473)
produced identical bytes before key generation and captured the operator
report afterward. The producer uses the signing key for `is_operator` and
any of a certificate, attached LSM or keyring for `is_target`. Applications
should retain both reported values. [Producer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L1522-L1533)

The [VM capture job](https://github.com/KidCarmi/shirudo-python/actions/runs/46111887767/job/140877022436)
booted the official KVM guest with a software TPM. The guest identified
itself as `sdk-status`, Ubuntu 26.04.1 LTS, x86-64, kernel
`7.4-shirudo-ci-20261123`. Its inventory includes disposable guest
machine and boot IDs. Only the four status JSON files were exported.
The VM archive (artifact `15250656377`) has SHA-256
`9dc4bb5a1ae607f3d829463b3c3676b06f0e03310f7f6f78395db1bcb70dbe32`.

Every guest report retained `status: ok`, `tamper_attempts.total: 24` and
`integrity_attempts.total: 0`. Event counts advanced from one to two to
three. In all three states Shirudo returned `chain_matches_eventlog: true`.
The regression tests compare those reported values and event identities.
Cryptographic attestation remains the responsibility of upstream tools.

## Coverage limits

The two observed verdicts were `ok` and `lsm-off`. This evidence covers one
Shirudo revision, an x86-64 software TPM guest, and the upstream no-op BPF
upatch. The run did not produce `tampered`, `degraded`, `init-pending` or
`reboot-pending`. It also leaves hardware TPMs, alternate architectures,
Java and XDP upatches, pending configuration, and configured BPM tree
transitions unverified. Tests using invented documents exercise parser
behavior for inputs outside the capture set.

## Reproduce a capture

The [upstream Linux quickstart](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/Documentation/start/quickstart.rst)
specifies the KVM, software TPM, memlock, build toolchain and guest image
requirements. Use a fresh checkout of the pinned upstream commit and a
disposable Linux VM host. Upstream's CI setup configures the runner's KVM
access, host packages and libguestfs environment.

```sh
# In the upstream checkout, with SDK pointing to this SDK checkout.
testing/vm/kernel-artifact.sh download
KERNEL_CI_ARTIFACT_DIR="$PWD/build/kernel-ci-artifact" .github/scripts/tests.sh setup
. build/vm-toolchain.env
export BPF_VMLINUX_BTF="$PWD/artifacts/bpf-next-kernel-debs/vmlinux.btf"
sudo prlimit --pid "$$" --memlock=unlimited:unlimited
bash "$SDK/tools/capture-vm-status.sh" /tmp/sdk-vm-reports
```

To reproduce the pre-initialization and key-generation probes using a static
upstream target binary, run
`bash "$SDK/tools/capture-package-status.sh" /path/to/shirudo /tmp/sdk-package-reports`
on a disposable Linux host. The script creates private hostname and mount
namespaces and stores the throwaway signing key on tmpfs.

GitHub Actions expires upstream build artifacts. The manual [capture workflow](../.github/workflows/status-evidence.yml)
rebuilds from the pinned source and reuses the static binary from
`build/test-vm/host-bundle-bpf-next-verity/root/usr/local/bin/shirudo`
for these host probes. Its optional `original_package` input also exercises
the original package for as long as upstream retains it.

The VM uses upstream's x86-64 kernel bundle from run `45212180772`
(archive SHA-256 `f3e660ce7b1e0cea8d3d1c19d8f3a75097c8aa9cf1dbc10b7ad81abfa2134a9b`).
The capture script pins the [Ubuntu 26.04 amd64 image from release-20261108](https://cloud-images.ubuntu.com/releases/server/26.04/release-20261108/SHA256SUMS)
by SHA-256 (`7b90593f5532b49b7e3fe3d2743f0d1f0d822e5b07cebcd8e00c0df8069ecab9`).
The upstream builder checks that digest before preparing the image. A new run generates
fresh certificates, measurements and timestamps. Compare field shapes and
state transitions across runs. Use the hashes above to check these exact files.

## Parser memory observations

On Windows with CPython 3.12.0, `tracemalloc` started after allocating the
input recorded a 15,942-byte additional peak for the 2,036-byte uninitialized
report with its trailing whitespace removed. Padding that input to 8 MiB
raised the additional peak to 8,401,280 bytes. A 602,049-byte variant with
an unknown array of 300,001 integers was rejected at 603,138 additional
bytes. These figures describe the measured interpreter and inputs. They
exclude the original input allocation and allocations outside `tracemalloc`.
