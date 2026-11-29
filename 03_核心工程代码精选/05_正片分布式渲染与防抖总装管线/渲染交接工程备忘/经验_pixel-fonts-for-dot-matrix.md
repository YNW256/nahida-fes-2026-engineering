---
name: pixel-fonts-for-dot-matrix
description: 做点阵屏 / 像素字时用本机已装的像素字体点对点取样（Fusion Pixel 8/10/12px 简中、Ndot 55），别把普通字体栅格化
metadata:
  type: feedback
---

2026-10-23 正片包装「屏与导视」实验做 LED 点阵屏时，我先把方圆体按 16 点栅格化，笔画粘成一团。用户说："点阵屏的字体可以用像素字，电脑上有几个的，你可以尝试点对点。"

**Why:** 真点阵屏用的是一像素宽笔画的点阵字库；普通字体缩到十几像素再取阈值，笔画会粘连，一看就假。

**How to apply:**
- 本机 `<本地字体目录>/` 里有：`fusion-pixel-{8,10,12}px-monospaced-zh_hans.ttf`（OFL，简中全；family 名如 "Fusion Pixel 12px Mono zh-Hans"，upem 1200、ascent 1000 → 12px 时基线在第 10 行），`Ndot-55.otf`（只有拉丁字母）。系统里还列着一个 PerfectPixel。
- 点对点：按字体原生像素大小（12px）在整数坐标上画，一个像素对一颗灯；要大字就把每个像素放大成 k×k 颗灯，不要换大字号重新栅格化。
- 这些字体不在工程的 `public/` 里，Remotion 靠系统字体渲染；交接或换机器时要拷字体文件。做法见 `纳西妲生日会正片/05_动效工程/src/v3x/screen/LedBoard.tsx`。
- 相关：[[nahida-birthday-main-video]]、[[rough-or-refined-never-between]]
