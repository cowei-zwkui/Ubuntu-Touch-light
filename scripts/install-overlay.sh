#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Offline tree only. Does not enable services or deploy to a phone.
set -euo pipefail
[[ $# = 1 && $1 = /* ]] || { echo 'Usage: sudo install-overlay.sh /absolute/UT/root' >&2; exit 2; }
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
target=$(realpath -e -- "$1")
[[ $EUID = 0 && $target != / ]] || { echo 'Requires root and an offline target other than /' >&2; exit 1; }
[[ -f "$target/etc/os-release" ]] && grep -q '^ID=ubuntu$' "$target/etc/os-release" && \
    grep -q '^VARIANT_ID=touch$' "$target/etc/os-release" || { echo 'Not an Ubuntu Touch rootfs' >&2; exit 1; }
for sub in dev proc sys run; do
    [[ ! -L "$target/$sub" ]] && ! mountpoint -q "$target/$sub" || {
        echo "Refusing a live/mounted or symlinked $sub" >&2; exit 1;
    }
done
# Do not follow an external OS-release link or a path that would escape the target.
resolved=$(realpath -e "$target/etc/os-release")
[[ $resolved = "$target/"* ]] || { echo 'os-release escapes target' >&2; exit 1; }
for path in etc usr usr/local usr/local/sbin usr/local/lib/light/liblight-mir-input-role.so; do
    resolved=$(realpath -m "$target/$path")
    [[ $resolved = "$target/"* ]] || { echo "Target path escapes rootfs: $path" >&2; exit 1; }
done
expected=$(python3 - "$repo/metadata/noble-mir-dev-packages.json" <<'PY'
import json,sys
print(next(x['Version'] for x in json.load(open(sys.argv[1])) if x['Package']=='libmir1server-dev'))
PY
)
actual=$(dpkg-query --admindir="$target/var/lib/dpkg" -W -f='${Version}' libmir1server53 2>/dev/null || true)
[[ $actual = "$expected" ]] || { echo 'Mir server version differs from the tested compatibility ABI; rebuild and review first.' >&2; exit 1; }
client=$(dpkg-query --admindir="$target/var/lib/dpkg" -W -f='${Version}' mir1-client-platform-mesa5 2>/dev/null || true)
[[ $client = "$expected" ]] || { echo 'Install the matching mir1-client-platform-mesa5 from metadata before this overlay.' >&2; exit 1; }
python3 - "$repo/rootfs/overlay" "$target" <<'PY'
from pathlib import Path
import sys
overlay, root = map(Path, sys.argv[1:])
for f in overlay.rglob('*'):
    path = (root / f.relative_to(overlay)).resolve()
    if not path.is_relative_to(root):
        raise SystemExit(f'Refusing a target symlink escaping the rootfs: {f.relative_to(overlay)}')
PY
# Preserve the rootfs's /etc/xdg/systemd/user -> /etc/systemd/user directory link.
tar --owner=0 --group=0 --mode='u+rwX,go+rX,go-w' -C "$repo/rootfs/overlay" -cf - . |
    tar --keep-directory-symlink -C "$target" -xf -
chmod 755 "$target/usr/local/sbin/light-usb-setup" "$target/usr/local/sbin/light-usb-gadget"
chmod 700 "$target/usr/lib/thunder/wmt/thunder-wmt"
install -Dm644 "$repo/artifacts/liblight-mir-input-role.so" "$target/usr/local/lib/light/liblight-mir-input-role.so"
printf 'Overlay installed to offline tree: %s\n' "$target"
printf 'No services enabled. Complete the manual steps in docs/INSTALL.md.\n'
