#!/usr/bin/env python3
"""把 550C-source.html 里的**开机动画那一段**原样截出来,拼成一个独立页面。

截取对象(全部逐字复制,不做改写):
  · CSS:#boot / #boot::before / .boot-stage / .boot-stage svg / .boot-text /
        .boot-text.show / .boot-text .cursor / .white / .red /
        #logo.finished .white / #logo.finished .red /
        @keyframes fadeIn / blink / glowW / glowR
  · HTML:<div id="boot"> … </div>(含 <svg viewBox="0 0 800 230"> 与 6 条 path)
  · JS:function playBoot(){ … } 以及 bootUp 的触发方式

产物:assets/550c-boot-stage.html —— 双击就能在浏览器里看这段动画本身。
"""
import os
import re
import sys

LAB = os.environ.get("550C_LAB", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.environ.get("550C_SRC", os.path.join(LAB, "assets/550C-source.html"))
OUT = os.path.join(LAB, "assets/550c-boot-stage.html")

SELECTORS = [
    r"#boot\s*\{[^}]*\}",
    r"#boot\.fade\s*\{[^}]*\}",
    r"#boot::before\s*\{[^}]*\}",
    r"\.boot-stage\s*\{[^}]*\}",
    r"\.boot-stage svg\s*\{[^}]*\}",
    r"\.boot-text\s*\{[^}]*\}",
    r"\.boot-text\.show\s*\{[^}]*\}",
    r"\.boot-text \.cursor\s*\{[^}]*\}",
    r"\.white\s*\{[^}]*\}",
    r"\.red\s*\{[^}]*\}",
    r"#logo\.finished \.white\s*\{[^}]*\}",
    r"#logo\.finished \.red\s*\{[^}]*\}",
]
KEYFRAMES = ["fadeIn", "blink", "glowW", "glowR"]


def main():
    s = open(SRC, encoding="utf-8", errors="replace").read()

    css = []
    for pat in SELECTORS:
        for m in re.finditer(pat, s):
            t = " ".join(m.group(0).split())
            # #logo.finished .white{…} 会被 ".white{…}" 这条正则部分命中,
            # 那种残缺规则会让辉光一开始就闪,丢掉
            if t.startswith(".white{animation") or t.startswith(".red{animation"):
                continue
            if t not in css:
                css.append(t)
    for kf in KEYFRAMES:
        m = re.search(r"@keyframes\s+" + kf + r"\s*\{(?:[^{}]|\{[^{}]*\})*\}",
                      s, re.S)
        if m:
            t = " ".join(m.group(0).split())
            if t not in css:
                css.append(t)

    # <div id="boot"> … </div>:靠后面紧跟的 <div id="app"> 定位结尾
    li = s.find('<div id="boot">')
    le = s.find('<div id="app">', li)
    if li < 0 or le < 0:
        sys.exit("定位 #boot 失败")
    boot_html = s[li:le].rstrip()
    # 去掉尾部多出来的 </div>(boot 自身的闭合之后就是 #app)
    m = re.search(r'src="|href="', boot_html)
    boot_html = re.sub(r"\n\s*</div>\s*</div>\s*$", "\n</div>", boot_html)

    pm = re.search(r"(function playBoot\(\)\{.*?\n\})\s*\n", s, re.S)
    if not pm:
        sys.exit("没找到 playBoot()")
    play = pm.group(1)

    page = """<!doctype html>
<html lang="zh">
<head>
<meta charset="utf-8">
<title>550C 开机动画(从 550C-source.html 原样截取)</title>
<style>
/* ===== 以下 CSS 全部从 550C-source.html 逐字截取 ===== */
html,body{margin:0;height:100%%;background:#000;}
%s
</style>
</head>
<body>
<!-- ===== 以下 DOM 从 550C-source.html 的 <div id="boot"> 整段截取 ===== -->
%s

<script>
/* ===== 以下 JS 从 550C-source.html 的 playBoot() 原样截取 ===== */
%s

/* 原文件里 playBoot 是由 bootUp() 在 load 后 250ms 调用的,这里照做 */
function bootUp(){
  const boot = document.getElementById('boot');
  playBoot();
  setTimeout(() => { boot.classList.add('fade'); }, playBoot() + 300);
}
window.addEventListener('load', () => setTimeout(bootUp, 250));
</script>
</body>
</html>
""" % ("\n".join(css), boot_html, play)

    open(OUT, "w", encoding="utf-8").write(page)
    print("已写出:", OUT)
    print("  截取 CSS 规则 %d 条,HTML %d 字节,playBoot %d 字节"
          % (len(css), len(boot_html), len(play)))
    for c in css:
        print("   ·", c[:78])


if __name__ == "__main__":
    main()
