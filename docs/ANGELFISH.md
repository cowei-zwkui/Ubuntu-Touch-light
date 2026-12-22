# Angelfish 手机浏览器

当前移动浏览器为 KDE Angelfish 24.12.3，使用底部导航、移动模式和独立2倍缩放。旧版23.08.5能够显示Google主页，但搜索遇到HTTP429验证页及脚本错误，未设为默认。

新版运行在现有UBports Qt6 Core/Gui 6.10.2、WebEngine 6.11.2上。缺少的KF6及辅助运行库从Ubuntu官方Plucky ARM64包提取至 `/opt/light-angelfish-qt6`，只通过本应用的加载路径使用，未全局安装Plucky软件包。此组合为设备试验，不是上游支持的发行版组合。

## 离线准备及部署

```sh
python3 scripts/fetch-angelfish-runtime.py
```

脚本按 [固定清单](../metadata/angelfish-qt6-runtime.json) 校验全部152个包的大小和SHA256，并提取至 `build/angelfish-runtime`。它不会安装到宿主机或连接手机。把该目录内容复制至手机 `/opt/light-angelfish-qt6`，再部署overlay里的 `usr/local/bin/light-angelfish` 和 `usr/local/share/applications/org.kde.angelfish.desktop`。还需要BROWSER.md记录的私有原生Vulkan loader、现有Wayland/Maliit环境。

不要对这些deb执行全局 `dpkg -i`。清单明确记录Qt私有ABI依赖差异和私有辅助库版本覆盖；动态链接检查通过不代表所有运行时插件兼容。当前可启动并显示网页，但只有已完成的交互测试才记为通过。若更换Qt/KF版本，应重新验证。

入口部署后，先关闭Angelfish，在手机桌面用户的终端执行：

```sh
python3 /path/to/scripts/configure-angelfish-user.py
```

它将HTTP/HTTPS/HTML默认和Dock的Morph项改为Angelfish，用官方 `lomiri-update-directory` 工具注册overlay中的URL规则，不直接编辑SQLite缓存。先备份当前用户的 `~/.config/mimeapps.list` 和 `gsettings get com.lomiri.Shell.Launcher items` 输出；若清除了URL dispatcher缓存，可重跑该步骤。

用户配置、数据和缓存分别放在 `~/.config/light-angelfish-qt6`、`~/.local/share/light-angelfish-qt6`、`~/.cache/light-angelfish-qt6`，避免加载旧版试验会话。未迁移Morph的书签、Cookie或密码，也未删除原有数据。

## 验证范围

新版通过主程序 `ldd -r` 检查，移动界面、网页和导航栏已实机显示。实机验证 Google 搜索、页面比例、键盘、滚动和菜单正常，并以两倍缩放通过启动入口重开。HTTP/HTTPS/HTML默认和Dock均已替换。Gio打开链接及Lomiri URLDispatcher TestURL/DispatchURL通过，返回org.kde.angelfish。Google的HTTP429属于服务端限流/验证，不能通过改缩放保证消失，也不自动绕过验证。

当前日志仍有QtFeedback缺失（触觉效果）、广告过滤脚本接口等提示；不宣称触觉、广告过滤、所有站点或媒体解码均可用。主进程当前AppArmor标签为unconfined，与Morph的enforce策略不同；启动器没有添加 `--no-sandbox`，本次未做Chromium隔离或安全审计。

回退时恢复原来的默认/Dock设置，并使用保留的Morph入口；原来的Qt5试验前缀和用户数据不属于必需部署内容。手机部署前的入口、Dock和MIME配置备份仅保存在私有工作区，不随仓库发布。

## 返回按钮

手机实测仅写系统默认文件未让返回按钮生效；最终在当前用户 `~/.config/light-angelfish-qt6/angelfishrc` 的 `[NavigationBar]` 中明确设置 `navBarBack=true`，正常重开后实测返回已恢复。复用的configure-angelfish-user.py已包含该步骤，要求先关闭浏览器，避免运行中的设置保存覆盖修改。

它启用原生底栏返回按钮，有上一页记录时显示；首次页面/新标签没有历史时仍隐藏，不模拟系统返回，也不覆盖网页。

## 卸载原 Morph

本机已卸载 `morph-browser-qt6` 及依赖它的 `morph-webapp-container-qt6`，删除自建Morph图标/启动包装器和local AppArmor片段；Angelfish保留为默认。历史Morph修复源码仍在仓库，不能据此推断手机仍装有该应用。

验证Angelfish并设为默认后，可在手机root下执行：

```sh
python3 /path/to/scripts/remove-morph-phone.py
```

脚本先做dpkg无操作依赖检查，拒绝force移除；只移除上述两个包和明确列出的自建入口，不运行apt修复依赖或autoremove。原生Qt/Mesa/Vulkan、共享QML模块和个人浏览数据保留。自建入口与原包版本备份在 `/var/backups/light-morph-removal`，不包含原始deb；如需恢复，还要自行准备记录版本的软件包。

本机APT已有libglx/libglapi版本依赖不一致，不能把卸载当作升级图形环境的机会。整份旧overlay再次部署后会带回Morph自建入口，需在最后重新运行此清理步骤。文档前面的Morph回退说明指卸载前；现在应先重新安装对应包再恢复入口。
