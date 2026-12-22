# Ubuntu Touch 开机画面

本机目前分两段显示：MTK bootloader 的静态 Ubuntu Touch 图案，接着 Linux 上 Plymouth 的三颗动态圆点，然后进入 Lomiri。bootloader 本身、内核与 boot_b 未更换。

## 已实测的布局

原始 light logo 分区为 48 MiB，MTK 512 字节头，51 个 zlib 资源。第0、38帧是 1080×2408 BGRA Redmi / Powered by Android 开机图，第44帧还带顶部解锁小图标。其他帧含充电图案、Fastboot和错误提示，尾部还有原厂证书块。

`build-boot-logo.py` 替换第0、38、44帧的既有压缩槽，前两帧容量24343字节，第44帧25236字节。保留44帧顶部256行的解锁标记；图案从y=670开始。全部其他字节，包括资源偏移、48个其他帧、证书块，都保持原样。脚本校验已测试原图SHA256，并逐个解压验证51帧。证书保留不等于新内容已签名；本次只在BL已解锁的原设备验证，不保证其他固件或锁定设备接受。

```sh
python3 scripts/build-boot-logo.py /path/to/own/original-logo_b.bin /path/to/new-logo_b.img
```

需 Pillow。默认图案PNG在 rootfs overlay 的 Plymouth主题目录，SVG设计源在 `assets/boot/`。输出镜像包含原厂资源，不随仓库分发。产物哈希与尺寸见 [证据](../evidence/boot-logo.json)。脚本不连接或刷写设备。

原设备分别从各自原始备份生成并经Fastboot写入logo_a和logo_b，各槽自己的尾部证书均保留。写入后两槽读回SHA256与生成结果一致，并成功启动Ubuntu Touch，Lomiri和键盘 NRestarts=0。实机确认启动仅显示 Ubuntu Touch 图案，桌面正常。恢复时应使用各槽自己的原始备份，保持BL解锁；不要将别的设备logo直接套用。

先前仅修改0帧（即使两槽都改）仍显示原厂安卓图案。完整检查51帧后发现38、44也是Redmi图案；补齐后用户实机确认残留消失。不能仅凭刷写成功或Plymouth出现就认为早期启动图已替换。

## Linux 动画

overlay 中的 `light-boot-splash.service` 在GPU就绪后运行Plymouth，持续4秒并释放DRM，再启动Lomiri。主题通过script插件轮流点亮3个圆点；已用KMS截图确认图案和圆点可见，普通重启确认服务成功退出、桌面自动启动。

启动脚本有退出清理，服务超时12秒；Lomiri只Wants/After此服务，动画失败不会成为桌面的Requires依赖。没有改动启动镜像和内核命令行，也没有使用Android bootanimation服务。若需禁用动画，删除 `light-lomiri.service.d/50-light-boot-splash.conf` 并daemon-reload，下次启动即跳过。

## 手机上的安卓备份清理

已按设备所有者要求删除旧Alpine根的 `root/vendor_b-original.img`（718610432字节）和 `root/super-head.bin`（1048576字节），共719659008字节，约686 MiB。两者未被当前系统引用。主机原始分区备份保留；未擦除实际super、校准分区、当前Ubuntu根或Alpine恢复根。清理属于原设备的一次性维护，不设置自动删除服务。

关机充电补充：保留充电资源不等于充电界面可用。实测关机插线仍停在Ubuntu静态图，无实时电量。桌面百分比已修复，原生关机界面尚未打通，见 [电源说明](POWER.md)。
