# 精简应用（2026-11-15）

已移除笔记、天气、联系人、信息（英文Messaging）和电话，并清理对应的本地应用数据。应用注册与程序文件均已核对，不只是隐藏图标。

| 应用 | 安装来源 | 移除项 |
| --- | --- | --- |
| 笔记 | 预装Click | notes.ubports 1.0.2 |
| 天气 | 预装Click | weather.ubports 6.3.0 |
| 联系人 | deb | lomiri-addressbook-app |
| 信息／Messaging | deb | lomiri-messaging-app |
| 电话 | deb | lomiri-dialer-app |

Click应用需从 `/usr/share/click/preinstalled` 数据库注销用户和全局注册，再核对版本目录已被Click移除。本机构建使用systemd用户总线，旧Click钩子会查找不存在的dbus-session文件并可能发出警告；以实际注册、程序目录和应用入口检查为准。显式指定 `--root=/usr/share/click/preinstalled`，否则可能在默认/opt数据库中找不到预装版本。

通讯三包受ubuntu-touch与ubuntu-touch-android9plus元包依赖约束。这两个元包本机只有文档和依赖清单，已与三个应用一并purge；Lomiri、键盘、浏览器、驱动等实际组件仍在。没有执行autoremove或全量修复apt依赖，以保留原生移植已配好的Mesa组合。

删除前还需处理UBports的workaround-session-migration-mtime只读overlay：仅在对应挂载的source为workaround-*-mtime时卸载 `/usr/share/session-migration/scripts` 和 `/usr/share/user-session-migration/scripts`，然后purge应用，最后重启workaround-session-migration-mtime.service。否则dpkg会在删除迁移脚本时报EROFS，留下half-installed状态。本机最后dpkg --audit已通过，无残留半移除包。

本地数据清理包括这些应用的XDG配置、缓存、旧名称迁移目录，以及短信/通话history数据库、Evolution地址簿。清理时先停止history daemon和addressbook factory；不复制这些数据到新备份。Dock中对应入口也已移除，重载Lomiri后应用清单中五项均不存在。

本机原完整rootfs备份早于这次精简，恢复它会带回预装应用。如需相同精简状态，应在恢复所有补丁后按此记录再次移除；不能只恢复Dock列表就当作卸载。
