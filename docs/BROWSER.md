# Morph 浏览器原生修复

目标仅为预装Morph浏览器，未逐个修复其他应用。

## 三层问题

1. Qt6 Wayland平台插件虽存在，缺少xdg-shell等窗口协议插件，进程直接退出。补齐当前Qt6 6.10.2 ABI匹配的qt6-wayland、libqt6wlshellintegration6和libqt6waylandcompositor6，未升级整个Qt环境。
2. Morph AppArmor策略缺少本机原生GPU的设备发现路径。只给Morph添加三个明确的只读路径，见overlay的 `etc/apparmor.d/local/usr.bin.morph-browser`。`configure-browser-policy.py`只在主浏览器profile启用该local include，可单独reload；不关闭AppArmor或修改其他应用策略。
3. Qt调用系统libvulkan1-hybris，后者尝试加载已不存在的Android Vulkan库。实际core为PC=0，返回地址落在Qt6Gui的QBasicPlatformVulkanInstance::init。给Morph单独准备Ubuntu原生Vulkan loader，并用QT_VULKAN_LIB指定它；系统Hybris provider保持原样。没有安装Vulkan硬件驱动，初始化不支持Vulkan后正常退回OpenGL，不将其描述为Vulkan加速。

`light-morph-browser`启动包装器同时把Mesa shader cache放进浏览器自己的缓存目录，避免申请共享缓存写权限。`/usr/local/share/applications/morph-browser.desktop`覆盖正常启动入口，实机已验证从图标打开、输入网址、网页加载/滚动、退出再打开均正常。

## 复用

先准备固定的软件包与私有加载器：

```sh
python3 scripts/fetch-browser-runtime.py
```

来源、大小、包SHA256及加载器payload SHA256见 [元数据](../metadata/noble-browser-native-packages.json)。只下载/校验，Vulkan库提取到build/browser-native，不安装包、不连接手机。

在使用相同Qt6 ABI的Ubuntu Touch根上，安装三份Wayland依赖（不要dpkg安装这里的libvulkan1，保留Hybris包）：

```sh
sudo dpkg -i downloads/browser-runtime/libqt6waylandcompositor6.deb downloads/browser-runtime/libqt6wlshellintegration6.deb downloads/browser-runtime/qt6-wayland.deb
sudo install -Dm644 build/browser-native/libvulkan.so.1 /usr/lib/light-browser-native/libvulkan.so.1
```

部署overlay中的包装器、desktop文件和local权限片段后，在手机上执行：

```sh
sudo python3 scripts/configure-browser-policy.py / --reload
```

离线rootfs可传其绝对路径且不加--reload。不要将这些命令用于宿主机发行版；脚本检查VARIANT_ID=touch和预期Morph策略布局。正常桌面入口会选中包装器，主浏览器及子进程实测仍在morph-browser(enforce)中。没有在启动器添加--no-sandbox或禁用AppArmor；内核Seccomp实测为0，不能将本次功能验证等同于浏览器沙箱安全审计。

诊断core、用户浏览数据和原始日志不上传。只记录测试结果，不宣称所有站点、媒体解码、WebGL或其他应用均可用。

## 手机比例（2026-11-15）

调整前实机网页 `innerWidth=1080`、`devicePixelRatio=1`，且用户设置开启了桌面模式。
窗口本身已经铺满1080px，但网页按桌面宽度排版，文字很小。

包装器现在仅给 Morph 设置 `QT_SCALE_FACTOR=1.8`、
`QT_SCALE_FACTOR_ROUNDING_POLICY=PassThrough` 和 `GRID_UNIT_PX=10`。
按1080/1.8计算，网页预期得到600个逻辑像素；控件仍保持每gu约18个物理像素，其他应用和桌面缩放不改。
默认页面缩放保留100%，没有拉伸画面，也没有更改视频的宽高比。

同时在用户的浏览器设置中关闭桌面模式。原生显示初始化时物理对角线曾短暂为0，
Morph 的 UserAgent02 会先选择unknown/桌面标识；
[手机UA补丁](../patches/morph-mobile-user-agent.patch) 将此设备的0mm回退设为small。
有效的大屏尺寸判断及用户主动切换桌面模式仍保留，UA中的Chromium版本由浏览器动态读取。
早期2.25倍方案实测页面与HTTP请求均包含Mobile标识、单列480逻辑像素，界面比例偏大；最终采用1.8倍缩放，未重复DOM测量。
证据见 [测量](../evidence/morph-mobile-layout.json)。

复用时先退出浏览器，部署新包装器，按
[精确文件SHA和包版本](../metadata/morph-mobile-layout.json) 验证再应用UA补丁：

```sh
sudo patch -d /absolute/UT/root -p1 --forward < patches/morph-mobile-user-agent.patch
```

然后在 Morph 设置中关闭“桌面模式”，常规缩放保持100%；关闭/重开浏览器使进程缩放生效，
旧网页需要刷新。若QML编译缓存未更新，只清除该用户的
`~/.cache/morph-browser/qmlcache/` 后重开，不删除书签、历史、Cookie或会话数据。
本机没有保留 `QML_DISABLE_DISK_CACHE`、诊断Timer或日志探针。

这是针对当前原生显示DPR=1与固定Qt6包的设备适配；后续更换显示缩放或Qt版本时应重新测量。
部分网站仍只有桌面版，可用网页自己的缩放或阅读模式；没有修改网站内容。
