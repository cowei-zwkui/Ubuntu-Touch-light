# 安装架构与手工准备

此文记录本次已尝试的安装布局，不是一键刷机教程。脚本只准备主机目录和镜像，不格式化 userdata，也不执行 fastboot/MTK 写分区。

## 适用范围

仅记录 Redmi Note 11E 22041219C、Fastboot product `light`、MT6833 的一台设备。BL 已解锁，测试槽位 b。相近的 thunder/Redmi 10 5G/POCO M4 5G 不能据名称或 SoC 相同直接互刷。本项目不包含 BL 解锁、企业监管解除或账号绑定解除流程。

## 本次布局

```text
userdata（原实验前已改为 ext4，保存原生 Alpine 根目录）
└── opt/ubuntu-touch-noble-staging/system/    Ubuntu Touch 根目录

boot_b → 4.19 内核 + native DTB 容器 + 自备 initramfs
       → 挂载 PARTNAME=userdata
       → 将上述 Ubuntu 子目录 bind 为新根并 switch_root 到 systemd
       → 原完整 userdata 挂到 /run/light-alpine
```

init 根据 PARTNAME 查找 userdata，不将本次设备的 `/dev/sdc62` 编号当作其他机器的保证。Android userdata 的加密及文件系统布局与此不同；直接套用会破坏数据。原机校准、启动链、DTBO 与 super 保留，完整分区镜像不随仓库上传。

## Rootfs

```sh
python3 scripts/fetch-rootfs.py --output downloads/ubports-noble-arm64-rootfs.tar.xz
```

该下载器仅取通用 rootfs 并按 `metadata/noble-rootfs-download.json` 校验 SHA256 和大小。不要下载元数据中其他设备的 boot/device 文件刷到 light。下载来源与原 metadata 在仓库中固定，离线已下载文件也会先校验。

在自备 ext4 数据区的对应子目录中，以 root 解包完整 rootfs，保留数值 UID/GID 和符号链接。实际部署前检查 tar 内部布局；不要在主机 `/` 下解包。部署前保留原恢复点，并在挂载检查后手工创建 `/etc/light-native-installed` 标记。

需要给 rootfs 安装 `metadata/noble-stock-mesa-packages.json` 中的四个 Mesa 包（`libllvm17t64` 在本次 rootfs 已满足），以及 `metadata/noble-qtwayland-packages.json` 的三个包。都来自 `https://ports.ubuntu.com/ubuntu-ports/`，路径、依赖和 SHA256 已记录。下载、校验后在 aarch64 原生环境或正确配置的 chroot 中运行 dpkg，并解决依赖；本仓库没有未经验证的跨架构自动安装器。

## 原生配置

服务器用途下应保持系统在线；`light-screen` 和 `repowerd` 负责显示电源与亮度，息屏时 CPU 和后台服务继续运行。

先离线准备 Ubuntu Touch 目录，再运行：

```sh
sudo scripts/install-overlay.sh /absolute/path/to/ubuntu-touch-root
```

脚本拒绝 `/`、非 Ubuntu Touch 目录及挂载中的 `/dev`、`/proc`、`/sys`、`/run` 子挂载，避免误改主机或运行中的设备。归档强制 owner/group 为 0，保留脚本执行权限；不会递归更改 rootfs 原有应用 UID。

overlay安装器会核对固定的Mir server包版本，并安装配套兼容库。若此前使用过Maliit mask或旧调试drop-in，需要先移除它们。

该 overlay **不是完整已安装系统快照**。以下步骤仍需针对自己的 rootfs 手工完成：

