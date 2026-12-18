# Kindle Oasis 3 硬件档案与 VeraDroid Mini 适配

采集日期为 2026-12-18。目标设备是 **Kindle Oasis 3（2019 年款，Kindle 第 10 代，KO3）**。Mini 安装日志识别为 `ko3`，机型配置将其映射到 `cognac`。内核记录的双核 ARMv7、1264 × 1680 屏幕和双通道前光与这一识别结果吻合。

本文用“实机”标记设备文件、历史日志或 USB 卷读数，用“配置”标记 Mini 预设，用“规格”标记产品资料。日志是历史快照。未拆机，未执行跑分或电池放电测试。未记录序列号、MAC 地址、无线网络名称和账户信息。

## 1. 机型与系统

| 项目 | 结果 | 依据 |
| --- | --- | --- |
| 产品 | Amazon Kindle Oasis 3，7 英寸，2019 年款 | 实机识别与[产品资料](https://media.flixcar.com/delivery/minisite/show/2348/en/1705330) |
| 存储版本 | 推测为 8 GB，USB 用户卷约 6.22 GiB | 产品有 8 GB 与 32 GB 两档，未读取整颗闪存容量 |
| 固件 | Kindle 5.18.2.1.1，构建标记 482111 015 | 实机 system/version.txt |
| Linux 内核 | 4.1.15-lab126，Mini 平台族 legacy | 实机 veradroid-mini/logs/install.log |
| 主板识别 | Lab126 i.MX7 Board，内核加载 imx7d-pinctrl | 实机启动日志 |
| VeraDroid Mini | Legacy 0.1.0，build 文件为 0.4.76 | 实机 version、build。manifest.json 另记 0.4.4，核对适配时保留两项 |
| 外形与重量 | 159 × 141 × 8.3 mm，Wi-Fi 款约 188.3 g | [用户指南，产品规格](https://customerdocumentation.s3-us-west-2.amazonaws.com/ES/Kindle_User_Guide_en-US.pdf#page=53)，未实测重量 |
| 防水等级 | 产品标称 IPX8，实际密封状态未知 | [2019 款产品资料](https://media.flixcar.com/delivery/minisite/show/2348/en/1705330) |

## 2. 处理器与内存

| 项目 | 结果 | 依据与限制 |
| --- | --- | --- |
| SoC | i.MX7D，双 ARM Cortex-A7 | ko3.conf，内核确认 i.MX7 和 2 个活动处理器 |
| 指令架构 | 32 位 ARMv7，处理器标识 410fc075，revision 5 | 内核 CPU 与 SMP 记录 |
| 频率 | 996 / 792 MHz，interactive | 机型配置注释列出的频点和调速策略，未采样实时频率 |
| 物理内存 | 512 MiB 档 | 机型配置 RAM_MB=512 |
| 内核启动内存 | 487832 / 519168 KiB，reserved 为 31336 KiB | 内核启动阶段，之后另有 initrd 内存释放 |
| Linux MemTotal | 493696 KiB，约 482.13 MiB | Mini 安装日志，表示系统管理的内存总量，应用可用量随负载变化 |

开发时优先选用兼容 ARMv7 的原生库。Mini 配置采用单线程 dex2oat 和 `COMPILE_FILTER=space`。桌面应限制大图缓存，避免同时解码多份全屏位图。以 1264 × 1680 计算，单张紧密排列的 8 位灰度图约 2.03 MiB，ARGB_8888 约 8.10 MiB，尚未计入行对齐和额外缓冲。

## 3. 电子墨水屏、前光与输入

| 部件 | 实机记录 | 适配说明 |
| --- | --- | --- |
| 显示面板 | 内核启动参数 mxcepdcfb:ED070KC1,bpp=8 | ED070KC1 是驱动配置的面板标识，未核对屏幕后盖标签 |
| 显示控制器 | imx_epdc_v2_fb，306f0000.epdc | 竖屏 1264 × 1680，8 位帧缓冲 |
| 光照 | max44009_als、max44009_als1 | 识别到两个环境光输入节点 |
| 前光 | lm3697-bl0 和 lm3697-bl1 | KO3 配置将 bl1 用作冷光，暖光由 powerd 的 currentAmberLevel 经 LIPC 调节 |
| 触控 | cyttsp5_mt，I²C 总线 1，地址 0x24 | 日志中有早期初始化重试，随后成功注册多点触控输入。配置注明协议 B |
| 翻页键 | gpio-keys | 配置默认 PAGE_KEYS_SWAP=1，适配 KEY_PAGEUP 104 与 KEY_PAGEDOWN 109 的方向 |
| 方向感应 | bma2x2、bma_interrupt | 配置 HAS_ACCEL=1、ACCEL_MODE=modern。未核实具体芯片子型号 |
| 电源键相关节点 | snvs-powerkey、max77796-key | 驱动注册信息，输入事件编号可能随启动变化 |

[用户指南](https://customerdocumentation.s3-us-west-2.amazonaws.com/ES/Kindle_User_Guide_en-US.pdf#page=53)列出 7 英寸、300 ppi、16 级灰度。8 bpp 描述帧缓冲的数据格式，面板标称灰阶仍为 16 级。[2019 款评测](https://www.techadvisor.com/article/720455/amazon-kindle-oasis-2019-review.html)列出 25 颗前光 LED。设备日志未提供 LED 数量。

### Mini 的显示参数

| 参数 | 配置值 | 对调试的意义 |
| --- | --- | --- |
| KFB_HZ | 30 | Android 合成节奏，不能据此推算电子纸每秒全刷次数 |
| KFB_SETTLE | 40 | KO3 配置的刷新等待参数 |
| KFB_DITHER | 0 | 机型配置注释记录了硬件抖动可能导致大片黑色，建议保持关闭 |
| KFB_FLASH | 8 | old-base.conf 的全刷间隔默认值，可由阅读器配置覆盖 |
| KFB_ANIM_MODE | 0 | 基础配置默认关闭翻页动画 |

修改桌面后应分别检查竖屏与旋转后的布局、左右手握持时的按键方向、冷暖光独立调节、连续翻页残影、休眠唤醒后的首次刷新。系统配置值与用户最终设置可能不同。

## 4. 存储与分区

实机内核枚举了 mmcblk2 的 p1 至 p7。以下只列日志能确认的用途。

| 位置 | 观察结果 |
| --- | --- |
| /dev/mmcblk2p4 | 启动日志显示挂载到 /mnt/wfm |
| /dev/mmcblk2p5 | 内核 root 参数指向该分区，日志记录 EXT3 挂载 |
| /dev/mmcblk2p7 | 启动时用于建立 /dev/loop0，日志记录偏移 8192 |
| Mac 的 /Volumes/Kindle | 挂载类型 msdos，USB 用户卷。容量不含未导出的系统空间 |
| veradroid-mini-sys.img | 2415919104 字节，恰好 2.25 GiB。Mini 安装日志记录 ext4 格式化 |

采集时 df -k 显示总计 6519528 KiB（6.22 GiB），已用 2576128 KiB（2.46 GiB），可用 3943400 KiB（3.76 GiB）。这是写入本文前的用户卷快照。镜像文件长度不代表镜像内部剩余空间。未获取闪存厂商、物理磨损或寿命指标。

## 5. 无线连接与接口

- **Wi-Fi**。内核日志含 brcm_wlan_power、高速 SDIO 枚举及 wl0 固件 7.45.103.9（r728412）。[产品资料](https://media.flixcar.com/delivery/minisite/show/2348/en/1705330)列出 IEEE 802.11b/g/n。未确认无线芯片具体型号或本机蜂窝模块。
- **蓝牙**。内核注册 HCI、L2CAP、RFCOMM 等组件。产品支持通过蓝牙耳机或音箱播放 Audible。日志的 Core ver 2.20 是内核组件版本，不能用来判定蓝牙硬件版本。未验证 Mini 下的音频输出。
- **USB**。[用户指南](https://customerdocumentation.s3-us-west-2.amazonaws.com/ES/Kindle_User_Guide_en-US.pdf#page=53)标称 USB 2.0 Micro-B。实机可以通过 USB 挂载用户卷，未测吞吐率。

## 6. 电源与电池

启动日志记录 MAX77796 电源管理驱动及其稳压、电子纸供电、充电、电量计、ADC 和 RTC 子模块。下表来自 powerd 的同一次 PRIMARY 电池记录，原始时间戳为 261217:182911，未换算时区。

| 字段 | 日志值 | 解读 |
| --- | --- | --- |
| volt | 4067 mV | 采样电压 4.067 V |
| current | −126 mA | 瞬时电流，保留日志符号 |
| temp | 75 °F | 约 23.9 °C |
| capav / caprep / capmix | 82% / 76% / 79% | 电量计的不同估算字段，不能当作当前状态栏电量 |
| mAh / mAhav / mAhmix | 829 / 870 / 899 mAh | 同一时刻的不同电量估算 |
| lmd | 1136 mAh | 后续 powerd 休眠估算也采用 total_mAh=1136 |
| cycl | 5 | 记录原始计数，未核实单位及换算规则 |

1136 mAh 是当时电量管理使用的估计值。缺少出厂设计容量、计数含义和完整放电测试，因此无法可靠推算电池健康度、实际循环次数或运行 Android 时的续航。

## 7. 复核方法

在 Mac 连接 Kindle 后执行。以下命令仅查看设备信息。日志会轮换，旧记录可能已不在设备上。

```sh
cd /Volumes/Kindle || exit 1
cat system/version.txt
printf '\n'
cat veradroid-mini/version veradroid-mini/build
grep -E 'kernel=|MemTotal=' veradroid-mini/logs/install.log
cat veradroid-mini/models/ko3.conf
df -k .
stat -f '%z bytes' veradroid-mini-sys.img
gzip -dc system/logbackup/*.txt.gz |
  grep -E 'Machine model:|CPU: ARMv7|SMP: Total|imx_epdc_v2_fb.*resolution|input: (cyttsp5_mt|gpio-keys|max44009|bma2x2)' |
  head -30
gzip -dc system/logbackup/*.txt.gz |
  grep 'def:battinfo:batt_type = PRIMARY' | tail -3
```

原始启动记录取自 system/logbackup/log_backup_261212181242.txt.gz，电池记录取自 log_backup_261218130250.txt.gz。配置依据为 veradroid-mini/models 下的 ko3.conf 和 old-base.conf。分享文档时无需附带原始日志。
