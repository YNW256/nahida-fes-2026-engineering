---
name: chrome-subpixel-snapping-rules
description: Remotion/Chrome 慢动画抖动的根因和修法（10-26 实测）：left/top 吸整像素、transform 不吸；HTML/svg 文字竖向动一律吸，只能画字形路径；查法和工具位置
metadata:
  node_type: memory
  type: reference
  modified: 2026-10-26T06:21:52.478Z
---

10-26 查正片「成都站抖动」时实测的规矩（正片工程的 Remotion 4 / chrome-headless-shell）：
- 用 **left / top** 摆位置、每帧走零点几像素的元素，会被吸到整像素，变成「停停停跳」。元素大小还按小数在变（缩放、慢推）的话，会走成锯齿：先蹭几帧，再跳回 1 px。
- 改成 **transform: translate(...)** 就是亚像素，带 overflow:hidden + mask 的盒子也一样；svg 里的 `<g transform>` 也行（WaypointV2、H3Coach 的写法）。
- **HTML 文字和 svg `<text>` 竖着动**，不管 transform 加 scale、rotate、translate3d、geometricPrecision 都会吸整像素。只能改成字形路径（fontTools 取方圆体 wght700/BEVL100 的轮廓）：黄山标题、旅行笔记都是这么改的（screen/noteGlyphs.ts，改了文字要重跑 make_note_glyphs.py）。

**How to apply:**
- 写慢推、慢漂、减速尾巴时，位置一律走 transform。文字要动的话，画成字形路径。
- 查抖动的工具在 `纳西妲生日会正片/06_总装/抖动检查/工具/`（README 有用法）：jflag 全片初筛，jshow 看逐帧位移，jpos 量绝对位置（别把逐帧位移累加起来画曲线，会有偏差）。`cv2.phaseCorrelate` 会改写输入，要传副本。
- 用 60 帧低清源查，别拿 30 帧小样查。
- 相关：[[motion-smoothness-frame-by-frame]]、[[nahida-video-round7-status]]
