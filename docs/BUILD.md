# 源码与构建

## 编译前与编译后分别在哪里

| 内容 | 位置 |
| --- | --- |
| 编译前完整 MiCode 内核源码 | `metadata/source-lock.json` 固定的官方源码包及 SHA512，版本基线 4.19.191 |
| 上游 4.19.325 更新及硬件适配 | `vendor/thunder-os/devices/xiaomi-thunder/patches/series`，包括压缩的完整 ACK 更新补丁 |
| MediaTek 连接驱动源码输入 | 同目录 `connectivity/`；是源码，不是手机校准分区 |
| 本次新增的内核修改 | `kernel/patches/` 中按编号排列的 SMI、共享 DAC 与电量计补丁 |
| 适配前配置 | `kernel/configs/before-ubuntu-touch.config` |
| 实际编译配置 | `kernel/configs/light-4.19.325.config` |
| 展开后的修改源码 | 运行准备脚本后位于 `build/thunder/xiaomi-thunder/kernel-src/` |
| 本次实际编译产物 | `artifacts/`，校验表 `artifacts/SHA256SUMS` |

MiCode 基线提交：`a40ceab8943703f33e935cb0b86d0f69aa2044dd`。Thunder OS 构建输入固定于提交 `7faa96d1e83602bb23c6f1ea28dbd65ac19590d2`；仓库只 vendoring 构建内核需要的文件，没有使用其整套系统或刷机流程。

原机 Android 内核为 4.14.186；此仓库构建的是另一个 4.19 vendor 内核，未升级为主线 Linux。

## Linux 主机依赖

本次主机使用 aarch64 GCC 15.2.0（Ubuntu 15.2.0-16ubuntu1）、binutils 2.46。准备常见依赖：

```sh
sudo apt install build-essential gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu \
  bc bison flex libssl-dev libelf-dev libarchive-tools cpio kmod \
  device-tree-compiler python3 curl xz-utils mkbootimg
```

包名随发行版可能不同；脚本会检查关键工具。不同编译器、时间戳和主机环境会导致产物哈希不同，不能承诺逐字节复现已有二进制。

## 只准备完整的修改后源码

从仓库根目录执行：

```sh
scripts/build-kernel.sh --prepare-only
```

脚本下载并验证约 198 MiB 的原始源码包，执行上游连接源码嫁接及全部补丁，然后按编号应用本仓库的三个内核补丁，复制实际 `.config` 并执行 `olddefconfig`。生成的目录是编译使用的源代码，而不仅是文档或补丁清单。

`build/` 是可重新生成的目录；准备脚本默认拒绝覆盖已存在的 kernel-src。需要重新准备时请自行移动旧目录和 `kernel/` 产物，避免丢失后续修改。

## 编译

```sh
scripts/build-kernel.sh
scripts/prepare-dtb.py \
  build/thunder/xiaomi-thunder/kernel/boot/dtbs/mediatek/mt6833.dtb \
  build/device-tree
```

若此前已执行 `--prepare-only`，第二次运行会复用通过标记校验的源码。编译产物在 `build/thunder/xiaomi-thunder/kernel/`。

完整配置启用了 AppArmor、SYSVIPC、FHANDLE、USER_NS、VT、DEVTMPFS 与 Panfrost。不要仅用上游默认配置替代这里的实际配置。

## 设备树

4.19 的源码 DTB 导出 `mmc1`，本机 LK 使用的原机 DTBO 需要 `msdc1`。脚本添加 `msdc1` 指向 `mmc1` 的同一节点，并生成本机使用的 Android DT table 容器头（32 字节表头 + 32 字节单个条目）。原机 DTBO 保持在手机分区中，不随本仓库分发。

如果已有自己设备的原始单个 DTBO overlay，可进行离线合并检查：

```sh
scripts/prepare-dtb.py path/to/mt6833.dtb build/device-tree \
  --overlay private/stock-overlay0.dtb
```

这仅验证符号和格式能合并，不能替代实机验证。

## 组装自己的启动镜像

由于本地早期启动环境含设备私钥，仓库不提供原机 initramfs 或完整 boot.img。自行准备 Alpine aarch64 救援 initramfs 目录（BusyBox、musl 及所需动态库、mdev、ethtool、ip、udhcpd、sshd），放入自己的 SSH host key 与 authorized_keys，并从自己设备提取触摸固件：