- 安装与内核对应的全部模块并执行 depmod，确认 Panfrost、DRM 与 devtmpfs。
- 从自己的 vendor 提取 NVT 触摸固件，放入 `/lib/firmware`；确保 `/vendor/firmware` 可以访问它们。不要覆盖或跟随旧的 Android `/vendor` 坏链接误写其他位置。
- 安装 BusyBox（需有 udhcpd）、iproute2、ethtool、OpenSSH 服务；USB helper 依赖 configfs RNDIS。
- 生成自己的 SSH host key，设置自己的 root authorized_keys 和权限；不要复制其他设备私钥。
- 确认 `phablet` 的 UID/GID 为 32011、`input/video/render/tty` 组存在，启用 linger 和用户 D-Bus。本次系统使用这个 UID，其他 rootfs 不一定相同。
- 启用 `light-usb`、`light-gpu`、`ssh`、`light-lomiri` 、`light-keyboard`、`light-display-bridge` 与 `light-screen`，默认 graphical target。移除旧Maliit mask及90-light-debug.conf，使用 [已验证键盘配置](KEYBOARD.md)。
- 停用共用 rootfs 中依赖 Android 容器的 lxc-android-config、mount-android、adbd、usb-moded、factory-wipe、boot-hooks、device-hacks、LightDM 及相应 socket/依赖项；逐个检查实际 unit 名称。**不要把保留在 rootfs 中的 factory-wipe 服务带入首次原生启动。**
- 保留 AppArmor。overlay 仅清除依赖不存在的 system-image channel 的缓存前置步骤，之后应验证实际 profile 已加载。
- 本次用 `click register --root=/usr/share/click/preinstalled --user=phablet PACKAGE VERSION` 注册预装 Click 应用；逐个使用 rootfs 自带包名/版本。
- 本次 repowerd 用 DeviceInfo `light` 和背光 sysfs；临时关闭 dim/activity timeout、关闭自动亮度并设定手动亮度。此配置依赖用户会话设置，不全在 overlay 内。

初次刷写前，核对 bootloader product/slot/unlocked、自己生成的 boot.img 哈希和恢复镜像。原设备曾手工调整本机 vbmeta_b 的 verification-disabled flag；仓库不提供通用 vbmeta、不自动改写 AVB。请勿恢复锁定 seccfg 或执行 `flashing lock`。

启动后先通过 USB 验证 `uname -r`、`/proc/1/comm`、根挂载、`journalctl -b` 与 `systemctl --failed`，再确认屏幕。Fastboot 接受镜像、退出码成功或开机标志消失，都不能单独证明 Linux 正常启动。

显示电源助手还需要metadata/noble-mir-client-mesa-packages.json中的mir1-client-platform-mesa5；版本须与已测试Mir一致。该助手经Mir/DRM关闭输出，单独修改backlight或LED亮度不能替代它。

## 本轮新增组件

Wi-Fi需要自己的原厂固件及WMT初始化服务，按[Wi-Fi说明](WIFI.md)提取并启用两个服务。校准分区只读，不复制其他设备MAC。

当前默认浏览器为 Angelfish，按 [Angelfish 安装说明](ANGELFISH.md) 下载并配置私有 Qt6 运行时、用户默认关联和 Dock；旧 Morph 的修复记录见 [Morph](BROWSER.md)。仅复制 overlay 不足以替代运行时安装。

电脑连接脚本见[Windows与Ubuntu USB SSH](../client/README.md)。脚本不携带个人密钥，Windows版本尚无实机网络/ACL验证。


## 后续扫描、界面和充电保护

部署overlay后，启用 light-wifi-scan.service、light-wifi-scan.timer；亮屏每分钟刷新附近网络，息屏跳过。可选启用 light-charge-guard.service，默认低于30%充电、达到80%暂停；详见[充电保护](CHARGE-GUARD.md)。

隐藏Dock、完整下拉、较大状态栏、边缘留白和桌面日期时间需要额外应用版本校验的QML补丁，按[手机界面](PHONE-UI.md)操作；overlay本身不会自动修改发行版QML。使用者应自行选择时区，实机使用 Asia/Shanghai，硬件RTC存UTC。

语言设置由 `light-lomiri-session` 根据 AccountsService 的 Languages 启动 Lomiri，并同步用户 D-Bus/systemd 的语言环境。显示桥依赖 python3-dbus、python3-gi 和 repowerd；启用 `light-display-bridge.service` 后再启用 `light-screen.service`。
