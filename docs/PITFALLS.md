# 踩坑记录

> 这些都是真机上实际发生过、并且**把人坑到"开不了机"或"动画只剩定格"**的问题。
> 每条按「症状 → 原因 → 解法」写,附上判断方法。按重要性排序。

---

## ★ 1. initramfs 里的启动脚本写成前台 `exec`,整机卡死在开机第 7 秒

**症状**:550C 主题完全正常(表头、日志、光标、时钟都在走),但**内核日志永远停在同一处**,
系统再也进不去。看起来像"动画正常但死机"。

**原因**:`/etc/initramfs-tools/scripts/init-premount/550c-logfeed` 当时写的是

```sh
[ -x /bin/550c-logfeed ] && exec /bin/550c-logfeed      # ✗ 前台,永不返回
```

initramfs 的 `/init` 会依次执行 ORDER 里的脚本**并等它返回**。日志供给器是常驻进程
(死循环读 `/dev/kmsg`),`exec` 之后脚本永远不会返回 ⇒ `/init` 永远等不到 ⇒ 卡死。

**解法**:子 shell 后台化 + 立刻 `exit 0`(见 `initramfs/scripts/init-premount/550c-logfeed`):

```sh
if [ -x /bin/550c-logfeed ]; then
    ( /bin/550c-logfeed </dev/null >/dev/null 2>&1 & )
fi
exit 0
```

**怎么判断**:卡住时如果主题时钟还在走、但内核日志不前进,基本就是这个 —— 因为 plymouthd
活着,而 `/init` 停在了某个 init-premount 脚本上。

> 救急:GRUB 菜单按 `e`,在 `linux` 行尾加 `break=premount`,进去后
> `rm -f /scripts/init-premount/550c-logfeed; exit` 即可继续启动。

---

## ★ 2. `plymouth update-root-fs` 会让主题从 t=0 重播

**症状**:动画播到一半被打断,然后**从头再播一遍**;定格不足 2 秒;控制台和日志永远等不到。

**原因**:切根时 `init-bottom/plymouth` 会执行

```sh
/usr/bin/plymouth update-root-fs --new-root-dir=${rootmnt}
```

plymouthd 于是**从新根重新加载 `550c.script`** —— 脚本从头执行,`t` 归零。
第二个实例只剩很少的时间就 `plymouth-quit` 了,于是开场重播、定格被腰斩、控制台来不及出现。

**解法**:时间轴做成**绝对**的,并且基准跨根切换共享:

* 供给器把开机基准写到 `/run/550c-t0`(**`/run` 跨根切换是保留的** —— plymouthd 自己的
  socket 就在 `/run/plymouth`,`systemd` 的 `ConditionPathExists=!/run/plymouth/pid` 就是靠它);
* 时钟消息 `@T<十分之一秒>` 直接给"相对 splash 起点的秒数";
* 主题 `onClock()` 里直接 `t = v/10.0`,**不再**"相对本实例收到的第一条"。

于是切根后重载的实例 t 已经是 7.x,会**接着走**(直接进控制台滚日志),不再重播。

---

## ★ 3. `UseSimpledrm=1` 让主题在真显卡接管时"瞎掉"

**症状**:屏幕停在一帧**定格的 550C**,之后动画/日志都不出现,但时钟若隐若现。

**原因**:`/usr/share/plymouth/plymouthd.defaults` 里

```ini
[Daemon]
UseSimpledrm=1        # 含义:永远用固件帧缓冲(simpledrm),即使真显卡可用
```

于是 plymouth 绑在固件留下的 framebuffer 上。等真显卡驱动(i915)加载并接管 `fb0` 时,
simpledrm 被注销 —— **plymouth 之后画的东西再也不被扫描输出**,屏幕永久停在切换那一瞬间。

**解法**:`/etc/plymouth/plymouthd.conf` 里

```ini
[Daemon]
UseSimpledrm=0
```

同时把真显卡驱动**放进 initramfs**(见下一条),让它尽早接管。

---

## ★ 4. 真显卡驱动不在 initramfs 里

**症状**:同上 —— splash 只显示到显卡驱动加载那一刻。

**原因**:`MODULES=most` 下,标准的 `framebuffer` hook 只加 `fbdev minimal_drm`,
**不含 `i915`**;而 `nvidia-kernel-common-*` 装的 `framebuffer-nvidia` hook 只加 nvidia 模块。
于是 Intel 核显只能在真实根加载 —— 交接必然发生在 splash 中途。

**解法**:

```sh
# 把内屏那块卡驱动塞进 initrd
echo i915 >> /etc/initramfs-tools/modules
sudo update-initramfs -u -k all
```

多显卡机器还想让 splash **只落在内屏**,可以停用 nvidia 的 initramfs hook
(initrd 里就只剩 i915,plymouth 必然选它):

```sh
sudo chmod -x /usr/share/initramfs-tools/hooks/framebuffer-nvidia   # 可逆
```

代价:开机早期外接屏没输出(KDE 起来后 nvidia 从真实根加载,照常)。

---

## ★ 5. 主题用「帧数」当时间,真机刷新率远达不到 50 fps

**症状**:动画"只有定格"、日志区不出现;越花哨的机器越明显(多屏 + 独显)。

**原因**:plymouth 的 refresh 是**最多** 50 次/秒。`t = frame / 50.0` 在老实的机器上没问题,
但三屏 + 独显时实测只有十几 fps,3 秒的动画被拖成十几秒,直接超出整个 splash 窗口。

