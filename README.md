# Ubuntu Touch for Redmi Note 11E (light)

面向 Redmi Note 11E（22041219C / MediaTek MT6833）的非官方 Ubuntu Touch 移植项目。基于原生 Linux 4.19.325-perf 和 Ubuntu Touch 24.04，使用 DRM/KMS、Panfrost 和 Mesa 驱动 Mali-G57 MC2，无需 Android 容器即可运行 Lomiri 桌面。

项目面向将旧手机用作长期在线的 ARM64 Linux 小型服务器，同时保留 Lomiri 图形界面用于本地管理。已在实机启动并进行交互测试，网络连接、USB SSH、充电保护和持续运行的稳定性是主要开发方向。熄屏时系统继续运行，整机休眠不属于项目目标。

## 功能进度

截至 2026-12-07，实机运行 Linux 4.19.325-perf #3。

| 功能 | 状态 |
| --- | --- |
| 系统启动、Lomiri 桌面、触摸、背光 | 已验证 |
| 屏幕键盘、终端、普通重启、USB SSH | 已验证 |
| 电源键亮灭屏、自动息屏与亮度恢复 | 已适配并测试，熄屏后保持后台服务运行 |
| Wi-Fi、重启自动连接、附近网络刷新 | 已验证，长期稳定性待测试 |
| Angelfish 手机浏览器 | 已验证基本网页操作、搜索及系统默认链接打开 |
| 原生 ALSA / PulseAudio | 外放与音量调节已验证，双输出、麦克风及耳机待适配 |
| 计算器、日历、时钟、图库、音乐、任务管理器 | 已恢复启动，部分应用交互待测试 |
| 充电保护 | 30% / 80% 策略及充电通路控制已验证，电量计修复后的完整循环待测试 |
| 相机 | 前置预览初步实现，画质、帧率、后置主摄及应用集成待解决 |
| 蜂窝网络、通话、蓝牙、GPS、传感器、OTA | 尚未完成或验证 |

详细记录见 [移植状态](docs/STATUS.md)。

## 编译内核

在 Ubuntu/Linux 主机上安装依赖：

```sh
sudo apt install build-essential gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu \
  bc bison flex libssl-dev libelf-dev libarchive-tools cpio kmod \
  device-tree-compiler python3 curl xz-utils mkbootimg
```

在仓库根目录执行：

```sh
scripts/build-kernel.sh
scripts/prepare-dtb.py \
  build/thunder/xiaomi-thunder/kernel/boot/dtbs/mediatek/mt6833.dtb \
  build/device-tree
```

构建脚本下载并校验固定 MiCode 内核源码，按顺序应用 Thunder OS 和本项目的补丁，使用实机配置生成 ARM64 内核及模块。仅需要展开后的源码时执行 `scripts/build-kernel.sh --prepare-only`。

`artifacts/` 提供已实机启动的 #3 内核、对应兼容模块、DTB 和 Mir 键盘兼容库。校验方法：

```sh
(cd artifacts && sha256sum -c SHA256SUMS)
python3 scripts/validate-repository.py
python3 -m unittest discover -s tests
```

完整构建、Mir 兼容库和启动镜像组装步骤见 [构建说明](docs/BUILD.md)。

## 安装与调试

当前布局使用 ext4 userdata 中的 Ubuntu Touch 根目录，通过 initramfs 切换到 systemd。安装仍需手动准备 rootfs、自有设备固件和 SSH 密钥。没有完整 boot.img、一键刷机包或官方 UBports OTA 支持。动手前请阅读 [安装说明](docs/INSTALL.md) 和 [恢复说明](docs/RECOVERY.md)，并备份自己的设备。适用机型仅为已测试的 light，其他 MT6833 机型需要单独适配。

- [USB SSH（Ubuntu / Windows）](client/README.md)
- [屏幕键盘](docs/KEYBOARD.md) · [Wi-Fi](docs/WIFI.md) · [Angelfish](docs/ANGELFISH.md)
- [电源管理](docs/POWER.md) · [充电保护与电量计](docs/CHARGE-GUARD.md) · [音频](docs/AUDIO-DRIVER.md)
- [手机界面](docs/PHONE-UI.md) · [手势](docs/GESTURES.md) · [多任务](docs/RECENT-APPS.md)

## 源码目录

| 目录 | 内容 |
| --- | --- |
| `kernel/` | 内核配置与当前设备补丁 |
| `vendor/thunder-os/` | 固定版本的上游内核构建输入及连接驱动源码 |
| `compat/`、`initramfs/` | Mir 输入法兼容层及早期启动源码 |
| `rootfs/overlay/`、`patches/` | 原生系统服务、设备配置和 Lomiri 应用补丁 |
| `scripts/`、`client/` | 编译、打包、配置、校验和 USB SSH 工具 |
| `metadata/`、`artifacts/` | 固定依赖、编译产物及校验值 |
| `docs/`、`evidence/`、`tests/` | 技术说明、实机验证摘要及回归测试 |
| `experiments/` | 未纳入默认部署的实验代码 |

## 许可证与致谢

感谢 MiCode、Thunder OS、UBports、Mesa 和相关上游项目。独立编写的工具、服务和文档使用 [MIT](LICENSE) 许可证。Linux 内核、Mir 兼容层、上游派生补丁及第三方组件保留其原有许可和版权声明，具体范围与来源见 [NOTICE](NOTICE.md)。
