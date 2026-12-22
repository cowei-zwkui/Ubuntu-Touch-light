# 横向重叠的运行应用卡片

采用左右重叠、横向切换布局。最终居中卡片在前，相邻卡片逐渐缩小露出两侧；点卡片切换，原有上滑关闭手势保留。卡片保留应用画面比例，不沿用旧预览的方形容器。竖屏下预览高度约为多任务区域60%，宽度约为屏幕60%；实机竖屏检查通过。

最初原生拖动被反馈太灵敏；0.65拖动倍率并限制惯性的版本又被反馈迟钝。最终采用0.85拖动倍率，撤销额外最大速度/减速度设置，恢复原生惯性，允许一次连续划过多张卡片。没有限制一次只能切一张。滑动静止120ms后对齐最近卡片；仍在惯性滑动时不会强制中断。最后这项撤销限制后的手感尚未再次进行手势实测。

## 复用

先部署基础手机布局和短手势，再执行：

```sh
sudo python3 scripts/configure-phone-layout.py --spread-stack /absolute/ubuntu-touch-root
```

[补丁](../patches/lomiri-spread-stack.patch)和[五文件SHA清单](../metadata/spread-stack.json)绑定当前Lomiri版本。此步骤不改状态栏文件；可与statusbar/context步骤独立组合。GNU patch在主机离线根上应用也可，部署前必须核对手机before SHA。再次运行会验证已应用状态。重启Lomiri重新加载QML，会结束当前应用会话。

- SpreadMaths按浮动contentX计算相对索引、居中位置和前后顺序；卡片z始终低于多任务浮动输入层。
- DecoratedWindow新增preservePreviewAspect开关，仅由手机Stage启用；保留原客户端宽高再等比缩放，不让手机预览容器强制变成正方形。桌面windowed模式不启用此开关。
- FloatingFlickable新增inputScale，默认1保持原组件行为，仅多任务实例设0.85；横滑输入按比例传递，卡片间距不变。
- 保留原垂直关闭、右边缘进入多任务和短划切上一应用的识别规则。

离线补丁/幂等检查及五个实时QML SHA通过，Lomiri运行、NRestarts=0，无新QML语法或绑定错误。当前只验证此手机竖屏，不宣称横屏、桌面多工作区或大量应用性能全部通过。

## 恢复

新安装脚本备份到目标根 `/var/backups/light-spread-stack-original.tar.gz`。本机迭代时初始备份只有三个文件，因此另生成并逐个SHA核对了完整五文件原始备份 `/var/backups/light-spread-stack-full-original.tar.gz`；要回退本机最终版，使用后者，再重启Lomiri。其他aspect/sensitivity归档是中间试验回退点，不是整套原始基线。
