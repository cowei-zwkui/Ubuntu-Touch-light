# Task Manager：CPU、内存和进程

安装Ubuntu Noble arm64的LXTask 0.1.10-2build2，显示全机CPU、内存及进程CPU/RSS。来源URL、大小与SHA256在[元数据](../metadata/noble-lxtask.json)。当前原生rootfs已有其GTK3依赖；不需要安装额外桌面环境。

核对deb后，按以下顺序准备唯一入口：

```sh
dpkg -i lxtask.deb
dpkg-divert --local --rename --add /usr/share/applications/lxtask.desktop
```

然后部署overlay里的这三个文件到同名位置：

- `/usr/local/bin/light-system-monitor`，权限755。
- `/usr/share/applications/lxtask.desktop`，权限644。
- `/usr/share/icons/hicolor/scalable/apps/light-task-manager.svg`，权限644。

必须先设置diversion，再写入适配desktop；这样发行版原始入口保存在.desktop.distrib，升级包也遵守该映射。旧版曾将适配desktop放在/usr/local/share/applications，升级时移除该旧入口，避免Lomiri同时显示两个同ID应用。若整套overlay先于deb安装，完成diversion后需重新部署这三个文件。

应用名称为Task Manager／任务管理器，应用ID为lxtask。包装器以phablet普通用户在现有Xwayland运行GTK3，GDK_SCALE=2放大字号；图标使用自带SVG绝对路径，不依赖原rootfs缺失的主题图标。用户会话可运行 `lomiri-app-launch lxtask`，Dock项为 `application:///lxtask.desktop`。

实机验证 CPU/内存刷新、列表滚动、退出后从图标重开正常。View菜单可切换进程范围。未把个人文件或完整进程命令行截图上传仓库。
