# 桌面与屏幕键盘修复（2026-11-14）

实机两次验证本地键盘能输入并执行 `uname -a`，其中一次在普通重启后。重启后桌面、用户 Maliit 和独立键盘启动服务均 active，重启计数为 0；短按电源键不会再直接关机。

## 解决的三个问题

1. 原桌面服务的 PAM 登录配置和启动后调用用户键盘服务混在一起，曾发生桌面退出。现使用独立 `light-keyboard.service`，不为启动键盘创建额外 PAM 登录会话；Lomiri 通过 notify 表示就绪后，再验证 Xwayland 能完成连接。
2. `QT_QUICK_BACKEND=software` 导致 Lomiri Toolkit 键帽在缺少 OpenGL context 时崩溃。真实 core 显示 `QOpenGLContext::functions()` → `UCLomiriShape::createSceneGraphNode()`。现用 XCB EGL / GPU，清空软件 QtQuick 后端。
3. 键盘虽在自身 X 窗口中渲染出完整图像，Mir 1.8 的 Xwayland 前端却将其创建为 freestyle，QtMir 的 InputMethodManager 不显示它。`compat/light-mir-input-role.cpp` 把 application_id 为 Maliit 的该类窗口改为 inputmethod；其他窗口按原参数处理。

键盘仍使用 `MALIIT_FORCE_DBUS_CONNECTION=1`，与 Qt Maliit 输入上下文连接。单独清空键盘进程的 `WAYLAND_DISPLAY`、`MIR_SOCKET`、`QT_IM_MODULE`，全局应用环境仍保留 Wayland 与 Maliit 输入。

## 兼容层范围

该库仅加载到 Lomiri 的启动环境，针对实际安装的 `libmir1server.so.53` 和 `1.8.3-0ubports1+0~20260922183534.3+ubports24.04.2~1.gbp5e637d` 构建。Ubuntu 的本地符号绑定使普通函数 interposition 不足，因此初始化时按 ELF 符号大小找到 AbstractShell vtable，仅替换对应 create_surface 回调，并恢复只读页。回调中仍仅修改 Maliit 的 freestyle 窗口。

这是绑定特定 Mir ABI 的移植兼容层，不能当成通用 Mir 插件。安装脚本会拒绝不同的 Mir server 包版本；升级 Mir 后应重新构建、审查并验证。后续宜在 Mir Xwayland 源码中正式处理输入法窗口类型。

## 构建

在具备标准 aarch64 C++ 工具链和 GLM 头文件的 Linux 主机：

```sh
sudo apt install g++-aarch64-linux-gnu libc6-dev-arm64-cross libglm-dev libxkbcommon-dev python3
python3 scripts/fetch-mir-sdk.py
scripts/build-mir-input-role.sh
```

SDK 下载器验证全部六个匹配的 Mir 开发包并只解包头文件，不向主机安装 ARM 软件。可通过 `MIR_SDK`、`CXX`、`GLM_INCLUDE_DIR`、`XKB_INCLUDE_DIR`、`OUTPUT` 指定其他位置；附加编译器参数直接作为脚本参数传入。

现成实机测试库在 `artifacts/liblight-mir-input-role.so`，哈希见 manifest。不同工具链或源码路径可能产生不同二进制哈希，部署前必须验证 ABI、动态库版本和 ELF 架构。

## 启动关系

```text
light-lomiri.service（notify，Lomiri 专用兼容库）
    → light-keyboard.service（独立服务，无 PAMName）
        → Xwayland 连接完成
        → 用户 maliit-server.service（XCB EGL，D-Bus）
```

移除旧的 Maliit `/dev/null` mask 和 `90-light-debug.conf` 后，再启用此组合。旧的 transient `light-keyboard-*` 测试服务不应与正式 Maliit 同时运行。原软件渲染失败配置留在 `experiments/`，不安装。

短按关机由 `70-light-power-key.conf` 的 `HandlePowerKey=ignore` 修正，不涉及内核电池/温度保护。电池测量及系统其他功能仍以 STATUS 为准。

## 桌面密码框与透明区域

Wi-Fi密码框属于Lomiri shell，除用户应用环境外，shell自身也需QT_IM_MODULE=maliit和MALIIT_FORCE_DBUS_CONNECTION=1（65-light-shell-input.conf）。已在手机 Wi-Fi 密码输入框实测。

XCB键盘窗口大部分透明，ShapeInput只覆盖可见按键区；Mir1.8的Xwayland路径未把这个范围同步给QtMir。新增light-mir-input-region.h通过独立XCB连接仅查询Maliit的WM_CLASS及ShapeInput，区域改变时经AbstractShell::modify_surface(input_shape)更新QtMir inputBounds。空X ShapeInput转换为一个零面积矩形，避免Mir把空vector解释为全窗口输入。只调用Surface::set_input_region的第一版未解决问题，最终不是该方案。

区域随候选词栏/窗口变化更新，不硬编码键盘高度，也不读取输入内容。该库仍绑定同一Mir53 ABI；已验证终端键盘可输入，键盘显示时上方终端可点击和滚动。源码重建与实测二进制完全一致，SHA256见artifacts/manifest.json。

## 显示/隐藏切换与当前限制

输入区域同步现由XShapeNotify事件驱动，缓存已核对WM_CLASS的Maliit窗口，避免125ms轮询造成8Hz的范围更新；新Mir surface重新匹配窗口，防止XID复用，空区域仍转零面积矩形。空闲用1秒低频兜底，未发现窗口时100ms重试，不读取键盘文本。源码与最终实测库SHA567355fbed81f6f58d1be0632ddd687fa2761ee5de6a04a974eed75170ebdb40一致。

键盘继续XCB EGL/GPU，35-light-threaded.conf清空上游强制basic标志，使用Qt独立渲染线程；保留原滑动动画。Keyboard.qml在隐藏完成后先清零可见输入区，再延后执行原关闭清理，避免残留输入窄条。QML修改包含在版本校验的phone-layout补丁中。

当前动画比初始版本流畅；收起最后仍会轻微停一下，尚未完全解决。不能宣称动画已完全无卡顿。关闭动画、短时GPU频率对比均未消除末尾停顿，最终原动画保留、GPU最低频率恢复390MHz/自动调频，未常驻高频。采样日志已停止，无QSG_RENDER_TIMING常驻配置。渲染采样中的偶发长帧不构成完整帧率基准，完整长时稳定性还需观察。