- `lib/firmware/nt36672c_tm_01_ts_fw.bin`
- `lib/firmware/nt36672c_tm_01_ts_mp.bin`

同时放到 `vendor/firmware/` 可确保原机 `firmware_class.path=/vendor/firmware` 路径可用；实际目录/符号链接需自行检查。此 initramfs 的救援 SSH 依赖也需要自行验证，**本仓库未提供从零自动生成救援 rootfs 的安装器**。

将仓库 `initramfs/init` 放为该目录的可执行 `/init`。将 `vendor/thunder-os` 上游的 USB gadget helper（由准备 rootfs 脚本复制到 overlay）同时放到 `/usr/lib/thunder/usb-gadget`。编译重启助手：

```sh
aarch64-linux-gnu-as initramfs/reboot-bootloader.S -o build/reboot-bootloader.o
aarch64-linux-gnu-ld -o build/light-reboot build/reboot-bootloader.o
install -Dm755 build/light-reboot private/initramfs/usr/local/sbin/light-reboot
scripts/pack-initramfs.py private/initramfs build/initramfs.cpio.gz
scripts/build-boot.py --kernel artifacts/Image.gz \
  --dtb artifacts/mt6833-msdc-alias-wrapped.dtb \
  --ramdisk build/initramfs.cpio.gz --output build/boot.img
```

此命令只生成文件。正常镜像不带 `light.kernel_trial=1`；加 `--trial` 才启用 120 秒未 ACK 返回 Fastboot 的逻辑。看门狗只在用户空间运行，不能从早期内核 panic 中救回设备。

## 源码及产物验证

- 初始版本曾从已校验的 MiCode 源码包重新执行准备流程、全部上游补丁、本地 SMI 补丁与实际配置生成。
- 对重新准备的源码与此前真实编译用的源码逐文件 SHA256 比较：**77,316 个文件全部相同**，排除构建输出 `out/` 与准备标记。结果在 `evidence/source-reconstruction.json`。
- 初始版本的设备树脚本产生的原始 DTB 与 Android DT table 容器和已有产物一致；原机单个 DTBO overlay 离线合并通过。
- 初始版本以私有 initramfs 作为输入，组装出的本地 boot.img 与最后刷入镜像逐字节相同。此测试文件不上传。
- rootfs 既有下载文件的大小和 SHA256 校验通过；未重新下载它，也未重新执行完整内核编译。
- 模块归档仅将 tar owner/group 规范为 root、时间戳归零；模块文件内容未修改。

这些检查证明源代码与打包流程能够重建已有输入，不证明新的设备或新的 rootfs 组合能稳定启动。

## 校验现有产物

```sh
(cd artifacts && sha256sum -c SHA256SUMS)
python3 scripts/validate-repository.py
```

编译产物没有固件或私钥，但仍只在一台 light 上做过有限验证。完整 boot.img 不能由这几个二进制直接当成现成刷机包使用。

## 用户空间键盘兼容层

内核无需为本次键盘修复重新编译。完整源码、固定Mir头文件与构建脚本见 [KEYBOARD.md](KEYBOARD.md)。初始版本实际运行构建脚本，输出库与已实机验证的库SHA256一致。

2026-12-07 实机内核 #3 使用同一配置，在 SMI 基线上依次应用共享 DAC 和电量计补丁。已完成该内核的实际编译、试启动及普通启动；发布的 Image.gz 与启动镜像所含内核一致。保留已安装的 26 个兼容模块，12,488 个内建导出接口及模块的 784 个唯一导入符号 CRC 均通过比对。DTB 未变。完整启动镜像仍需自行组装。

2026-12-22 重新从固定源码包执行 `--prepare-only`，展开的源码与 #3 实机内核编译树逐文件一致（排除构建输出和准备标记）。随后从空构建输出目录完整执行 `scripts/build-kernel.sh`，成功生成 Image.gz、26 个模块及设备树；`prepare-dtb.py` 生成的两个 DTB 与已发布产物逐字节一致。重编译内核包含 #3 构建的全部 12,488 个导出符号，CRC 无差异。构建日志仍有厂商树 Kconfig 与 `depmod` 缺少 `modules.builtin.modinfo` 等警告，命令成功结束。本次新编译的内核未刷入设备，`artifacts/` 继续提供已经实机启动的版本。
