# MT6359 共享 DAC 驱动试验与音量控制

2026-11-15 开始测试共享 DAC 驱动。补丁位于
[kernel/patches/0002-mt6359-shared-dacl.patch](../kernel/patches/0002-mt6359-shared-dacl.patch)，
已纳入当前 #3 内核的默认构建。源码 SHA、配置边界和编译产物 SHA 在
[metadata](../metadata/mt6359-audio-experiment.json)，实机结果在
[evidence](../evidence/mt6359-shared-dacl.json)。

## 实际改动

MT6359 的 Receiver 和 `Playback_L_DAC` lineout 均使用 DACL。旧驱动分别启停它，
关闭其中一路会关闭另一路正在使用的 DAC，并且两个启动事件会相互覆盖模拟设置。
v1 用已有的 DEVICE_RCV / DEVICE_LO 状态计数项跟踪 DAPM widget 供电，最后一个使用者
关闭时才关闭共享 DAC；保留另一端的零交越控制器；并联时保留 lineout 参数并开启
receiver 的低噪声位（CON9=0xf201）。单独输出保留原初始化值。

源码修改只限 `sound/soc/codecs/mt6359.c`；配置、设备树、initramfs、已安装模块均未更换。
编译为 `4.19.325-perf`，构建标记 `light-audio@light #2`。内核导出符号没有缺失，CRC 均未变化；
核对了现有模块的784个所需符号，候选构建树中的模块文件与基线逐字节一致。checkpatch 在 `--no-signoff` 模式下无错误或警告，
没有编造 DCO 签名。编译有一个厂商树 section mismatch 提示；本补丁没有引入 init 段调用。

## 实机结果与当前保留状态

试验镜像通过 Fastboot 写入 B 槽后，USB SSH、Lomiri、声卡和启动镜像回读均通过。
随后改为同内核的正常启动镜像，去掉用户空间试启动看门狗标记；不使用 `fastboot boot`。
原工作启动镜像与音频配置已经单独备份。完整 boot 镜像含本机私钥/厂商固件，不分发。

听筒在 -10dB 模拟增益下单独可发声。并联测试音仍有杂音；真实视频静音后，
底部外放仍有电流音，额外路由关闭后消失。寄存器读回确认并联时 CON9=f201，
恢复后 f200，符合代码路径。**不能把 v1 说成已经解决并联底噪或实现立体声。**

实际听感为上下均有声音；额外开启并联路由会引入杂音，因而保留原有路由。
保存的硬件读数是 RCV Mux=Open、LOL Mux=Playback_L_DAC，CON6=0090、CON7=0117、CON9=f200。
独立双声道仍待验证。
提议过的第二版 DAC 模式改动没有应用；没有持久化额外 RCV 路由。

## 编译包含音频修复的内核

当前默认构建包含 v1 音频补丁及后续电量计补丁，直接执行 [内核构建流程](BUILD.md)。历史 v1 的模块 CRC 检查结果和内核 SHA 见上方 metadata；当前 #3 内核使用相同配置且兼容原有模块。额外并联输出路由仍未作为默认配置。

## UI 音量修复

原音量按键和滑块会动，但实际声音不变。实测界面约26%，真实 sink 仍为100%。
Ayatana indicator 在 PulseAudio D-Bus StreamRestore 扩展存在且四种 Touch 角色均已注册时，
会调整媒体角色音量；原生程序的 music/video/feedbacksound 等角色不都映射到这四种角色。

新增 `/etc/pulse/light-native.pa`：先加载 device-restore 保存原生设备音量/静音，
继续包含发行版 `touch.pa`，最后卸载可选 `module-dbus-protocol`，使 indicator 使用其
内置的原生 sink 音量控制。只影响 PulseAudio 的可选 D-Bus 扩展，系统/用户 D-Bus、
PulseAudio native protocol、音频授权服务、蓝牙和 stream-restore 都保留。
用户单元 drop-in `zz-light-native-volume.conf` 选择此脚本；不修改发行版 `touch.pa`。

实时测试卸载该扩展并重启声音指示器后，GAction 设置30%会把真实 sink 设置为30%。
实机验证侧边按键和下拉滑块均能实际调节，零音量静音。
普通重启确认新脚本与 device-restore 加载、可选 Pulse D-Bus 扩展已卸载；
再次设置27%、重启音频服务，读回仍为27%，最后恢复测试前的音量。结果记录在 evidence 中。
正常使用的软件音量不再通过
反向刻度的模拟 `Lineout Volume` 控制。

回退音量方案：删除新增 PulseAudio 用户单元 drop-in 和 `light-native.pa`，
重新加载用户单元、重启 PulseAudio 与声音指示器。只删除这两个适配文件，不替换整份
发行版配置。驱动回退需恢复自己的原工作 boot_b 并核对回读，勿回锁 BL。
