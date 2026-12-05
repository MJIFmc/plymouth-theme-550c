# 素材来源与授权

代码部分是 **MIT**(见仓库根目录 `LICENSE`)。这个文件说明**素材**从哪来、以及哪些东西**不在**仓库里。

## 1. 动画几何数据

开场动画的几何与时序**不是手绘的**,是从下面这个上游项目里的素材 HTML 逐字截取出来的:

* 上游:[yannicksong0106/dsh-550c-boot](https://github.com/yannicksong0106/dsh-550c-boot)(**MIT**)
* 用到的部分:`assets/550C-source.html` 里 `<div id="boot">` 那一段
  * `<g id="logo" filter="url(#despike)">` —— 6 条 path(5 白 `#fff` + 1 红 `#ff2d2d`,红的那个是 `0`)
  * 滤镜 `despike` = `feGaussianBlur(stdDeviation=2.2)` + `feFuncA(slope=5, intercept=-2)`
  * `playBoot()`:`getBBox().x` 排序后,每条 `delay = 250 + i*300 ms`;
    `clip-path: inset(0 100% 0 0 → 0 0 0 0)` 用 0.6 s 从左擦入;`opacity .08 → 1` 用 0.35 s;
    2400 ms 出 `boot-text`;2450 ms 起进入呼吸辉光
  * `#logo.finished` 的 `drop-shadow(0 0 8px → 18px)` 2.6 s 循环

### 怎么变成 plymouth 能用的 PNG

`tools/build-550c-logo.py`:

1. 每条 path 用 `inkscape --query-id=pN --query-x/...` 查真实包围盒;
2. `--export-area` 单独光栅化(2× 超采样);
3. 在 PIL 里**自己实现那个 despike 滤镜**(`blur(2.2)` 后 `alpha*5-2`),得到透明 PNG;
4. 另存一份更宽的模糊层作为 `glow-*.png`,plymouth 里靠改它的 opacity 做呼吸辉光;
5. 按 `getBBox().x` 排序写回 `550c.script` 的 `LOGO DATA` 块。

plymouth 侧用 `Image.Crop()` 做 0.6 s 横向擦入、`Sprite.SetOpacity()` 做淡入 ——
**原生绘制,不是播视频**,所以分辨率无关、不吃显存、时间轴还能随开机实际时长调整。

### 为什么仓库里没有那个 HTML

`assets/550C-source.html`(约 80 KB)体积不大,但它是上游项目的产物,
为避免二次分发带来的困扰,仓库不带它。想自己重建素材:

```bash
mkdir -p assets
curl -L -o assets/550C-source.html \
  https://raw.githubusercontent.com/yannicksong0106/dsh-550c-boot/main/assets/550C-source.html
sudo apt install inkscape
python3 tools/build-550c-logo.py      # 重新生成 plymouth/logo/*.png 并回写时间轴
python3 tools/extract-550c-boot-stage.py   # 顺便导出一份可单独播放的 HTML 预览
```

## 2. 关于 550C 的视觉设计(重要)

**550C 的外观、配色、界面出自电影《流浪地球》,版权归电影版权方所有。**
本项目是**非商业的粉丝作品**,与电影版权方无关,也不包含任何电影画面/截图 ——
全部几何数据都来自上面那个 MIT 协议的网页实现。

如果你要商用,请自行评估素材的授权风险;代码部分(MIT)不受此限制。

## 3. 不在仓库里的东西

| 东西 | 原因 | 替代 |
|---|---|---|
| `DroidSansFallbackFull.ttf`(4 MB) | 字体体积大,且发行版包里就有 | 安装脚本/字体 hook 会自动在系统里找 droid → noto → wqy 任一 CJK 字体;一个都没有时提示装 `fonts-droid-fallback` |
| 演示视频(`*.mp4`) | 体积 | 仓库只放 `docs/PREVIEW/` 里的截图 |
| 录制用的虚拟机镜像 | 8 GB 级 | 见 `docs/PITFALLS.md` 里"别用手工注入 initrd 测"一节的说明 |

## 4. 致谢

* [yannicksong0106/dsh-550c-boot](https://github.com/yannicksong0106/dsh-550c-boot) —— 动画几何与配色(以及那个很妙的 despike 滤镜)
* [mainframed/Hackers-Plymouth](https://github.com/mainframed/Hackers-Plymouth)、
  [storax/plymouth-matrix-theme](https://github.com/storax/plymouth-matrix-theme) —— plymouth script 插件的用法参考
* 既有但**不满足"滚动真实日志"**的项目(供对比):
  [Davidyz/plymouth-theme-550w](https://github.com/Davidyz/plymouth-theme-550w)(只有 logo)、
  [steven-cmy/550W-splash](https://github.com/steven-cmy/550W-splash)(Plasma 5 静态背景)
