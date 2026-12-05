#!/usr/bin/env python3
"""从 550C-source.html 里**直接截取**开机动画那段 SVG,渲染成 plymouth 素材。

来源(HTML 原文):
  · <g id="logo" filter="url(#despike)"> 里的 6 条 path(5 白 1 红)
  · 滤镜 despike = feGaussianBlur(stdDeviation 2.2) + feFuncA(slope 5, intercept -2)
  · playBoot():按 getBBox().x 排序,每条 delay = 250 + i*300 ms,
    clip-path inset(0 100% 0 0) → inset(0 0 0 0) 用 0.6s 从左擦入,
    opacity .08 → 1 用 0.35s;2400ms 出 boot-text;2450ms 起进入呼吸辉光
  · #logo.finished .white/.red:drop-shadow(0 0 8px→18px) 2.6s 循环

做法:每条 path 单独用 inkscape 光栅化 → 在 PIL 里自己实现那个 despike 滤镜
(blur + alpha*5-2)→ 按 CSS 比例缩到目标尺寸。plymouth 里用 Image.Crop() 做
0.6 秒横向擦入、Sprite.SetOpacity() 做淡入 —— 是**原生绘制**,不是播视频。

用法: build-550c-logo.py
"""
import json
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageFilter

LAB = os.environ.get("550C_LAB", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 需要 assets/550C-source.html(从上游素材仓库取,见 docs/PROVENANCE.md)
HTML = os.path.join(LAB, "assets/550C-source.html")
WORK = os.path.join(LAB, "assets/logo")
THEME_DIR = os.environ.get("550C_THEME_DIR", os.path.join(LAB, "plymouth"))
THEME_LOGO = os.path.join(THEME_DIR, "logo")
SCRIPT = os.path.join(THEME_DIR, "550c.script")

VB_W, VB_H = 800, 230           # svg viewBox
TARGET_W = 680                  # CSS: .boot-stage svg{width:min(680px,90vw)}
SCALE = TARGET_W / float(VB_W)  # 0.85
SUPER = 2                       # 2 倍超采样
DPI = 96 * SCALE * SUPER
BLUR_STD = 2.2                  # CSS stdDeviation
GLOW_STD = 5.0                  # finished 时 drop-shadow(0 0 12px) 的等效 σ
MARGIN = 10                     # SVG 单位,给滤镜留余量
LEVELS = 24                     # 擦入宽度分几档
FILLS = {"white": (255, 255, 255), "red": (255, 45, 45)}


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


# ---------------------------------------------------------------- 抽取
def extract():
    s = open(HTML, encoding="utf-8", errors="replace").read()
    li = s.find('<g id="logo"')
    le = s.find('<div class="boot-text"')
    if li < 0 or le < 0:
        sys.exit("找不到 #logo / .boot-text")
    logo = s[li:le]
    groups = []
    for gm in re.finditer(r'<g id="([^"]+)">(.*?)</g>', logo, re.S):
        gid, body = gm.group(1), gm.group(2)
        for pm in re.finditer(r'<path\b[^>]*?class="([^"]*)"[^>]*?d="([^"]*)"', body):
            groups.append({"group": gid, "fill": pm.group(1), "d": pm.group(2)})
    if not groups:
        sys.exit("一条 path 都没抽到")
    return groups


def write_svgs(paths):
    os.makedirs(WORK, exist_ok=True)
    body = "\n".join(
        '<path id="p%d" fill="#%02x%02x%02x" d="%s"/>'
        % (i, *FILLS[p["fill"]], p["d"]) for i, p in enumerate(paths))
    open(os.path.join(WORK, "logo-all.svg"), "w").write(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
        'width="%d" height="%d">\n%s\n</svg>' % (VB_W, VB_H, VB_W, VB_H, body))
    for i, p in enumerate(paths):
        open(os.path.join(WORK, "path-%d.svg" % i), "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
            'width="%d" height="%d"><path id="p%d" fill="#%02x%02x%02x" d="%s"/></svg>'
            % (VB_W, VB_H, VB_W, VB_H, i, *FILLS[p["fill"]], p["d"]))


def bbox_of(i):
    f = os.path.join(WORK, "logo-all.svg")
    vals = []
    for opt in ("--query-x", "--query-y", "--query-width", "--query-height"):
        r = run(["inkscape", f, "--query-id=p%d" % i, opt])
        vals.append(float(r.stdout.strip()))
    return vals


# ---------------------------------------------------------------- 渲染
def despike(alpha_im, supersample):
    """复刻 CSS 滤镜:blur(2.2) 之后 alpha' = clamp(5a - 2)。"""
    a = alpha_im.filter(ImageFilter.GaussianBlur(BLUR_STD * supersample))
    return a.point(lambda v: 0 if v * 5.0 / 255.0 - 2.0 <= 0
                   else (255 if v * 5.0 / 255.0 - 2.0 >= 1 else
                         int((v * 5.0 / 255.0 - 2.0) * 255)))


def render(paths):
    os.makedirs(THEME_LOGO, exist_ok=True)
    os.makedirs(os.path.join(WORK, "raw"), exist_ok=True)
    items = []
    for i, p in enumerate(paths):
        x0, y0, w, h = bbox_of(i)
        ax0, ay0 = x0 - MARGIN, y0 - MARGIN
        ax1, ay1 = x0 + w + MARGIN, y0 + h + MARGIN
        png = os.path.join(WORK, "raw", "%d.png" % i)
        run(["inkscape", os.path.join(WORK, "path-%d.svg" % i),
             "--export-id=p%d" % i, "--export-id-only",
             "--export-area=%.3f:%.3f:%.3f:%.3f" % (ax0, ay0, ax1, ay1),
             "--export-dpi=%.4f" % DPI,
             "--export-background-opacity=0",
             "--export-filename=" + png])

        im = Image.open(png).convert("RGBA")
        rgb = Image.new("RGB", im.size, FILLS[p["fill"]])

        crisp = rgb.convert("RGBA")
        crisp.putalpha(despike(im.getchannel("A"), SUPER))

        glow = rgb.convert("RGBA")
        glow.putalpha(im.getchannel("A")
                      .filter(ImageFilter.GaussianBlur(GLOW_STD * SUPER))
                      .point(lambda v: int(v * 0.85)))

        fw, fh = im.size[0] // SUPER, im.size[1] // SUPER
        crisp.resize((fw, fh), Image.LANCZOS).save(
            os.path.join(WORK, "raw", "c%d.png" % i))
        glow.resize((fw, fh), Image.LANCZOS).save(
            os.path.join(WORK, "raw", "g%d.png" % i))
        items.append({
            "i": i, "group": p["group"], "fill": p["fill"],
            "x": round(ax0 * SCALE, 1), "y": round(ay0 * SCALE, 1),
            "w": fw, "h": fh,
        })
        print("  path-%d  %-6s bbox=(%.1f,%.1f,%.1f,%.1f) → %dx%d"
              % (i, p["group"], x0, y0, w, h, fw, fh))
    return items


# ---------------------------------------------------------------- 数据表
def emit_script(order):
    lines = ["// >>> LOGO DATA (由 tools/build-550c-logo.py 生成,勿手改) >>>"]
    lines.append("global.LOGO_N = %d;" % len(order))
    lines.append("global.LOGO_W = %d;" % TARGET_W)
    lines.append("global.LOGO_H = %d;" % int(round(VB_H * SCALE)))
    lines.append("global.LOGO_DELAY = 0.25;")
    lines.append("global.LOGO_STEP  = 0.30;")
    lines.append("global.LOGO_WIPE  = 0.60;")
    lines.append("global.LOGO_FADE  = 0.35;")
    lines.append("global.LOGO_TEXT  = 2.40;")
    lines.append("global.LOGO_FIN   = 2.45;")
    lines.append("global.LOGO_X = []; global.LOGO_Y = [];")
    lines.append("global.LOGO_PW = []; global.LOGO_PH = [];")
    lines.append("global.LOGO_CW = [];")
    for k, it in enumerate(order):
        lines.append("LOGO_X[%d] = %s; LOGO_Y[%d] = %s;"
                     % (k, it["x"], k, it["y"]))
        lines.append("LOGO_PW[%d] = %d; LOGO_PH[%d] = %d;"
                     % (k, it["w"], k, it["h"]))
    n = 0
    for it in order:
        for j in range(LEVELS + 1):
            lines.append("LOGO_CW[%d] = %d;"
                         % (n, max(1, int(round(it["w"] * j / float(LEVELS))))))
            n += 1
    lines.append("// <<< LOGO DATA <<<")
    table = "\n".join(lines)

    src = open(SCRIPT, encoding="utf-8").read()
    pat = re.compile(r"// >>> LOGO DATA.*?// <<< LOGO DATA <<<", re.S)
    if not pat.search(src):
        sys.exit("550c.script 里找不到 LOGO DATA 标记块")
    open(SCRIPT, "w", encoding="utf-8").write(pat.sub(lambda m: table, src))
    print("  已写入 550c.script 数据表(%d 条 × %d 档)" % (len(order), LEVELS + 1))


def main():
    print("[1/4] 从 HTML 抽取 path")
    paths = extract()
    print("      抽到 %d 条:%s" % (len(paths), [p["group"] for p in paths]))
    write_svgs(paths)

    print("[2/4] inkscape 光栅化 + PIL 复刻 despike 滤镜")
    items = render(paths)

    print("[3/4] 按 bbox.x 排序(与 playBoot 的 getBBox().x 一致)")
    order = sorted(items, key=lambda d: d["x"])
    print("      顺序:" + " → ".join(str(o["i"]) for o in order))
    for k, it in enumerate(order):
        shutil.copy(os.path.join(WORK, "raw", "c%d.png" % it["i"]),
                    os.path.join(THEME_LOGO, "path-%d.png" % k))
        shutil.copy(os.path.join(WORK, "raw", "g%d.png" % it["i"]),
                    os.path.join(THEME_LOGO, "glow-%d.png" % k))

    print("[4/4] 生成脚本数据表")
    emit_script(order)

    json.dump({"order": [o["i"] for o in order], "items": items},
              open(os.path.join(WORK, "manifest.json"), "w"), indent=2)
    print("完成,素材在", THEME_LOGO)


if __name__ == "__main__":
    main()
