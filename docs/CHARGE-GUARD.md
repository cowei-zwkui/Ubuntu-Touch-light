# 30% / 80% 充电保护

从 2026-12-02 起，启动和停止都以屏幕显示电量为准。显示 **低于 30%** 时允许充电，达到 **80% 或以上** 时暂停，30% 至 79% 保持上次状态。首次安装落在中间区间时默认等到显示低于 30%。策略保存在 `/var/lib/light-charge-guard/state.json`，普通重启后恢复。

脚本读取 `/sys/class/power_supply/battery/capacity`，已实机核对与 UPower 显示百分比一致。`status` 的 `capacity_source` 为 `display`。

脚本 [light-charge-guard](../rootfs/overlay/usr/local/sbin/light-charge-guard) 每20秒检查，配置 [light-charge-guard.conf](../rootfs/overlay/etc/light-charge-guard.conf)，由systemd服务开机启动。

```sh
sudo systemctl enable --now light-charge-guard.service
light-charge-guard status
sudo light-charge-guard set 30 80
```

修改阈值在下次检查生效。停止保护、恢复内核默认充电策略：

```sh
sudo systemctl disable --now light-charge-guard.service
sudo light-charge-guard release
```

停止或重启服务不会自动解除暂停；只有显式执行 `release` 才恢复默认充电策略。这里只在运行原生Ubuntu Touch时生效；关机充电由固件控制，不受此脚本约束。

## 本机控制接口

使用已验证的 `/sys/class/power_supply/battery/input_suspend`：1暂停输入电源路径，0恢复。暂停后由电池供电，USB仍在线且SSH保持连接。不是写电量值，也不是修改电压、电流、温度或充电安全计时器。

驱动来源为 [MiCode mtk_battery.c](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/a40ceab8943703f33e935cb0b86d0f69aa2044dd/drivers/power/supply/mediatek/battery/mtk_battery.c) 与 [mtk_charger.c](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/a40ceab8943703f33e935cb0b86d0f69aa2044dd/drivers/power/supply/mediatek/charger/mtk_charger.c)。这个设备的 `charging_enabled` 是input_suspend的同义接口，命名极易误判，不能套用其他手机的0/1语义。保护脚本只接受已核对的真实sysfs路径；systemd开放该sysfs节点和下面的驱动禁止充电接口的写权限。原内核温度、电压、过流策略继续生效。

已验证阈值边界和中间区间逻辑；实机暂停时status=Discharging，测得电池供电电流约336mA，USB仍online=1；解除暂停可恢复Charging。没有为了验证而刻意耗电到30%以下，完整30%→80%充电循环仍需日常使用观察。

2026-11-16 实机修复：发现 `input_suspend=1` 时，真实
`/proc/mtk_battery_cmd/en_power_path` 仍可为1，电量超过80%继续上涨。
守护程序现在每轮同时核对真实电源通路；软件标志或通路任一不符即重新下达命令，
并回读两者。`status` 新增 `power_path_enabled`。部署后实读暂停标志1、通路0。
硬件通路为何被重新开启尚未定位；当前每20秒纠正，不代表内核层根因已修复。


## 2026-11-19：曾使用内核估算，增加充电禁止锁

旧服务虽一直运行，但一次充电日志只有29%允许、100%暂停，没有80%截止；不能把服务active视为充电保护成功。当前实读显示69%，内核库仑算法 `c_soc` 为75.10%，表明两种估计并不一致；历史整个循环的原始采样缺失，不能据此断言已经完全定位燃料计根因。

11 月 19 日的版本用两个读数的较高值判断启动和截止阈值。暂停时先用 `/proc/mtk_battery_cmd/current_cmd` 保留原 usb_unlimited 并设置 cmd_discharging=1，再关闭 input_suspend 控制的输入通路，并核对两项回读。恢复时先恢复通路，最后解除 cmd_discharging。驱动里的充电算法会尊重这个禁止标志，减少其他路径重新开启的影响。

该版本通过 `klogctl(READ_ALL)` 读取内核日志中的历史 `c_soc` 估算。12 月 2 日切换到屏幕显示电量时移除了这条取值路径。

`status` 提供 `charger_inhibited` 和最近一轮 `observation`。实时状态位于 `/run/light-charge-guard/observation.json`。停止服务保留硬件状态，避免服务重启时短暂放开保护。显式执行 `release` 可同时解除两项限制。

受控实机测试曾暂设较低截止点75%：显示仍69%、内核75.10%时正确停止，电池电流由约-1.33A（充电）转为+0.41A（放电），输入暂停1、通路0、禁止标志1；随后恢复默认30/80及20秒周期。完整30%→80%循环仍未做完，不能宣称长期问题已完全排除。关机充电仍由固件控制，此服务不运行。

最终版普通重启后服务enabled/active，桌面、键盘、Wi-Fi和音频服务正常；重新读取到开机SOC估算，驱动禁止标志已自动设置。验证摘要见 [证据](../evidence/charge-guard-native-soc.json)。

## 2026-11-21：低电量恢复充电

手机显示 13% 时，内核估算仍为 33.3%，旧策略因此一直暂停。当时将启动条件改为显示电量，截止条件仍检查两个读数。

后续实际充电从显示 13% 开始，并在内核估算达到 80.02% 时暂停，当时显示 60%。回读确认充电通路关闭。随着两种计量读数的差距变大，12 月 2 日起采用屏幕显示电量作为截止依据。

## 2026-12-07：显示电量跳过 80%

UPower 的四轮记录中，满充前最后一次充电读数分别是 54%、71%、70%、71%，随后进入 100% 的满充状态。保护脚本这时才读到达到阈值的电量并关闭充电通路。当前继续采用屏幕电量和 30%/80% 阈值。

运行内核的满充处理会把显示电量直接置为 100%。旧版实机记录显示放出 23.7 mAh 后界面扣减 1 个百分点，而充入约 50.3 mAh 才增加 1 个百分点。该差异会在充放电循环中造成显示值偏低。补丁让两种方向采用同一计量步长，并保留 1% 附近的原有最小步长和满充处理。以实测输入运行原版和修订版 C 函数，等量放电后再充回，原版从 95.00% 变为 94.47%，修订版回到 95.00%。[电量计补丁](../kernel/patches/0003-mtk-gauge-symmetric-ui-steps.patch)

实机已启动带该补丁的 `4.19.325-perf #3`。试启动及正式镜像均通过启动分区回读校验。正式启动后，内核日志显示充、放电步长均为 50.3 mAh，屏幕 94% 时已重新暂停充电，桌面、Wi-Fi、音频和 USB SSH 正常。下次完整充电循环仍需验证能否在显示 80% 时截止。