**解法**:真实时钟。供给器每 0.25 秒发一条 `@T<十分之一秒>`(取自 `/proc/uptime`)。
`logfeed/550c-logfeed` 里那一段有注释,读 `/proc/uptime` 用的是 shell 内建 `read` + 纯 POSIX
取小数位,**零 fork**(早期版本每次 fork 两次 `cut`,一次开机吃掉 20 秒以上 CPU)。

---

## ★ 6. 多屏:只取 window 0 的尺寸 ⇒ 不居中

**症状**:同一套主题,内屏居中,副屏偏上/偏下;或者反过来。

**原因**:`Window.GetWidth()` 只是**第一个** window 的尺寸,但 **sprite 坐标是所有输出共用**的;
开机过程中输出还会陆续点亮、分辨率会变。

**解法**:取所有 window 的最大宽高(Breeze 主题也是这么干的),并且每 25 帧复查一次,
尺寸变了就重算整个布局(见 `550c.script` 里的 `winMaxW/winMaxH/placeLayout`)。

> 调试开关:主题支持 `@D1` 消息 —— 由 `logfeed` 在检测到 `/etc/550c-diag` 时发出,
> 会在屏幕四边画琥珀色边框、左下角打印 `THEME THINKS <W> x <H>`,用来确认"主题以为的尺寸"
> 和实际是否一致。

---

## 其它小坑

### initramfs 启动脚本必须放对目录

`mkinitramfs` 只复制 `/etc/initramfs-tools/scripts/` 和 `/usr/share/initramfs-tools/scripts/`
下的脚本,而且只有那些路径 `get_source` 能解析、才会被排进 `ORDER`。
放到别处、或用 hook 直接写进 `${DESTDIR}/scripts/...`,**不会**进 ORDER(或者进了也不排序)。

另外脚本里**必须处理 `prereqs` 参数**:

```sh
PREREQ="plymouth"
prereqs() { echo "$PREREQ"; }
case $1 in prereqs) prereqs; exit 0 ;; esac
```

因为 initramfs-tools 会用 `脚本 prereqs` 来排序 —— 没有这个分支,它会把脚本本体执行一遍。

### 别用"手工注入 initrd"来测试注入链

我们早期的 VM 流水线是往 `ORDER` 里手工追加 `… >/dev/null 2>&1 &`(带 `&`),
**正好把上面第 1 条掩盖了**:在 VM 里怎么测都正常,真机上由 mkinitramfs 自动生成 ORDER 就卡死。
现在测试一律在 VM 里 `chroot … update-initramfs -u`,走真实 mkinitramfs。

### 中文变成方块

plymouth 的官方 hook 只把 Ubuntu / Ubuntu Mono 两套拉丁字体拷进 initrd。
需要自己的 hook 把 CJK 字体也拷进去(`initramfs/hooks/zz-550c-font`,按 droid → noto → wqy 顺序找)。

### plymouth 的 script 插件没有 `for (k in arr)`

`pairs()` 在 `for (local.k in arr)` 里取不到 key。遍历一律用 `while` + 下标。
另外**不支持数字字面量做 table key**(`t[5]` 会报错)—— 要写成 `t[5+0]`,或先把常量存进变量。

### KDE ksplash 的三个坑(Kubuntu)

1. Kubuntu 默认**把 ksplash 关了**:`/usr/share/kubuntu-default-settings/kf5-settings/ksplashrc`
   写的是 `Engine=none` / `Theme=none`;
2. `plasma-ksplash.service` **没有 `[Install]`、也不被任何 target 拉起来**,要自己加软链:
   `ln -s ../plasma-ksplash.service /etc/systemd/user/graphical-session.target.wants/`;
3. `ksplashqml` 的 `Theme` 必须是**包目录的绝对路径**,给 look-and-feel 的 id 会
   `Failed to resolve package url`:

   ```ini
   [KSplash]
   Engine=QML
   Theme=/usr/share/plasma/look-and-feel/org.kde.breeze.desktop
   ```

   另外虚拟机里 `ksplashqml` 需要软件渲染(QEMU 的 stdvga 没 3D):
   `Environment=QT_QUICK_BACKEND=software`。

### 录屏:别让 QEMU 缩放

QEMU 的 GTK 窗口在没有窗口管理器时 `-full-screen` 不生效,会把 guest 画面**非等比拉伸**填窗口
(纵向 ×1.27),于是"550C 大字看着偏下"。用 `-display gtk,zoom-to-fit=off` + ffmpeg
`crop=<宽>:<高>:0,<标题栏高度>` 才是 1:1。

### 测试 VM 挂镜像前先 `e2fsck -fy`

QEMU 被 `timeout` 杀掉是不干净关机,文件系统一脏,VM 会直接进 **emergency mode**,
屏幕上什么都没有 —— 很容易误判成"plymouth 不渲染"。看到黑屏先确认是不是 emergency mode。

---

## 一个可以直接抄的排查顺序

1. 卡住时**主题时钟还在走**吗?在走 ⇒ plymouthd 活着,问题在 initramfs 的 `/init`(第 1 条)。
2. 动画只播到某一点就停 ⇒ 看 `/etc/plymouth/plymouthd.conf` 的 `UseSimpledrm`(第 3 条)
   和 initrd 里有没有真显卡驱动(第 4 条)。
3. 动画重播一遍 ⇒ 时间轴不是绝对的(第 2 条)。
4. 位置不对 ⇒ `touch /etc/550c-diag` 重启,看屏幕左下角的 `THEME THINKS W x H`(第 6 条)。
5. 日志区不出现 ⇒ 动画是不是被拖太久了(第 5 条)?或者供给器没在 initramfs 里跑。
