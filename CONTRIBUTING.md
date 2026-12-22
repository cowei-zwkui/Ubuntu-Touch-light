# 继续移植

先阅读 [移植状态](docs/STATUS.md) 和 [构建说明](docs/BUILD.md)。提交修复时请说明机型/product、内核与 rootfs 版本、触发步骤、修改原因和实际验证结果。

```sh
python3 scripts/validate-repository.py
```

内核修复使用可审阅 patch，并同步构建配置或源码锁定信息。更新二进制时同时更新 manifest、SHA256SUMS 和对应源码。不要仅上传无法追溯源码的内核。

新功能在实机确认前标记为未验证；不要把命令成功、服务 active 或图片显示当作触摸/键盘/后台服务功能的完整验证。提交时请注明测试环境和已知限制。

提交日志前去除 serial、CPUID、MAC、账户信息、SSH 密钥、授权公钥、分区备份和个人路径。完整 rootfs、原始 boot.img、initramfs、厂商固件和校准分区保留在本地。默认 `.gitignore` 只提供基础排除，不能替代审阅文件内容。

新增独立代码使用 MIT 许可证；对上游已有代码的修改遵循其原有许可证，并保留版权与来源声明。详见 [NOTICE](NOTICE.md)。
