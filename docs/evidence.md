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

The uninitialized report was captured in [this package job](https://github.com/KidCarmi/shirudo-python/actions/runs/46111887767/job/140877022641).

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

The VM uses upstream's x86-64 kernel bundle from run `45212180772`
(archive SHA-256 `f3e660ce7b1e0cea8d3d1c19d8f3a75097c8aa9cf1dbc10b7ad81abfa2134a9b`).
The upstream builder checks the distribution's checksum for the Ubuntu 26.04
cloud image. For a replay with a specific image, pass its archived URL and
digest in `TEST_VM_ROOTFS_URL` and `TEST_VM_ROOTFS_SHA256`. A new run generates
fresh certificates, measurements and timestamps. Compare field shapes and
state transitions across runs. Use the hashes above to check these exact files.
