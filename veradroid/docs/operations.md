# 设备操作

只想保存代码时，完成 [README 的拷贝步骤](../README.md) 即可。下面的写入操作仅用于恢复或部署。当前导出文件来自已经定制好的 Kindle，无需写回同一台设备。

## 1. 确认环境

在韩立桌面选择「设置 → 完全退出」，确认关闭 Android。返回 Kindle 后接入 USB。以下命令在同一个 Mac 终端会话中执行。先确认设备已有可启动的 Mini Legacy，版本应为 0.1.0，build 应为 0.4.76。不同版本请先在副本中移植补丁。

```sh
cd "$HOME/Project/kindroid/veradroid"
K=/Volumes/Kindle
cat "$K/veradroid-mini/version" "$K/veradroid-mini/build"
shasum -a 256 -c SHA256SUMS
rsync -rniv overlay/ "$K/"
```

若版本不符、校验失败、出现非预期路径或设备未挂载，请停止。预览中的文件可能仅有时间戳差异，可加 -c 按内容比较。

## 2. 备份将被覆盖的文件

备份放在 Mac 上。记录原先不存在的文件，方便回退时辨认新增项。下列命令只读取设备。保留输出的备份路径。

```sh
B=$(mktemp -d "$HOME/kindroid-backup.XXXXXX") &&
mkdir "$B/files" &&
python3 - "$K" "$B" <<'PY'
import pathlib, shutil, sys
k, b = map(pathlib.Path, sys.argv[1:])
assert (k/'veradroid-mini/boot/veradroid.sh').is_file()
assert (pathlib.Path('overlay/HanliDesk/HanliDesk.apk')).is_file()
with (b/'added.txt').open('w') as out:
    for p in sorted(pathlib.Path('overlay').rglob('*')):
        if not p.is_file() or p.name.startswith('.'): continue
        rel = p.relative_to('overlay')
        dest = b/'files'/rel
        if (k/rel).is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(k/rel, dest)
            assert dest.read_bytes() == (k/rel).read_bytes()
        else:
            print(rel, file=out)
print(b)
PY
```

## 3. 部署

备份成功后再执行。仅合并 overlay 内的文件。不要同步整个项目，也不要使用 --delete。若本地已改动源码，先按开发文档重新构建并核对待部署内容。

```sh
test -f "$B/added.txt" &&
test -f "$K/veradroid-mini/boot/veradroid.sh" &&
rsync -rc --exclude='.*' overlay/ "$K/" &&
rsync -rcni --exclude='.*' overlay/ "$K/"
```

第二次检查应无内容差异。仅显示 .f..T.... 表示时间戳不同。确认 HanliDesk/use-stock 不存在，否则会沿用原桌面。经 Finder 弹出 Kindle，断开 USB，从书架打开 VeraDroid Mini。首次安装或 APK 哈希变化时，启动脚本会尝试安装 APK。

## 4. 验收与排查

1. 查看书架封面、启动进度条和韩立桌面。检查日期、电量与微信读书入口。
2. 打开微信读书，测试翻页和设置面板。调整刷新模式后重新进入设置，确认保存。
3. 休眠、唤醒，检查屏保与阅读恢复。测试「返回 Kindle」及再次进入，最后用「完全退出」关闭 Android。
4. 若自动返回 Kindle，重新连接 USB 后查看以下信息。

```sh
grep -i 'hanli' "$K/veradroid-mini/logs/start.log" | tail -40
shasum -a 256 "$K/HanliDesk/HanliDesk.apk"
cat "$K/veradroid-mini/state/hanli-installed.sha256"
```

Hanli install 相关报错需检查 APK 和签名。首次安装失败时可能还没有哈希记录。Hanli UI ready 表示界面已应答，随后检查 HOME selected 或 stock kiosk disabled。若启动后 25 秒内未收到应答，脚本会尝试返回 Kindle。

## 5. 切回原桌面与恢复文件

保留定制脚本时，连接 USB 后执行以下命令，再弹出并启动一次 Mini，让脚本重新启用原版 Kiosk。该开关只切换桌面，进度条等修改仍会保留。

```sh
touch /Volumes/Kindle/HanliDesk/use-stock
```

如要恢复韩立桌面，完全退出后重新连接，移走开关文件，再弹出启动。

```sh
mv /Volumes/Kindle/HanliDesk/use-stock "$HOME/use-stock.$(date +%s)"
```

若要还原部署前的文件，先完成一次原桌面启动并退出，保持 use-stock 生效。重新连接后将 B 设为第 2 步的实际备份路径，K 设为 /Volumes/Kindle。先预览，再恢复。

```sh
cat "$B/added.txt"
rsync -rcni "$B/files/" "$K/"
```

确认备份和设备无误后执行以下命令。末次检查应无内容差异。

```sh
test -f "$B/added.txt" && test -f "$K/veradroid-mini/boot/veradroid.sh" &&
rsync -rc "$B/files/" "$K/" && rsync -rcni "$B/files/" "$K/"
```

按 added.txt 逐项核对新增文件，只移走确认不再使用的项目。若备份本身已有定制，恢复后按需移走 use-stock。此操作不卸载 Android 内的 APK，也不恢复系统镜像或应用数据。
