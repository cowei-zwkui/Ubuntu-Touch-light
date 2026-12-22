# 来源与许可证

本仓库包含多种许可证。项目独立新增代码采用 [MIT](LICENSE)，引用、移植或基于上游代码的内容保留原许可证及原作者版权声明。

## 许可证范围

| 路径 | 许可证与来源 |
| --- | --- |
| `scripts/`、`client/`、`tests/`、`initramfs/`、`docs/`、README、CONTRIBUTING | MIT，本项目独立工具和技术文档 |
| `rootfs/overlay/usr/local/bin/light-*`、`rootfs/overlay/usr/local/sbin/light-*` | MIT，本项目独立运行脚本；`light-usb-gadget` 除外 |
| 本项目新建的 `light-*` 服务、配置、桌面入口和任务管理器图标 | MIT；下列上游派生内容除外 |
| `kernel/`、`artifacts/Image.gz`、`artifacts/modules-*.tar.gz`、`artifacts/*.dtb` | Linux GPL-2.0，内核派生代码和对应产物；[GPL-2.0](licenses/Linux-COPYING) |
| `compat/`、`artifacts/liblight-mir-input-role.so`、`rootfs/overlay/usr/local/libexec/light-mir-display-power` | GPL-3.0，Mir 紧密集成的兼容代码；[GPL-3.0](licenses/GPL-3.0.txt) |
| `vendor/thunder-os/`、`rootfs/overlay/usr/local/sbin/light-usb-gadget`、`usr/lib/thunder/wmt/thunder-wmt`、`etc/systemd/system/thunder-wmt-*.service`、`usr/share/alsa/ucm2/conf.d/mt6833-mt6359/`、`etc/thunder/`（后四项位于 overlay） | Thunder OS 原有 GPL-3.0 或内核 GPL-2.0，具体见 [上游许可](vendor/thunder-os/LICENSING.md) 及文件内声明 |
| `patches/` | Lomiri、Clock、Morph 和 Lomiri Keyboard 的上游派生补丁，遵循各原文件许可证；GPL-3.0 及 Keyboard 的 [BSD 3-Clause](licenses/lomiri-keyboard-BSD.txt) |
| `rootfs/overlay/etc/systemd/system/systemd-udev-trigger.service` | systemd 派生 unit，[LGPL-2.1-or-later](licenses/LGPL-2.1.txt) |
| `rootfs/overlay/usr/local/share/applications/morph-browser.desktop`、`org.kde.angelfish.desktop` | Morph Browser 上游 GPL-3.0，保留 [软件包版权声明](licenses/morph-browser-copyright.txt)；KDE Angelfish 上游 GPL-2.0-or-later，保留 [软件包版权声明](licenses/angelfish-copyright.txt)，适配启动命令 |
| `assets/boot/`、`rootfs/overlay/usr/share/plymouth/themes/light-ubuntu-touch/background.png` | Humanity Ubuntu 图标及派生图案，[GPL-2.0](licenses/Ubuntu-Humanity-GPL-2) |

未单独标明的新建配置和实验文件继续保留此前 GPL-3.0 许可。`evidence/` 截图用于技术验证，画面中的上游界面及图形资源保留各自许可。引用文件原有许可优先于仓库顶层 MIT 许可证。

## 上游来源与对应源码

- [MiCode/Xiaomi_Kernel_OpenSource](https://github.com/MiCode/Xiaomi_Kernel_OpenSource)，提交 `a40ceab8943703f33e935cb0b86d0f69aa2044dd`。内核原始源码、更新补丁、驱动输入与实际编译配置均在 [source-lock](metadata/source-lock.json) 固定；按照 [构建说明](docs/BUILD.md) 可以重建对应源码并编译发布的内核与模块。
- [vitoramaral10/thunder-os](https://github.com/vitoramaral10/thunder-os)，提交 `7faa96d1e83602bb23c6f1ea28dbd65ac19590d2`。保留构建输入、USB gadget helper、ALSA UCM、Wi-Fi WMT 源码、服务文件及原有许可证。
- [Mir](https://github.com/canonical/mir) 采用 [固定 Mir 1.8 开发包](metadata/noble-mir-dev-packages.json) 构建兼容库；对应源码位于 `compat/`，SDK 由脚本从 UBports 官方软件源获取。
- [Lomiri](https://gitlab.com/ubports/development/core/lomiri)、[Lomiri Clock](https://gitlab.com/ubports/development/apps/lomiri-clock-app)、[Morph Browser](https://gitlab.com/ubports/development/core/morph-browser)、[KDE Angelfish](https://invent.kde.org/network/angelfish)、[systemd](https://github.com/systemd/systemd) 保留各自代码及翻译的版权声明和许可。补丁与软件包版本记录于 `patches/`、`metadata/`。
- 开机图标来自 [Ubuntu Humanity](https://launchpad.net/humanity) 的 `distributor-logo.svg`，作者 Daniel Fore、Jonian Guveli、K. Vishnoo Charan Reddy。图标原始 SVG 和许可证随仓库提供；Ubuntu 名称及标志保留其商标权，Ubuntu 字体不随仓库分发。
- Ubuntu Touch rootfs 来自 [UBports system-image](https://system-image.ubports.com/)，Ubuntu 软件包来自 [Ubuntu Ports](https://ports.ubuntu.com/ubuntu-ports/)。仓库提供固定下载信息和校验值，软件包原有许可保持有效。

## 发布范围

本仓库提供源码、构建输入、已校验且具有对应源码的产物，以及去除个人标识的测试摘要。完整 boot.img、原始分区镜像、厂商固件、设备校准与网络凭据由设备所有者自行准备，不随仓库分发。

本项目为非官方移植，与 Xiaomi、UBports 或 Thunder OS 的官方设备支持无关。
