# 已遇到的问题

## 4.19 启动约 0.278 秒 SMI 空指针

pstore 显示 `mtk_smi_dev_probe+0x6c`，在 `smi_dev[id]` 写入时数组尚未分配。common probe 还在 defer，LARB 已调用 dev probe。本仓库补丁在数组未准备时返回 `-EPROBE_DEFER`，并将 `id > nr_dev` 改为 `id >= nr_dev`。随后使用 4.19 native DTB 加 msdc1 符号的组合曾成功启动。单个修复不代表全部板级差异都已消除。

## 无 DRM 节点或原生渲染失败

早期 `/dev` 用 tmpfs 导致模块加载后节点不完整；init 现优先 devtmpfs。共用 rootfs 原来走 Android 图形栈，需要原生 Mesa KMS 后端、Panfrost 和 Qt Wayland 插件。Alpine 中的旧 Xvfb/Weston/chroot 路径不是最终 Ubuntu Touch 原生路径，不应继续混用其私有 LD_LIBRARY_PATH。

## 触摸或亮度

NVT 控制器曾停在手势唤醒状态。写 `/sys/class/graphics/fb0/blank` 为 `0` 会重新上传固件并启用正常触摸；`81-light-touch-wake.rules` 记录该步骤。需自己的固件文件和正确 `/vendor/firmware` 路径。事件编号不是稳定 ABI，应通过设备名识别触摸节点。

背光原来为 0。DeviceInfo 应指定 `DEVICEINFO_DEVICE_NAME=light` 及 `/sys/class/backlight/lcd-backlight`，最大亮度本机为 2047。曾设置为 819 后显示正常；repowerd 与 compositor 的完整连接仍未完成。

## SSH 不出现

实际 gadget 接口是 `rndis0`，不是固定 usb0。NetworkManager 必须同时忽略 `usb*` 和 `rndis*`。`light-usb-setup` 必须有执行权限；曾因主机 overlay 的 0644 文件覆盖为非可执行，systemd 报 `203/EXEC`。仅给服务重启不能修复文件模式。

原 overlay 曾把 `/etc`、`/usr` 父目录写为普通主机用户 UID/GID，systemd-tmpfiles 报 unsafe transitions。归档应强制 root owner、去除 group/other 写权限，且保留执行位。不要对用户目录或 Click 应用做全盘递归 chown。

## Maliit 键盘：已修复

最初错误包含输入连接、启动顺序、渲染和窗口角色四层，不能把它们混成一个问题。

- D-Bus连接：强制MALIIT_FORCE_DBUS_CONNECTION=1，与应用的Qt Maliit输入上下文匹配。
- 真正显示阶段SIGSEGV：QOpenGLContext::functions → UCLomiriShape。QT_QUICK_BACKEND=software让键帽没有OpenGL context，改用XCB EGL/GPU后消失。
- 窗口不可见：XGetImage能读到完整键盘，但Mir Xwayland以freestyle创建它，QtMir输入法管理器没有显示该surface。限定Mir53的兼容层将Maliit窗口改为inputmethod。
- 启动：独立无PAM的桥接服务等待桌面与Xwayland就绪，再启动用户Maliit；不在桌面的PAM ExecStartPost中操作。

用户已经在普通重启前后确认本地键盘输入与命令执行。完整说明、ABI范围和构建步骤见 [KEYBOARD.md](KEYBOARD.md)。旧失败实验保留在experiments，不作为默认overlay安装。

## 电源键误关机

上次Ubuntu日志明确显示 Power key pressed short → Powering off。HandlePowerKey=ignore已修正，重启后实机确认短按不会关机。电池实际能充电，尚无证据把全部历史USB断连归因为电池。
