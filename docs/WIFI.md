# 原生 Wi-Fi：MT6833 / gen4m

已在本机联网，密码输入、网页访问实机正常；普通重启后自动连接已保存网络。SSH仍走USB，HTTPS另用SO_BINDTODEVICE=wlan0测试返回200，确认没有借用USB网络。

## 根因与配置

内核已有匹配的wmt_drv、connfem、wmt_chrdev_wifi、wlan_drv_gen4m模块，但原生rootfs缺少固件和Android连接服务的替代实现。

使用固定Thunder OS上游的 `thunder_wmt.py`，原样安装为 `/usr/lib/thunder/wmt/thunder-wmt`，许可证及哈希见 [来源](../metadata/wmt-userspace-source.json)。两个服务分别初始化CONNSYS并保持launcher连接、读取NVRAM及打开Wi-Fi。启动顺序排在USB/SSH之后，失败不阻塞维修连接。不要在运行时rmmod WMT核心模块。

`/etc/thunder/wmt.conf` 是helper自行解析的键值格式，列表使用不加引号的空格分隔项，不是shell脚本。Wi-Fi服务先执行nvram-check；通过debugfs只读读取nvdata的 `/APCFG/APRDEB/WIFI`，成功应用2050字节原厂MAC/射频校准。没有写nvdata或复制别的设备MAC。

NetworkManager只管理wlan0，排除驱动额外创建的ap0、wlan1、p2p0。wireless-regdb版本与校验在 [元数据](../metadata/noble-wireless-regdb.json)，未强制更改国家码。

## 从自己的设备提取固件

部署overlay后，在设备root终端运行：

```sh
light-extract-wifi-firmware
systemctl enable --now thunder-wmt-connsys.service thunder-wmt-wifi.service
```

提取器验证Android LP几何、元数据头及表的SHA256，读取当前槽的vendor逻辑分区，仅支持已测试的单一linear extent。用read-only loop和debugfs读取 `/firmware`、`/etc/firmware`，不挂载或改写super，不保存vendor镜像；结束自动卸载loop。要求python3、util-linux和e2fsprogs，固件从设备所有者自己的原厂分区获取，不在仓库分发。新脚本再次提取的15个文件哈希与初次实测完全一致。

固件清单见 [哈希记录](../metadata/light-wifi-firmware.json)。不同原厂ROM版本可能不同，不能把其他设备的校准数据套用。

Wi-Fi密码框属于桌面本身，另需65-light-shell-input.conf给Lomiri启用Maliit输入法；否则列表可见但密码框不弹键盘。密码由用户在手机输入，代码/补丁不含网络名称或密码。

当前实测为2.4GHz连接；5GHz、反复开关无线、长时间运行、挂起恢复、热点尚未验证，不由当前结果推断。

## 重启后的附近网络列表刷新

后续实测：设备能自动连回已保存网络，但附近AP缓存会退化为仅当前网络；手动iw/NM扫描可立即找到多个网络。新增light-wifi-scan.service、timer及NetworkManager的90-light-wifi-scan dispatcher，启动/重连请求刷新，亮屏每60秒刷新一次；通过Mir查询确认息屏时跳过，Wi-Fi关闭时也跳过。不改连接配置、不输出SSID、不重载射频或改变校准；不加入额外polkit放行规则。

```sh
systemctl enable --now light-wifi-scan.service light-wifi-scan.timer
```

服务退出为inactive(success)是正常oneshot行为，timer应保持active。重启后未从电脑手动扫描，缓存自动出现7个网络，设置列表和界面实机正常。
