# 手机界面与北京时间

已在 Redmi light 用户实机确认隐藏 Dock、左边缘滑出、状态栏加高及放大图标、全宽下拉菜单；普通重启后仍保留。后续新增状态栏两侧各 2.5gu（当前45px）内边距，以及主屏幕大号24小时时钟和日期。

源码差异在 [QML补丁](../patches/lomiri-phone-layout.patch)，精确前后SHA256在 [清单](../metadata/phone-layout.json)。只匹配当前Lomiri包；不盲目修改升级后的QML。给离线或实时Ubuntu Touch根应用：

```sh
sudo python3 scripts/configure-phone-layout.py /absolute/ubuntu-touch-root
```

脚本先校验全部文件、备份到目标根的 `/var/backups/light-phone-layout-original.tar.gz`，再应用补丁。目标系统需有GNU patch。实时部署后用phablet用户执行 `gsettings set com.lomiri.Shell autohide-launcher true`，再重启light-lomiri.service。完整下拉菜单的宽高不随状态栏内容边距缩小。桌面时钟只在没有应用窗口、没有锁屏/应用抽屉/下拉面板时显示，不设置MouseArea。

时间使用Asia/Shanghai（UTC+8）。本机原先 `/etc/writable/localtime` 指向上海，但 `/etc/writable/timezone` 仍为Etc/UTC，RTC停在2010年；现已统一时区文字文件，并在NTP同步后使用busybox hwclock -w -u校准硬件时钟。RTC存UTC，界面显示北京时间。systemd-timesyncd保留自动联网校时，勿将硬件RTC当成本地时间重复加8小时。

overlay的light-datetime-indicator.service与70-light-datetime.conf确保每次Lomiri启动后都启动用户日期时间指示器，使用24小时显示。原生系统不通过完整LightDM会话启动，因此仅启用用户服务而不显式启动，并不能保证指示器运行。

最终实机验证：北京时间与桌面日期正确、顶部边缘文字完整；下拉顶部背景独立铺满两侧，不再露出桌面。

后续可按[短手势配置](GESTURES.md)缩短系统边缘滑动；左侧一次短滑同时展开Dock与应用列表。必须先基础界面、再短手势，二者有版本和部署顺序。

## 透明状态栏与较小文字（2026-11-15）

将顶部左右Label从large下调至medium，图标、4.5gu高度和2.5gu侧边距保持原设置。收起时只令panelAreaBackground的opacity为0，并隐藏其投影；背景颜色本身保留，使下拉面板继续使用原有全宽不透明顶部，通话提示也保留背景。WithCutouts和WithoutCutouts两条路径一并处理。

先应用基础布局和需要的短手势，再应用文字/基础透明补丁：

```sh
sudo python3 scripts/configure-phone-layout.py --statusbar /absolute/ubuntu-touch-root
```

此步骤的独立[补丁](../patches/lomiri-statusbar-style.patch)与[精确SHA清单](../metadata/statusbar-style.json)不改写历史基础布局。再次应用会识别已完成状态。需要GNU patch；手机缺少该工具时，可在电脑上准备对应QML，再核对手机所有before SHA后部署。原文件备份到目标根 `/var/backups/light-statusbar-style-original.tar.gz`。本机采用电脑离线生成/校验、手机按精确SHA部署；重启Lomiri后NRestarts=0，截图已确认桌面顶部透出壁纸、时间和电量文字变小。下拉交互尚未追加用户目视确认。

## 仅桌面透明与抽屉同步（同日后续修正）

打开应用时使用不透明顶部，应用列表展开时背景跟随滑动。上面的基础透明补丁之后，再执行最后一步（要求先应用短手势和statusbar补丁）：

```sh
sudo python3 scripts/configure-phone-layout.py --statusbar-context /absolute/ubuntu-touch-root
```

见[上下文补丁](../patches/lomiri-statusbar-context.patch)及[精确SHA](../metadata/statusbar-context.json)。Shell仅在atDesktop且没有锁屏/多任务时使用透明桌面背景；应用、下拉面板、锁屏及通话背景不透明。Launcher新增只读drawerRevealProgress，从实际drawer.x/width计算0至1，Panel背景的宽度和投影边界直接绑定该进度，不等待drawerShown在动画终点变true，也不再添加一条独立定时动画。返回桌面/收起抽屉时同样反向跟随。初次整条 opacity 渐变未匹配抽屉位移，已改为左对齐矩形随抽屉展开，不再把整条状态栏单独淡入。

手机原四个QML备份在 `/var/backups/light-statusbar-context-original.tar.gz`。本轮截图确认桌面顶部是壁纸色，Angelfish顶部是纯黑；Lomiri正常运行、NRestarts=0。手势动画仍待进一步实测。
