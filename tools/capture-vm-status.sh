#!/usr/bin/env bash
# Run from a prepared upstream checkout, using the Linux quickstart toolchain.
set -euo pipefail

upstream=dbdb125edbdf2cc83344669cd50f8c07d723668a
test "$(git rev-parse HEAD)" = "$upstream"
output=$(realpath -m "${1:?supply an empty output directory}")
mkdir -p "$output"
test -z "$(ls -A "$output")"
export VM_NAME=sdk-status
export LOCAL_STACK=0
export TEST_VM_TIMEOUT=900
export TEST_VM_ROOTFS_URL=https://cloud-images.ubuntu.com/releases/server/26.04/release-20261108/ubuntu-26.04-server-cloudimg-amd64.img
export TEST_VM_ROOTFS_SHA256=7b90593f5532b49b7e3fe3d2743f0d1f0d822e5b07cebcd8e00c0df8069ecab9
test ! -e "build/test-vm/vms/$VM_NAME"

make -j"$(nproc)"
make -j"$(nproc)" shirudo-build
export PATH="$PWD:$PWD/tools/shirudo-build:$PATH"

guest() {
    VM_SSH_COMMAND="$1" make --no-print-directory -s -C testing vm-ssh
}

capture() {
    local name=$1 command=$2
    guest "$command" > "$output/$name.tmp"
    jq -e --arg host "$VM_NAME" '.schema == 1 and .host == $host and .is_target' \
        "$output/$name.tmp" >/dev/null
    mv "$output/$name.tmp" "$output/$name.json"
}

trap 'make -C testing vm-stop VM_NAME="$VM_NAME" >/dev/null || true' EXIT
make -C testing vm VM_NAME="$VM_NAME" </dev/null
capture target-boot 'shirudo-runtime status --json'
capture target-inventory 'shirudo-runtime status --json --include-system --include-eventlog'

# The quickstart fixture attaches a no-op program to do_nanosleep.
keys="${TEST_VM_HOST_PRIVATE_DIR:-/tmp/shirudo-test-vm-private-$(id -u)}/operator-keys/keys"
shirudo build testing/fixtures/basic.bpf.c --keys-dir "$keys" \
    --vmlinux vendor/linux/vmlinux.h -o sdk-basic.upatch
digest=$(shirudo upatch info --json sdk-basic.upatch | jq -er .payload_sha256)
shirudo build --unload basic --payload-sha256 "$digest" --keys-dir "$keys" \
    -o sdk-basic.unload.upatch
guest 'shirudo-runtime upatch load /workspace/shirudo/sdk-basic.upatch'
capture target-loaded 'shirudo-runtime status --json --include-eventlog'
guest 'shirudo-runtime upatch unload /workspace/shirudo/sdk-basic.unload.upatch'
capture target-unloaded 'shirudo-runtime status --json --include-eventlog'
