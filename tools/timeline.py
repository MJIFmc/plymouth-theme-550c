#!/usr/bin/env python3
"""把录下来的开机视频做量化时间线:每秒一帧,判断屏幕处于哪种状态。

输出每 2 秒一行的:时间 / 平均亮度 / 青色调像素占比 / 判断
用来客观证明"550C 主题覆盖了哪一段开机过程"。
"""
import subprocess
import sys
import os
import tempfile

W, H = 160, 100


def frame_stats(video, t):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = f.name
    subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", video,
         "-frames:v", "1", "-vf", f"scale={W}:{H}", "-y", path],
        check=False)
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
    except Exception:
        os.unlink(path)
        return None
    os.unlink(path)
    px = list(im.getdata())
    n = len(px)
    lum = sum((r + g + b) for r, g, b in px) / (3.0 * n)
    cyan = sum(1 for r, g, b in px
               if b > 60 and g > 60 and b > r + 20 and g > r + 10) / float(n)
    blue = sum(1 for r, g, b in px
               if b > 70 and b > r + 30 and b > g + 20) / float(n)
    return lum, cyan, blue


def classify(lum, cyan, blue):
    if lum < 3.0:
        return "黑屏"
    if blue > 0.08:
        return "Kubuntu 桌面/安装器"
    if cyan > 0.030:
        return "★550C 主题(日志滚动)"
    if lum < 45:
        return "★550C 主题(开场/静态)"
    return "亮色画面"


def main():
    video = sys.argv[1]
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 110
    print(f"{'时间':>6} {'亮度':>7} {'青':>7} {'蓝':>7}  判断")
    t = 0
    while t <= dur:
        st = frame_stats(video, t)
        if st:
            lum, cyan, blue = st
            print(f"{t:>5}s {lum:>7.2f} {cyan:>7.3f} {blue:>7.3f}  "
                  f"{classify(lum, cyan, blue)}")
        t += 2


if __name__ == "__main__":
    main()
