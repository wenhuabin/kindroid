# Kindroid

Kindroid 保存了从 Kindle Oasis 3（2019 款）导出的韩立桌面（HanliDesk）和 VeraDroid Mini 定制脚本。定制内容包括从 Kindle 书架启动 Mini、选择默认桌面、显示启动与返回进度，以及休眠时切换到 Kindle 屏保。

仓库包含桌面源码、已打包的 APK 和相对原版的补丁。系统镜像、Mini 安装包和签名私钥需另行准备。

## 使用前确认版本

部署需要设备上已有可正常启动的 **VeraDroid Mini Legacy 0.1.0，build 0.4.76**。原版清单另记为 `0.4.4`，请以设备上的 `veradroid-mini/version` 和 `veradroid-mini/build` 文件核对版本。版本不符时，先在原版副本中移植补丁，避免直接覆盖设备文件。

在仓库根目录运行以下命令即可校验归档清单中的文件，无需连接 Kindle。

```sh
cd veradroid
shasum -a 256 -c SHA256SUMS
```

所有条目应显示 `OK`。写入设备前，请按[设备操作指南](veradroid/docs/operations.md)预览变更并备份将被覆盖的文件。

## 文档与源码

| 目标 | 入口 |
| --- | --- |
| 了解机型、固件和墨水屏适配 | [硬件档案](veradroid/docs/hardware.md) |
| 从 Kindle 导出文件、查看各补丁的作用 | [归档说明](veradroid/README.md) |
| 部署、验收或回退 | [设备操作指南](veradroid/docs/operations.md) |
| 修改桌面、签名打包或移植补丁 | [开发指南](veradroid/docs/development.md) |
| 查看桌面界面和 Android 实现 | [HanliDesk](veradroid/overlay/HanliDesk/) |
| 查看启动和休眠逻辑 | [Mini 启动脚本](veradroid/overlay/veradroid-mini/boot/) · [原版差异补丁](veradroid/patches/) |
