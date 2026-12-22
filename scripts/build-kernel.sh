#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
case "${1:-}" in ''|--prepare-only) ;; *) echo 'Usage: build-kernel.sh [--prepare-only]' >&2; exit 2;; esac
for tool in make gcc g++ aarch64-linux-gnu-gcc bsdtar curl patch sha512sum flock; do
    command -v "$tool" >/dev/null || { echo "Missing: $tool" >&2; exit 1; }
done
export BUILD="$repo/build/thunder" DEVICE=xiaomi-thunder
src="$BUILD/$DEVICE/kernel-src"
marker="$src/.light-inputs.sha256"
patches=(
    "$repo/kernel/patches/0001-fix-smi-probe-order-and-bounds.patch"
    "$repo/kernel/patches/0002-mt6359-shared-dacl.patch"
    "$repo/kernel/patches/0003-mtk-gauge-symmetric-ui-steps.patch"
)
expected=$(cat "$repo/kernel/configs/light-4.19.325.config" "${patches[@]}" | sha256sum | cut -d' ' -f1)
if [[ -d "$src" ]]; then
    [[ -f "$marker" && $(cat "$marker") = "$expected" ]] || {
        echo "Existing source has no matching preparation marker: $src" >&2
        echo 'Move it aside before preparing again. Nothing was removed.' >&2; exit 1;
    }
else
    PREPARE_ONLY=1 bash "$repo/vendor/thunder-os/tools/build-kernel.sh"
    for file in "${patches[@]}"; do
        patch -p1 --forward -d "$src" < "$file"
    done
    cp "$repo/kernel/configs/light-4.19.325.config" "$src/out/.config"
    make -C "$src" O=out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
        HOSTCC=gcc HOSTCXX=g++ olddefconfig
    printf '%s\n' "$expected" > "$marker"
fi
if [[ ${1:-} = --prepare-only ]]; then
    printf 'Prepared patched source: %s\n' "$src"
    exit 0
fi
REBUILD=1 PREPARE_ONLY=0 bash "$repo/vendor/thunder-os/tools/build-kernel.sh"
