# 时钟铺满手机屏幕

Clock Click 4.1.1 的根 `Window` 有 `maximumWidth: units.gu(55)`。
本机 GRID_UNIT_PX=18，该上限为 990px，小于 1080px 屏幕宽度，右侧露出 90px 桌面。
删除这一行后，Lomiri 的 staged 手机布局即可让应用铺满可用宽度。
顶部系统状态栏仍由桌面管理，不需要给时钟强制独占全屏。

源补丁为 `patches/clock-full-width.patch`，原/新文件 SHA256 和确切 Click 版本记录在
`metadata/clock-layout.json`。只针对该版本文件，包升级后先重新检查，勿盲目套用。
部署到离线根（先校验原文件 SHA）：

```sh
patch -d /absolute/UT/root -p1 --forward < patches/clock-full-width.patch
```

已在运行手机改动并关闭、重新启动时钟；普通重启后再次打开，DRM 截图确认应用仍铺满 1080px。
没有改动时钟数据库、世界时钟列表、闹钟或系统其他应用的窗口尺寸。
原 QML 在本机 `/root/light-clock-before-20261115/lomiri-clock-app.qml`。
恢复该文件并重新打开时钟即可回退。
