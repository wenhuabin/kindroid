# 开发、打包和补丁移植

在 Mac 上进入 `~/Project/kindroid/veradroid`。原始归档自带可用的 HanliDesk.apk，仅恢复原样时可以跳过构建。

## 修改位置

| 目标 | overlay/HanliDesk 下的文件 | 生效方式 |
| --- | --- | --- |
| 首页、设置与图标 | assets/index.html、desk.css、desk.js、图片 | 重打 APK |
| Android 桌面及面板 | src/activities.py、src/dex.py | 重打 APK |
| 清单及签名流程 | src/package.py | 重打 APK |
| 桌面选择、安装、偏好与电量 | src/host.sh | 同步脚本并完全退出后重启 Mini |

Mini 端入口为 overlay/veradroid-mini/boot/veradroid.sh。书架封面位于 overlay/documents/VeraDroid-Mini.sh 第 4 行的 PNG 数据。修改脚本后可在 Mac 检查语法，避免直接在 Mac 执行 Kindle 的启动脚本。

```sh
find overlay -name '*.sh' -exec sh -n {} \;
```

## 在副本中构建

准备 Python 3、OpenSSL、原签名私钥和配套 PEM 证书。将下面的两个示例路径换成实际路径。签名文件留在仓库外。没有原密钥时保留归档 APK，换签后可能无法覆盖安装。

```sh
KEY="$HOME/keys/hanli.key.pem"
CERT="$HOME/keys/hanli.cert.pem"
WORK=$(mktemp -d) &&
cp -R overlay/HanliDesk "$WORK/" &&
python3 -B "$WORK/HanliDesk/src/package.py" "$KEY" "$CERT" &&
python3 -m zipfile -t "$WORK/HanliDesk/HanliDesk.apk" &&
shasum -a 256 "$WORK/HanliDesk/HanliDesk.apk"
```

脚本会把 assets 中的非隐藏文件连同生成的 AndroidManifest.xml 和 classes.dex 一起签名。ZIP 测试只检查容器完整性。若安装了 Android SDK Build Tools，可用以下命令对照签名证书 SHA-256 指纹。

```sh
apksigner verify --print-certs overlay/HanliDesk/HanliDesk.apk
apksigner verify --print-certs "$WORK/HanliDesk/HanliDesk.apk"
```

确认签名一致并保留原 APK 后，再将构建结果复制到工作副本。此操作会替换本地 APK。

```sh
cp "$WORK/HanliDesk/HanliDesk.apk" overlay/HanliDesk/HanliDesk.apk
```

## 在原版副本上验证补丁

仅在要审查或移植差异时执行。使用原始安装包，勿在已覆盖的设备目录重复应用。命令只提取需要的目录，补齐安装时生成的书架入口，再应用五组补丁。

```sh
ROOT="$PWD"
TEST=$(mktemp -d) &&
tar -xzf /Volumes/Kindle/veradroid-mini-legacy-0.1.0.tar.gz -C "$TEST" veradroid-mini/boot veradroid-mini/entries &&
mkdir "$TEST/documents" &&
cp "$TEST/veradroid-mini/entries/VeraDroid-Mini.sh" "$TEST/documents/" &&
(
  cd "$TEST" &&
  git apply --check "$ROOT"/patches/*.patch &&
  git apply "$ROOT"/patches/*.patch
) &&
rsync -rcni overlay/veradroid-mini/ "$TEST/veradroid-mini/" &&
rsync -rcni overlay/documents/ "$TEST/documents/"
```

未改动的归档应无内容差异。若仅显示 .f..T....，表示时间戳不同，文件内容一致。补丁不含新增桌面，部署还需 overlay/HanliDesk。跨版本移植若检查失败，请按 README 中的分组对照新版脚本，逐处合并并重新测试。后续编辑 overlay 不会自动更新 patches。

## 更新校验清单

保留原始清单用于验证导入。完成有意修改、审查差异后，才在项目子目录执行以下命令生成新清单。

```sh
python3 - <<'PY'
from pathlib import Path
import hashlib
files = [Path('.gitignore'), Path('README.md')]
for folder in ('docs', 'overlay', 'patches'):
    files.extend(p for p in Path(folder).rglob('*') if p.is_file()
                 and not any(x.startswith('.') or x == '__pycache__' for x in p.parts))
Path('SHA256SUMS').write_text(''.join(
    hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + str(p) + '\n'
    for p in sorted(files)))
PY
shasum -a 256 -c SHA256SUMS
```

部署前请阅读[设备操作](operations.md)。
