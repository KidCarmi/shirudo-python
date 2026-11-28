#!/usr/bin/env bash
# Capture with an authentic static Shirudo Linux binary. Host key material and
# hostnames are hidden by disposable mount and hostname namespaces.
set -euo pipefail
binary=$(realpath "${1:?supply a static Shirudo binary}")
output=$(realpath -m "${2:?supply an empty output directory}")
mkdir -p "$output"
test -z "$(ls -A "$output")"

sudo prlimit --memlock=unlimited:unlimited \
    unshare --mount --propagation private --uts bash -euc '
        mount -t tmpfs -o nosuid,nodev,noexec,mode=0755 tmpfs /var/lib
        hostname sdk-uninitialized
        "$1" status --json > "$2/uninitialized.json"
        hostname sdk-operator
        "$1" genkey
        "$1" status --json > "$2/operator.json"
    ' bash "$binary" "$output"
jq -e '.host == "sdk-uninitialized" and .is_operator == false' "$output/uninitialized.json"
jq -e '.host == "sdk-operator" and .is_operator == true' "$output/operator.json"
