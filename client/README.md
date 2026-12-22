# USB SSH：Windows 与 Ubuntu

手机需已启动原生 Ubuntu Touch，并用数据线直连电脑。Fastboot不能运行SSH。默认地址：手机 `172.16.42.1`，电脑USB网卡 `172.16.42.2/24`，登录用户 `root`。

## 密钥准备（两边通用）

脚本不含私钥，也不会自动接受未知的主机密钥。使用原安装时生成、已验证可连接的 `id_ed25519` 和 `known_hosts`；不要把它们提交到仓库。可以放在：

```text
usb-ssh-windows.cmd 或 usb-ssh-ubuntu.sh
keys/
  id_ed25519
  known_hosts
```

原工作区脚本也能自动找到 `linux-build/keys/`；仓库内的client脚本能找到忽略的 `private/ssh/`。可用 `LIGHT_SSH_KEY`、`LIGHT_SSH_KNOWN_HOSTS` 指定自己的路径。无需复制整个刷机工作区。

## Ubuntu

```sh
chmod +x usb-ssh-ubuntu.sh
./usb-ssh-ubuntu.sh --install-launcher
```

然后双击桌面“Redmi USB SSH”。移动脚本后重新执行一次安装启动器命令。若桌面要求信任，右键选择“允许启动”。需要Ubuntu的OpenSSH客户端与iproute2；优先使用NetworkManager取得DHCP地址，失败后只在检测到的手机USB网卡上添加临时地址，可能请求sudo密码，不设置网关或DNS。

```sh
./usb-ssh-ubuntu.sh --check
./usb-ssh-ubuntu.sh uname -sr
```

## Windows 10 / 11

双击 `usb-ssh-windows.cmd`。需已启用Windows可选功能中的OpenSSH客户端，并识别手机的RNDIS网卡。

脚本按USB VID/PID识别网卡，优先使用手机DHCP；若没有正确地址，会通过UAC只为该USB网卡设置临时IPv4地址，不改Wi-Fi、默认网关或DNS。私钥副本和专用SSH配置放在 `%USERPROFILE%\.ssh\redmi-light\`，用当前用户SID限制权限，不修改源私钥文件。

```bat
usb-ssh-windows.cmd --check
```

多个USB设备或特殊驱动时，可设置 `LIGHT_SSH_INTERFACE`：Ubuntu为网卡名，Windows为 `Get-NetAdapter` 中的网卡名称。

## 验证范围

Ubuntu已实测主机密钥校验、公钥认证、交互式TTY登录/退出、远程命令，以及包含空格的脚本和密钥路径；桌面启动器已创建并标记可信。Windows文件中的PowerShell载荷已通过官方PowerShell 7.4.6语法解析，代码使用Windows PowerShell 5.1支持的语法；网卡、UAC和NTFS ACL仍需Windows实机验证。
