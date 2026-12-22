#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Native Redmi light USB SSH; uses a separate private key and pinned known_hosts.
set -euo pipefail
here=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
host=${LIGHT_SSH_HOST:-172.16.42.1}
login=${LIGHT_SSH_USER:-root}
check=0
if [[ ${1:-} == --help ]]; then
    printf '%s\n' 'Usage: usb-ssh-ubuntu.sh [--check | --install-launcher | remote command ...]' \
        'Optional: LIGHT_SSH_KEY, LIGHT_SSH_KNOWN_HOSTS, LIGHT_SSH_INTERFACE.'
    exit 0
fi
if [[ ${1:-} == --install-launcher ]]; then
    desktop=$(xdg-user-dir DESKTOP 2>/dev/null || printf '%s/Desktop' "$HOME")
    mkdir -p -- "$desktop"
    script="$here/$(basename -- "${BASH_SOURCE[0]}")"
    escaped=${script//%/%%}
    escaped=${escaped//\\/\\\\}
    escaped=${escaped//\"/\\\"}
    escaped=${escaped//\$/\\\$}
    escaped=${escaped//\`/\\\`}
    launcher="$desktop/Redmi USB SSH.desktop"
    printf '[Desktop Entry]\nType=Application\nName=Redmi USB SSH\nComment=Connect to Ubuntu Touch over USB\nExec=env LIGHT_SSH_IN_TERMINAL=1 "%s"\nTerminal=true\nIcon=utilities-terminal\nCategories=Network;\n' "$escaped" > "$launcher"
    chmod 755 -- "$launcher"
    if command -v gio >/dev/null; then gio set "$launcher" metadata::trusted true 2>/dev/null || true; fi
    printf '桌面启动器：%s\n' "$launcher"
    exit 0
fi
if [[ ${1:-} == --check ]]; then check=1; shift; fi
if [[ $check = 0 && $# = 0 && ! -t 0 && ${LIGHT_SSH_IN_TERMINAL:-0} != 1 ]]; then
    for terminal in gnome-terminal konsole xterm x-terminal-emulator; do
        if command -v "$terminal" >/dev/null; then
            case "$terminal" in
                gnome-terminal) exec env LIGHT_SSH_IN_TERMINAL=1 "$terminal" -- "$here/$(basename -- "$0")" ;;
                *) exec env LIGHT_SSH_IN_TERMINAL=1 "$terminal" -e "$here/$(basename -- "$0")" ;;
            esac
        fi
    done
    printf '%s\n' '请在终端中运行本脚本。' >&2
    exit 1
fi
fail() { printf 'USB SSH: %s\n' "$*" >&2; exit 1; }
on_exit() {
    local status=$?
    if (( status != 0 )) && [[ ${LIGHT_SSH_IN_TERMINAL:-0} == 1 && -t 0 ]]; then
        read -r -p '连接失败，按回车关闭……' _ || true
    fi
}
trap on_exit EXIT
for tool in ssh ip; do command -v "$tool" >/dev/null || fail "缺少命令 $tool"; done
key=${LIGHT_SSH_KEY:-}
if [[ -z $key ]]; then
    for candidate in "$here/linux-build/keys/id_ed25519" \
        "$here/keys/id_ed25519" "$here/../private/ssh/id_ed25519" \
        "$here/../../linux-build/keys/id_ed25519" "$HOME/.ssh/redmi-light/id_ed25519"; do
        if [[ -f $candidate ]]; then key=$candidate; break; fi
    done
fi
[[ -n $key && -r $key ]] || fail '找不到私钥。将 id_ed25519 放入脚本旁的 keys 文件夹，或设置 LIGHT_SSH_KEY。'
key=$(realpath -e -- "$key")
known=${LIGHT_SSH_KNOWN_HOSTS:-$(dirname -- "$key")/known_hosts}
[[ -r $known ]] || fail '缺少 known_hosts；请使用已核对过的手机主机密钥文件。'
known=$(realpath -e -- "$known")
[[ $check = 1 ]] || chmod 600 -- "$key"

is_phone_adapter() {
    local node
    node=$(readlink -f -- "/sys/class/net/$1/device" 2>/dev/null) || return 1
    while [[ $node != / && -n $node ]]; do
        if [[ -f $node/idVendor && -f $node/idProduct ]] &&
            [[ $(<"$node/idVendor") == 1d6b && $(<"$node/idProduct") == 0104 ]]; then return 0; fi
        node=${node%/*}
    done
    return 1
}
interface=${LIGHT_SSH_INTERFACE:-}
if [[ -z $interface ]]; then
    for ((attempt=0; attempt<20; ++attempt)); do
        candidates=()
        for node in /sys/class/net/*; do
            name=${node##*/}
            if is_phone_adapter "$name"; then candidates+=("$name"); fi
        done
        if (( ${#candidates[@]} == 1 )); then interface=${candidates[0]}; break; fi
        (( ${#candidates[@]} < 2 )) || fail '检测到多个 USB 设备，请用 LIGHT_SSH_INTERFACE 指定网卡。'
        [[ $check = 0 ]] || break
        (( attempt != 0 )) || printf '%s\n' '等待手机 USB 网卡（手机需进入 Ubuntu Touch）……'
        sleep 1
    done
fi
[[ -n $interface && -d /sys/class/net/$interface ]] || fail '未发现手机 USB 网卡；Fastboot 模式不能使用 SSH。'
has_address() { ip -4 -o address show dev "$interface" | awk '$4 == "172.16.42.2/24" {found=1} END {exit !found}'; }
if ! has_address; then
    [[ $check = 0 ]] || fail "网卡 $interface 尚未取得 172.16.42.2/24。"
    if command -v nmcli >/dev/null; then nmcli --wait 12 device connect "$interface" >/dev/null 2>&1 || true; fi
    for ((attempt=0; attempt<10; ++attempt)); do has_address && break; sleep 1; done
    if ! has_address; then
        printf '%s\n' 'DHCP 未取得地址，将只为手机 USB 网卡添加临时 IPv4 地址（可能需要管理员密码）。'
        ip_bin=$(command -v ip)
        if (( EUID == 0 )); then
            "$ip_bin" link set dev "$interface" up
            "$ip_bin" -4 address replace 172.16.42.2/24 dev "$interface"
        elif command -v sudo >/dev/null; then
            sudo "$ip_bin" link set dev "$interface" up
            sudo "$ip_bin" -4 address replace 172.16.42.2/24 dev "$interface"
        else
            fail '需要 sudo 或手动为 USB 网卡设置 172.16.42.2/24。'
        fi
    fi
fi
options=(-F /dev/null -i "$key" -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes \
    -o "UserKnownHostsFile=\"$known\"" -o ConnectTimeout=6 \
    -o ServerAliveInterval=10 -o ServerAliveCountMax=3 -o PasswordAuthentication=no)
printf 'USB 网卡：%s；连接 %s@%s\n' "$interface" "$login" "$host"
if [[ $check = 1 ]]; then
    ssh "${options[@]}" -o BatchMode=yes "$login@$host" true
    printf '%s\n' 'USB SSH 检查通过。'
elif (( $# )); then
    ssh "${options[@]}" "$login@$host" "$@"
else
    ssh "${options[@]}" -t "$login@$host"
fi
