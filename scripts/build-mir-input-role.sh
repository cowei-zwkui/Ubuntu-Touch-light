#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
sdk=${MIR_SDK:-$repo/build/mir-sdk}
output=${OUTPUT:-$repo/build/liblight-mir-input-role.so}
if [[ $(uname -m) = aarch64 ]]; then default_cxx=g++; else default_cxx=aarch64-linux-gnu-g++; fi
cxx=${CXX:-$default_cxx}
command -v "$cxx" >/dev/null || { echo "Missing C++ compiler: $cxx" >&2; exit 1; }
[[ -f "$sdk/usr/include/mir1server/mir/scene/surface_creation_parameters.h" ]] || {
    echo 'Run scripts/fetch-mir-sdk.py or set MIR_SDK to the matching extracted SDK.' >&2; exit 1;
}
glm=${GLM_INCLUDE_DIR:-/usr/include}
[[ -f "$glm/glm/glm.hpp" ]] || { echo 'Install libglm-dev or set GLM_INCLUDE_DIR.' >&2; exit 1; }
xkb=${XKB_INCLUDE_DIR:-/usr/include}
[[ -f "$xkb/xkbcommon/xkbcommon.h" ]] || { echo 'Install libxkbcommon-dev or set XKB_INCLUDE_DIR.' >&2; exit 1; }
mkdir -p "$repo/build/include" "$(dirname "$output")"
# Expose only architecture-independent GLM headers, not host glibc headers.
if [[ ! -e "$repo/build/include/glm" ]]; then ln -s "$glm/glm" "$repo/build/include/glm"; fi
if [[ ! -e "$repo/build/include/xkbcommon" ]]; then ln -s "$xkb/xkbcommon" "$repo/build/include/xkbcommon"; fi
includes=(-I"$repo/build/include")
for part in mir1server mir1common mir1core mir1platform mir1renderer mir1client; do
    includes+=(-I"$sdk/usr/include/$part")
done
"$cxx" "$@" -std=c++14 -O2 -fPIC -shared "${includes[@]}" \
    -ffile-prefix-map="$sdk=mir-sdk" -fmacro-prefix-map="$sdk=mir-sdk" \
    -ffile-prefix-map="$repo=." -fmacro-prefix-map="$repo=." \
    "$repo/compat/light-mir-input-role.cpp" -o "$output" -ldl -pthread
sha256sum "$output"
