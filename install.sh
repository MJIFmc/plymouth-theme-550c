#!/bin/bash
# ============================================================
#  550C 开机动画 · 安装脚本(Kubuntu / Ubuntu · plymouth)
#
#  装三件事:
#    ① plymouth 主题:initramfs 阶段就是 550C 控制台,里面滚**真实内核日志**
#    ② 日志供给器:读 /dev/kmsg → plymouth display-message(用真实日志而非假文案)
#    ③ KDE 启动画面(ksplash,可选):Plasma 会话启动阶段继续 550C 控制台
#
#  用法: sudo ./install.sh [--no-ksplash]
#  回滚: sudo ./uninstall.sh
# ============================================================
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "请用 sudo 运行"; exit 1; }

SRC=$(cd "$(dirname "$0")" && pwd)
DO_KSPLASH=1
[ "${1:-}" = "--no-ksplash" ] && DO_KSPLASH=0

THEME=550c
DST=/usr/share/plymouth/themes/$THEME
STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP=/var/backups/550c-boot-$STAMP

echo "══ 0. 备份当前配置 → $BACKUP"
mkdir -p "$BACKUP"
CUR=$(update-alternatives --query default.plymouth 2>/dev/null | sed -n 's/^Value: //p' || true)
echo "${CUR:-无}" > "$BACKUP/previous-theme.txt"
[ -f /etc/plymouth/plymouthd.conf ] && cp -a /etc/plymouth/plymouthd.conf "$BACKUP/"
echo "   原默认主题: ${CUR:-未知}"

echo "══ 1. 装 plymouth 主题 → $DST"
install -d "$DST"
install -m 0644 "$SRC/plymouth/550c.plymouth" "$DST/"
install -m 0644 "$SRC/plymouth/550c.script"   "$DST/"
install -m 0644 "$SRC/plymouth/px.png"        "$DST/"
install -m 0644 "$SRC/plymouth/scanline.png"  "$DST/"
rm -rf "$DST/logo"
cp -a "$SRC/plymouth/logo" "$DST/logo"
chmod 0644 "$DST/logo/"*.png

echo "══ 2. initramfs:中文字体 + 日志供给器"
# 2a. 中文字体(否则中文画成方块)
install -m 0755 "$SRC/initramfs/hooks/zz-550c-font" /etc/initramfs-tools/hooks/zz-550c-font

# 2b. 把供给器放进 initrd,并让它**在 initramfs 阶段就启动**
#     ★ 这两步不能省:主题的时间基准 /run/550c-t0 必须由最早的实例写下。
#       切根时 init-bottom/plymouth 会执行 `plymouth update-root-fs`,plymouthd 会
#       从新根重读主题、脚本从头执行;时间轴是绝对的,重载后才会"接着走"
#       (直接进控制台滚日志),而不是从 0 重播开场。
install -m 0755 "$SRC/initramfs/hooks/zz-550c-logfeed" /etc/initramfs-tools/hooks/zz-550c-logfeed
install -d /etc/initramfs-tools/scripts/init-premount
install -m 0755 "$SRC/initramfs/scripts/init-premount/550c-logfeed" \
                /etc/initramfs-tools/scripts/init-premount/550c-logfeed

echo "══ 3. 注册为默认 plymouth 主题"
update-alternatives --install \
    /usr/share/plymouth/themes/default.plymouth default.plymouth \
    "$DST/$THEME.plymouth" 200
update-alternatives --set default.plymouth "$DST/$THEME.plymouth"

echo "══ 4. 装日志供给器(真实内核日志 → plymouth)"
install -m 0755 "$SRC/logfeed/550c-logfeed" /usr/local/bin/550c-logfeed
install -m 0644 "$SRC/logfeed/550c-logfeed.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable 550c-logfeed.service >/dev/null

if [ "$DO_KSPLASH" -eq 1 ]; then
    echo "══ 5. 装 KDE 启动画面(ksplash)"
    n=0
    for d in /usr/share/plasma/look-and-feel/*/; do
        pkg=$(basename "$d")
        tgt="$d/contents/splash"
        mkdir -p "$tgt" "$BACKUP/lnf/$pkg"
        [ -f "$tgt/Splash.qml" ] && cp -a "$tgt/Splash.qml" "$BACKUP/lnf/$pkg/"
        install -m 0644 "$SRC/ksplash/Splash.qml" "$tgt/Splash.qml"
        install -m 0644 "$SRC/ksplash/logdata.js" "$tgt/logdata.js"
        n=$((n + 1))
    done
    echo "   覆盖了 $n 个 look-and-feel 包(原文件备份在 $BACKUP/lnf/)"

    # Kubuntu 默认把 ksplash 关掉了(Engine=none / Theme=none),而且
    # plasma-ksplash.service 没有 [Install]、不被任何 target 拉起来 —— 两处都要补。
    # 另外 ksplashqml 的 Theme 必须是**包目录的绝对路径**,给 id 会 Failed to resolve package url。
    ACTIVE=$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage 2>/dev/null || true)
    [ -n "${ACTIVE:-}" ] || ACTIVE=org.kde.breeze.desktop
    [ -d "/usr/share/plasma/look-and-feel/$ACTIVE" ] || ACTIVE=org.kde.breeze.desktop
    [ -f /etc/xdg/ksplashrc ] && cp -a /etc/xdg/ksplashrc "$BACKUP/ksplashrc.orig"
    install -d /etc/xdg
    cat > /etc/xdg/ksplashrc <<EOF
[KSplash]
Engine=QML
Theme=/usr/share/plasma/look-and-feel/$ACTIVE
EOF
    echo "   /etc/xdg/ksplashrc → Theme=$ACTIVE"
    install -d /etc/systemd/user/graphical-session.target.wants
    ln -sf /usr/lib/systemd/user/plasma-ksplash.service \
           /etc/systemd/user/graphical-session.target.wants/plasma-ksplash.service
    install -m 0644 /dev/null /etc/550c-ksplash

    for h in /home/*; do
        [ -f "$h/.config/ksplashrc" ] && grep -qiE '^\s*Theme\s*=\s*(none)?\s*$' "$h/.config/ksplashrc" \
            && echo "   ⚠️  $h/.config/ksplashrc 的 Theme 为空/none,会盖过 /etc/xdg"
    done
fi

echo "══ 6. 重建 initramfs(需要一会儿)"
update-initramfs -u -k all

cat <<EOF

✅ 完成。重启后生效。

回滚:      sudo ./uninstall.sh
备份位置:  $BACKUP

已知取舍:
  · plymouth 只覆盖到显示管理器启动为止;之后到 Plasma 桌面那段是 SDDM/X,
    plymouth 管不到(原版 Kubuntu 也一样)。
  · 屏幕最前面 1~2 秒(内核早期)在 plymouth 接管之前,仍是裸文本。
EOF
