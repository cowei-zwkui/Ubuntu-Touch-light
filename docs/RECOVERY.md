# 恢复与备份

本项目不提供他人的分区备份。各设备必须先保存自己的 boot、vbmeta、dtbo、启动链及关键校准分区，并保存在仓库之外；保存哈希、分区表和读取工具版本。不要混用其他设备的 nvram/nvdata/persist/protect 等镜像。

## 恢复准备

在修改前保留自己设备的可启动 boot 镜像、分区备份及用户数据备份；当前仓库提供源码和独立内核产物。

原设备 boot_b 使用 UFS 启动写保护，Linux 中直接写会返回 DATA PROTECT；已有验证的 Fastboot 或 BROM 路径用于恢复。不要因写保护报错而盲目修改分区表。

## 能进入 Fastboot

1. 核对实际 serial、product、slot 与 unlocked；只对自己设备操作。
2. 选择自己已验证能启动的 boot 镜像并核对哈希。这里的历史哈希只属于最初那台机器。
3. 在明确目标为测试槽 b 时，手工恢复 `boot_b`，再重启验证 SSH、根挂载和 UI。

不要使用 `fastboot boot` 来判定候选内核成功：原设备的 LK 在此路径曾崩溃并退回旧系统。

## 无法进入 Fastboot

原设备曾通过 MTK BROM 工具恢复 boot_b，并进行逐字节回读校验。但 BROM 流程依赖机型、安全状态、分区映射与驱动，仓库不提供自动刷写或硬编码偏移的脚本。先保存 pstore/ramoops、USB 枚举和工具日志，再使用自己的已验证恢复流程。

用户空间 120 秒试验看门狗不能覆盖 0.278 秒的内核 panic，也不能保证所有黑屏都能恢复到 Fastboot。

## 恢复 Android

Linux 安装已改变原 userdata 布局。仅恢复 boot/vbmeta 并不恢复 Android 用户数据，可能仍需原厂恢复环境重建数据区。此次工作不解除原企业服务器/账号绑定。不要回锁 BL。
