#!/bin/bash
# ============================================================
#  550C 开机动画 · 卸载/回滚脚本
#
#  用法:
#     sudo ./uninstall.sh --dry-run   # 只打印要做什么
#     sudo ./uninstall.sh             # 真回滚
#
#  会还原:default.plymouth 的 alternatives 选择、被覆盖的 Splash.qml、
#  /etc/xdg/ksplashrc,并删除主题、供给器、systemd 单元与两个 initramfs hook。
# ============================================================
set -uo pipefail

DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1
[ "$(id -u)" -eq 0 ] || { echo "请用 sudo 运行"; exit 1; }

run() {
    if [ "$DRY" -eq 1 ]; then echo "  [dry] $*"; else eval "$*"; fi
}

THEME=550c
DST=/usr/share/plymouth/themes/$THEME
BACKUP=$(ls -dt /var/backups/550c-boot-* 2>/dev/null | head -1 || true)

echo "══ 1. 还原默认 plymouth 主题"
if [ -n "${BACKUP:-}" ] && [ -f "$BACKUP/previous-theme.txt" ]; then
    PREV=$(cat "$BACKUP/previous-theme.txt")
    if [ -n "$PREV" ] && [ "$PREV" != "无" ] && [ -f "$PREV" ]; then
        run "update-alternatives --set default.plymouth '$PREV'"
        echo "   → $PREV"
    else
        run "update-alternatives --remove default.plymouth '$DST/$THEME.plymouth' 2>/dev/null || true"
    fi
else
    run "update-alternatives --remove default.plymouth '$DST/$THEME.plymouth' 2>/dev/null || true"
fi

echo "══ 2. 还原 plymouthd.conf / 删主题"
[ -n "${BACKUP:-}" ] && [ -f "$BACKUP/plymouthd.conf" ] && run "cp -a '$BACKUP/plymouthd.conf' /etc/plymouth/plymouthd.conf"
run "rm -rf '$DST'"

echo "══ 3. 撤掉 initramfs 注入链"
run "rm -f /etc/initramfs-tools/hooks/zz-550c-font /etc/initramfs-tools/hooks/zz-550c-logfeed"
run "rm -f /etc/initramfs-tools/scripts/init-premount/550c-logfeed"

echo "══ 4. 卸掉日志供给器"
run "systemctl disable --now 550c-logfeed.service 2>/dev/null || true"
run "rm -f /etc/systemd/system/550c-logfeed.service /usr/local/bin/550c-logfeed"
run "systemctl daemon-reload"

echo "══ 5. 还原 ksplash"
restored=0
if [ -n "${BACKUP:-}" ] && [ -d "$BACKUP/lnf" ]; then
    for pkg in "$BACKUP"/lnf/*/; do
        p=$(basename "$pkg")
        d=/usr/share/plasma/look-and-feel/$p/contents/splash
        [ -d "$d" ] || continue
        [ -f "$pkg/Splash.qml" ] && run "cp -a '$pkg/Splash.qml' '$d/Splash.qml'"
        run "rm -f '$d/logdata.js'"
        restored=1
    done
fi
[ "$restored" = 1 ] || run "rm -f /usr/share/plasma/look-and-feel/*/contents/splash/logdata.js"

[ -n "${BACKUP:-}" ] && [ -f "$BACKUP/ksplashrc.orig" ] \
    && run "cp -a '$BACKUP/ksplashrc.orig' /etc/xdg/ksplashrc" \
    || run "rm -f /etc/xdg/ksplashrc"
run "rm -f /etc/systemd/user/graphical-session.target.wants/plasma-ksplash.service"
run "rm -f /etc/550c-ksplash /etc/550c-diag /etc/550c-debug /etc/550c-no-plymouth"

echo "══ 6. 重建 initramfs"
run "update-initramfs -u -k all"

echo
if [ "$DRY" -eq 1 ]; then
    echo "（dry-run:什么都没改。去掉 --dry-run 才真正执行）"
else
    echo "✅ 已回滚。重启后生效。"
fi
