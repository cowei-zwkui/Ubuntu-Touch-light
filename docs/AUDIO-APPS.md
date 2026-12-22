# 原生声音及 Click 应用图形修复

后续驱动与实际音量修复见 [音频驱动试验](AUDIO-DRIVER.md)；下面三段测试为修改驱动之前的记录。

设备为 Redmi Note 11E / light，MT6833 + MT6359。当前内核只有一组
`SpkrLeft Sia81xx` 外放功放控制，另有 `RCV Mux` / `Handset_PGA_GAIN`
通话听筒路由。媒体外放按单声道配置，3.5mm 耳机按双声道配置；不能把通话听筒
直接当第二个立体声外放。

为评估听筒作为第二路媒体输出的可行性，进行了三段短时低音量实机测试：
底部单独、听筒单独、两者同时。听筒增益 index 18（-10dB），未提高到默认 +8dB。
实测听筒单独可听到但音量较小，两者同时有杂音。因此没有部署持久双输出配置，
每轮测试完成均自动还原混音器和 PulseAudio sink 状态，普通重启后 RCV Mux 为 Open。
驱动显示两路共用 DACL，且各自事件处理改写共享 DAC 配置；这可能解释并联杂音，
尚未用新驱动或硬件测量确认原因。独立第三 DAC 的 AIF2 未连接到本机 machine playback
backend，不能通过更换 UCM 的通道数就获得独立左右声道。

## 声音配置

原系统只有 `sink.fake.sco`：Android udev 规则为 card0 设置 `PULSE_IGNORE=1`，
并且缺少 ALSA UCM 基础包与机型配置。保留 Ubuntu Touch 的 PulseAudio，未换成 PipeWire。

1. 从 `metadata/noble-alsa-ucm-conf.json` 指定的官方 Ubuntu URL 下载 deb，
   按 SHA256 验证后安装。此次只新增该包，不升级 Mesa 或运行自动修复依赖。
2. 部署 overlay 下 `usr/share/alsa/ucm2/conf.d/mt6833-mt6359/` 两个文件。
   来源为固定 Thunder OS 提交，原注释保留，参见 [NOTICE](../NOTICE.md)。
3. 部署 `etc/udev/rules.d/99-light-native-alsa.rules`。必须清空 `PULSE_IGNORE`，
   设置成字符串 `0` 仍会使当前 PulseAudio 忽略声卡。
4. 部署 `light-audio-session.service` 和 Lomiri 的 `75-light-audio.conf` drop-in。
   它在受信任 Mir socket 就绪后启动用户 PulseAudio、声音指示器和音频授权服务。
   此系统已有 `mir_socket_trusted`，使用 `pulseaudio-trust-stored.service`。
5. 当前运行系统需要 `udevadm control --reload-rules`、
   `udevadm trigger --action=change /sys/class/sound/card0`、`udevadm settle`，
   再以 phablet 用户重启 PulseAudio，启动 `light-audio-session.service`。
   新离线根的普通启动会加载这些配置；overlay 安装器本身不会启动服务。

`alsa_card.platform-sound` 应出现 HiFi profile；默认 sink 为
`alsa_output.platform-sound.HiFi__hw_mt6833mt6359_0__sink`，Speaker 端口。
麦克风 source 为 `alsa_input.platform-sound.HiFi__hw_mt6833mt6359_10__source`。
不要为了删除假的蓝牙 SCO sink 而修改整份 `touch.pa`。

**模拟增益注意：** 本机 `Lineout Volume` / `Headset Volume` 的百分比刻度反向。
UCM 使用枚举增益：Lineout PGA index 10 为 -2dB，Headset PGA index 9 为 -1dB。
日常音量由 PulseAudio 软件控制。不要执行把这些硬件音量设置为 `0%` 的通用脚本。
不要把旧的高增益 `asound.state` 复制进新根；当前未新增该状态文件。

## 应用图形访问

计算器、日历、时钟、图库、音乐此前因受限进程不能读取原生 GPU/显示设备信息，
Mesa 初始化失败后转入不可用的 Hybris Vulkan 路径并退出。新增
`usr/share/apparmor/hardware/graphics.d/90-light-native-mesa`，只允许读取以下三项：

```
/sys/module/apparmor/parameters/enabled
/sys/devices/platform/13000000.mali/uevent
/sys/devices/platform/14000000.dispsys_config/uevent
```

Click 生成的图形规则已包含该目录。部署后用 `apparmor_parser -r` 重新加载相应
`/var/lib/apparmor/profiles/click_*`，或普通重启。没有关闭 AppArmor、解除沙盒，
也没有更改用户的应用数据。浏览器原有专用 Vulkan loader 保持不变。

## Qt 5 媒体播放

当前根中的默认 AAL/MediaHub 播放测试中，MediaHub 会退出，
应用收到 `Player session is no longer valid since the service died`。
`etc/environment.d/75-light-native-media.conf` 将 Qt 5 播放和录音服务优先级改为
`gstreamermediaplayer,gstreamermediacapture`。这是 Qt 5 的插件键前缀列表，
与 Qt 6 的 `QT_MEDIA_BACKEND` 不同。Qt 6 Morph 未改。

普通登录/重启后用户 manager 会加载 environment.d；当前会话可以通过用户
`systemctl --user set-environment` 和 `dbus-update-activation-environment` 导入
该变量，再重新打开应用。未使用调试用 `QT_DEBUG_PLUGINS` 作为常驻设置。

## 验证及边界

- 短时低音量 PulseAudio 提示音播放退出状态 0，实测声音正常。
- Qt 5 原生 GStreamer 音频测试到达 EndOfMedia，没有 MediaHub 会话退出错误。
- 上述五个 Click 应用重新启动后均保持 active；实际交互仍待逐项测试。
- 普通重启后声音桥接、PulseAudio、授权服务、声音指示器均 active，真实 ALSA sink 仍为默认；Qt 5 媒体后端环境保持。Lomiri 和 Maliit 正常，充电保护在89%保持暂停。
- 内置麦克风、耳机实物插拔、耳机麦克风、蓝牙与蜂窝通话未验证。

## 相机初期诊断（2026-11-15）

Camera Click 程序可以启动，不代表可拍照。当前系统只有以下 V4L2 设备：
`dpe-vid`、`mtk-vcodec-dec`、`mtk-vcodec-enc`、`mtk-jpeg-enc`。
它们是处理/编解码节点，没有传感器采集节点、media graph 或 V4L2 subdevice。
不要把 `/dev/video0` 当作后置摄像头。

内核存在厂商 `kd_camera_hw` / `seninf` 接口，但原生根没有运行 Android 容器，
其 LXC rootfs 为空，亦无匹配的相机 HAL / 服务。Qt `libaalcamera.so` 的最小相机枚举
实测报 `libcamera_compat_layer.so not found` 后段错误。
直接切换 Qt 插件或放开设备权限不能补出这个硬件采集栈。

后续最小 Halium 12 / VNDK31 试验栈已枚举前置 GC5035 和后置景深 OV02B1B，并实现前置预览回调。该试验仍有画质、帧率和后置主摄识别问题，没有接入 Camera 应用。详细结果见 [移植状态](STATUS.md)。
