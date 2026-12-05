# 550C 开机动画 · Plymouth 主题

> 把《流浪地球》里 **550C 量子计算机**的开机界面做成 Linux 真正的开机动画:
> 大字逐条擦入 → 定格 → **控制台里滚动的是真实内核日志**(不是假文案)。
> 原生绘制(不播视频),Kubuntu / Ubuntu 上开箱可用,一条命令安装、一条命令回滚。

<p align="center">
  <img src="docs/PREVIEW/01-logo.png" width="49%" alt="550C 开场大字"/>
  <img src="docs/PREVIEW/04-hold.png" width="49%" alt="定格 + 550C SYSTEM BOOT"/>
</p>
<p align="center">
  <img src="docs/PREVIEW/02-console.png" width="100%" alt="550C 控制台:真实内核日志"/>
</p>

---

## 效果

| 阶段 | 画面 |
|---|---|
| 开场 | 6 条字形按原动画顺序**逐条从左擦入**,`0` 是红色的,和素材 HTML 一致 |
| 定格 | 全部就位后**静止约 2 秒**,底部 `550C SYSTEM BOOT` + 闪烁光标(对应 CSS 的 `bottom:12%`) |
| 控制台 | 表头 `◢ 550C // QUANTUM COMPUTER` + 运行时钟,日志区滚动**真实 `/dev/kmsg` 内容**,底部进度条 |
| Plasma | (可选)KDE 启动画面继续同一套 550C 控制台 |

三个不显眼但很关键的细节:

* **真实日志**:一个十几行的 shell 脚本读 `/dev/kmsg`,逐条 `plymouth display-message` 送进主题。
  不是预置文案,每条都是这台机器这次开机的真实内核消息。
* **开场期间的日志不会丢**:动画播放时日志照收,但**先不显示**。动画结束后按 40 行/秒把积压
  "追平"一遍再转实时 —— 于是被动画盖住的那几秒启动日志也能看到。
* **真实时钟**:主题原本用帧数当时钟,而 plymouth 的 refresh 在真机上远达不到 50 fps
  (多屏 + 独显时会把动画拖慢到超出整个 splash 窗口,表现成"只有定格")。
  现在由供给器每 0.25 秒喂一次 `/proc/uptime`,帧号只在两条之间插值。

## 安装

要求:**Kubuntu / Ubuntu**(plymouth ≥ 24.004),`sudo` 权限。KDE 启动画面部分需要 Plasma 6。

```bash
git clone https://github.com/MJIFmc/plymouth-theme-550c.git
cd plymouth-theme-550c

sudo ./install.sh              # 装 plymouth 主题 + 日志供给器 + KDE 启动画面
sudo ./install.sh --no-ksplash # 只要 plymouth 那一半

sudo reboot
```

装完重启生效。**回滚**:

```bash
sudo ./uninstall.sh --dry-run  # 先看看会动什么
sudo ./uninstall.sh            # 真回滚
```

安装前会把要覆盖的东西备份到 `/var/backups/550c-boot-<时间戳>/`
(原默认 plymouth 主题、`plymouthd.conf`、各 look-and-feel 包的 `Splash.qml`、`ksplashrc`)。

> 动过的地方:`/usr/share/plymouth/themes/550c/`、`default.plymouth` 的 alternatives、
> `/etc/initramfs-tools/{hooks,scripts/init-premount}/`、`/usr/local/bin/550c-logfeed`、
> `/etc/systemd/system/550c-logfeed.service`、各 look-and-feel 包的 `contents/splash/`。
> **不动**:GRUB、`/etc/default/grub`、内核参数。

## 结构

```
plymouth/     plymouth 主题:550c.script(794 行)+ 12 张 PNG(6 条字形 + 6 张辉光)
logfeed/      日志供给器 + systemd 单元(读 /dev/kmsg → plymouth)
initramfs/    两个 initramfs hook(中文字体 / 供给器)+ init-premount 启动脚本
ksplash/      KDE Plasma 6 启动画面(QML)
tools/        素材构建工具(从 HTML 的 SVG 直接光栅化,不手绘)
docs/         踩坑记录、素材来源、预览图
```

## 想改?

主题顶部的参数一目了然(`plymouth/550c.script`):

| 变量 | 作用 | 默认 |
|---|---|---|
| `INTRO_T` | 开场总时长;`INTRO_T-0.7` 之前保持定格 | `5.7` |
| `CATCHUP` | 积压日志的追平速度(行/秒) | `40.0` |
| `SLOTS` | 环形日志缓冲行数 | `256` |
| `LINEH` / `X0` / `Y0` | 行高 / 左边距 / 顶边距 | `24` / `46` / `106` |
| `LOGO_STEP` | 每条字形出现的间隔(秒) | `0.30` |

改完要 `sudo update-initramfs -u`,因为主题也在 initrd 里。

## 踩过的坑(强烈建议看)

`docs/PITFALLS.md` 记了 6 个真实把人坑到"开不了机"的问题,包括:

* plymouth 的 `UseSimpledrm=1` 会在真显卡接管 fb0 时**让主题失去输出面**(屏幕冻在切换那一帧);
* initramfs 的 `init-premount` 脚本**必须返回** —— 写成前台 `exec` 会把整台机器卡死在开机第 7 秒;
* 切根时 `plymouth update-root-fs` 会**重读主题、脚本从 t=0 重来**(于是开场重播、定格被腰斩);
* 多显卡时 plymouth 只挑**一块** DRM 设备渲染,而 sprite 坐标是所有输出共用的。

## 素材与授权

代码 **MIT**(见 `LICENSE`)。素材来源、上游致谢与版权说明见 `docs/PROVENANCE.md`。

> 本项目是**非商业粉丝作品**:550C 的视觉设计出自电影《流浪地球》,与电影版权方无关。
> 动画的几何数据(CSS / SVG path / 时序)取自 MIT 协议的上游项目
> [yannicksong0106/dsh-550c-boot](https://github.com/yannicksong0106/dsh-550c-boot)。
