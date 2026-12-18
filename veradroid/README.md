# Veradroid · 韩立桌面与 Mini 定制

从 Kindle 提取的 VeraDroid Mini Legacy 0.1.0 定制文件。原版安装包和设备的 `veradroid-mini/build` 都是 **0.4.76**。两边的 manifest.json 另记为 0.4.4（c6a7a82），原文保存在 patches/base.json。核对版本时请同时检查 build 文件和原始脚本。

## 拷贝到 Mac

连接 Kindle，确认挂载点是 /Volumes/Kindle。在终端执行以下命令。mkdir 在 veradroid 已存在时会停止，以免覆盖本地修改。源目录末尾的斜线表示复制目录内容，包括 .gitignore。

```sh
mkdir -p "$HOME/Project/kindroid" &&
mkdir "$HOME/Project/kindroid/veradroid" &&
rsync -r --exclude='._*' --exclude='.DS_Store' /Volumes/Kindle/kindroid-export/veradroid/ "$HOME/Project/kindroid/veradroid/" &&
cd "$HOME/Project/kindroid/veradroid" &&
shasum -a 256 -c SHA256SUMS
```

所有条目均应显示 OK。若已有目标目录，用 rsync 的 -rniv 选项代替 -r 单独预览差异，先保存本地修改。复制无需解压或 Git 提交。

## 导航

- [备份、部署、验收与回退](docs/operations.md)
- [修改桌面、签名打包与移植补丁](docs/development.md)
- `overlay/` 按 Kindle 根目录结构保存 27 个文件。HanliDesk 下有源码、资源及现成的 APK。documents 下是书架入口。veradroid-mini/boot 下有 16 个改动脚本。
- `patches/` 记录相对原版的变化。新增的 HanliDesk 单独放在 overlay 内。未收录系统镜像、安装包、用户数据、运行日志或私钥。

| 补丁 | 涉及的脚本 | 功能 |
| --- | --- | --- |
| 01-launcher | VeraDroid-Mini.sh | 书架内嵌 PNG 封面 |
| 02-desktop | action、veradroid、afterboot、cmd、vdd、watchdog | 默认桌面、面板与回退 |
| 03-transitions | common、lib/framework、splash、bootwatch | 启动和返回进度、错误提示 |
| 04-sleep | saver、sleep | 休眠与 Kindle 屏保 |
| 05-maintenance | localupdate、media、storage、sysgrow | 离线更新、文件整理与扩容提示 |

归档时已在原版副本中应用全部补丁，逐字节比对 17 个文件，并核对 APK 内的清单、DEX 和资源。未在真机重新启动测试。
