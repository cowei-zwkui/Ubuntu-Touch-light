# 屏幕、电源键与充电

## 息屏而不关机

短按电源键一次息屏，再短按一次亮屏。实机已验证息屏/亮屏后触摸和键盘正常，过程中 boot ID 没有变化。

`light-screen.service`以非独占方式读取mtk-kpd输入设备，识别KEY_POWER短按释放。它调用`light-mir-display-power`，通过Mir客户端API预览并确认显示输出电源模式：off=3、on=0。由持有DRM master的合成器执行面板断电/恢复，不执行poweroff、reboot或整机suspend。

驱动已记录`tianma_unprepare / DRM_BLANK_POWERDOWN`与`tianma_prepare / DRM_BLANK_UNBLANK`；实机确认完全无背光，亮屏后操作正常。

早期仅写backlight/LED sysfs的实现曾留下微光。原因包括普通背光接口的约1%最低亮度钳制，以及CONFIG_MTK_AAL_SUPPORT下LED接口并不直接驱动硬件。这两个失败方案已由Mir输出电源控制替换。

需要metadata中与Mir匹配的`mir1-client-platform-mesa5`。辅助程序仅用Mir显示配置API，不依赖QtUbuntu的Android EGL路径。

命令行也可由root执行：

```sh
light-screen off
light-screen on
light-screen toggle
```

此功能只切换显示输出，CPU、网络和后台服务仍运行，符合长期在线服务器用途。服务已启用开机自启动，后续普通重启也确认active；实际短按息屏/亮屏已通过实机验证。

logind仍使用HandlePowerKey=ignore，避免默认桌面策略将短按当成关机。长按和图形电源菜单不由此显示助手接管。

## 充电证据与限制

Fastboot曾报告4366mV、battery-soc-ok=yes。Linux中实测电池存在，状态Charging、电压约4.289V、温度33.6–33.8°C、current_now约-500000至-600000µA。当前厂商mtk_battery.c会把正在充电的电流取负，因此这些样本表示约500–600mA流入电池，不能直接套用其他驱动的符号约定。

后续也出现Full和Charging状态。未标定电量精度，未验证长期充电管理。此前原始journal有明确的有序poweroff记录；具体每次请求的发起者并不都已确定，不能把所有断连归因为电量或单纯USB故障。

## 开机图案

原厂静态图案已在logo_a/logo_b两槽的Redmi启动帧替换为Ubuntu Touch，并增加Linux Plymouth动画；充电帧保持原样。布局、生成方法及恢复说明见 [开机画面](BOOT-ART.md)。bootloader程序和内核未改。

## 开机后的电量百分比

实测电池内核接口和UPower均报告100% / Full，但用户会话的ayatana-indicator-power.service原本未启动，顶部没有电池状态。新增root级light-power-indicator.service，在Lomiri就绪后以phablet身份启动现有用户服务，并设置org.ayatana.indicator.power的show-percentage=true。它随Lomiri停止和启动，不更改充电电流或温度保护。

KMS截图确认右上角电池和100%可见；实机桌面成功显示右上角电量。普通重启后服务active，Lomiri NRestarts=0。

## 关机插线：仍未完成

实机反复确认：关机后插线仍显示静态Ubuntu Touch图案，没有实时电量。保留原厂充电图片资源并不代表关机充电路径已经可用。

原生Plymouth电量界面曾临时显示大号100%，实机可见，但关机插线没有自动进入。尝试Fastboot的`oem off-mode-charge 0`返回`not support on security`。随后验证para的16KiB ENV_v1环境区，备份原数据后只改该值和校验字节；普通重启日志明确显示先读取0、再由固件设置回1，环境区SHA也恢复为修改前值。不能靠这个配置项接管关机充电。

已撤回自动充电界面的启动钩子，恢复原先4秒动画及12秒服务超时；保留桌面电量指示修复。未修改LK程序、内核或启动镜像。实验源码和私有环境区备份仅保存在原工作区，环境区含设备配置，不分发。关机充电显示仍需进一步适配，不宣称修复。

## 2026-11-16：自动熄屏后的亮度恢复

补充 `light-display-bridge.service`，提供 repowerd 依赖的系统总线
`com.lomiri.SystemCompositor.Display`（TurnOn/TurnOff、ActiveOutputs）及
`com.lomiri.SystemCompositor.PowerButton`。显示操作仍调用已验证的 Mir DPMS helper。
light-screen 的短按事件改为发送 Press/Release，由 repowerd 统一决定显示状态与背光，
避免独立切屏与 repowerd 内部状态脱节。命令行 on/off 保留供恢复，不作为常规电源键路径。
此显示电源与亮度适配维持系统在线，整机深度休眠不属于项目目标。

后续补全 UserActivity 接口：桥以非独占只读方式监听 NVT 触摸事件，在
SYN_REPORT 帧结束时限流发送 repowerd Activity(0)，使触摸恢复变暗前的亮度并
重新计时。完全熄屏时忽略触摸活动，仍通过电源键唤醒。没有抓取坐标、记录操作内容或注入触摸。
