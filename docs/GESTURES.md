# Redmi light 短手势

本机GRID_UNIT_PX=18。降低完成系统手势所需的距离，保留边缘起手与最短位移检查。左侧 Dock 和应用列表同时展开，不再区分短滑Dock、长滑应用列表。

| 操作 | 原距离门槛 | 本版门槛 |
| --- | --- | --- |
| 左侧打开Dock与应用列表 | Dock约63px，应用列表约378px | 一次超过36px的右滑同时打开 |
| 顶部下拉自动展开 | 约半个面板高度 | 上限180px |
| 面板上收 | 约面板可拖高度的1/6 | 上限108px |
| 滑开锁屏封面 | 约半屏宽 | 上限180px |
| 右侧短滑切上一应用 | 36px | 27px，保持单向滑动条件 |
| 右侧进入多任务 | 屏宽35%，本机约378px | 屏宽22%，本机约238px，最多252px |

下拉、上收、锁屏保留36px最小手指位移，并继续按原速度/方向规则判断是否自动完成；快划时可在更短距离完成。表中为本机的判定门槛，非所有触摸情形的固定物理距离。滑动封面不改变密码或认证流程。

## 部署顺序

先应用[手机界面补丁](PHONE-UI.md)，再执行：

```sh
sudo python3 scripts/configure-phone-layout.py --gestures /absolute/ubuntu-touch-root
```

脚本校验[六个文件的精确前后SHA](../metadata/short-gestures.json)，拒绝未知版本；保存到目标根的 `/var/backups/light-short-gestures-original.tar.gz` 后应用[差异](../patches/lomiri-short-gestures.patch)，重复执行会验证已应用状态。实时系统部署后重启light-lomiri.service使QML重新加载。基础界面和手势是有顺序的两个补丁，不要在短手势之后重复应用旧基础补丁。

本机部署后桌面重载正常，无新增QML错误；实际手势操作通过。
