---
name: chrome-subpixel-snapping-rules
description: Remotion/Chrome慢动画抖动的根因和修法（10-26实测）：left/top吸整像素、transform不吸；HTML/svg文字竖向动一律吸，只能画字形路径；查法和工具位置
metadata:
  node_type: memory
  type: reference
  modified: 2026-10-30T14:24:39.459Z
---

10-26查正片「成都站抖动」时实测的规矩（正片工程的Remotion 4 / chrome-headless-shell）：
- 用 **left / top** 摆位置、每帧走零点几像素的元素，会被吸到整像素，变成「停停停跳」。元素大小还按小数在变（缩放、慢推）的话，会走成锯齿：先蹭几帧，再跳回1 px。
- 改成 **transform: translate(...)** 就是亚像素，带overflow:hidden + mask的盒子也一样；svg里的 `<g transform>` 也行（WaypointV2、H3Coach的写法）。
- **HTML文字和svg `<text>` 竖着动**，不管transform加scale、rotate、translate3d、geometricPrecision、filter都会吸整像素。
- **10-30 LLMPod实验更正：给动的文字元素加 `will-change: transform` 就是亚像素**（全分辨率量，和对照方块完全一致，停稳后一样清晰）。比画字形路径简单得多，文字可以照常从数据来。**但只能在动的那几帧开**（`willChange: t < 1 ? 'transform' : undefined`）：一直挂着的话静止的字会逐帧微微闪（全分辨率0.1–0.15 px，半分辨率预览 ±1 px）。实验在LLMPod的 `04_动效/remotion/src/JitterLab.tsx`。以前正片是改成字形路径（fontTools取方圆体轮廓，screen/noteGlyphs.ts）——那条路也能用，但优先试will-change。

**How to apply:**
- 写慢推、慢漂、减速尾巴时，位置一律走transform。文字要竖着动的话，动的那几帧加will-change（不行再画成字形路径）。
- LLMPod也有一份移植的工具：`LLMPod_视觉系统/04_动效/remotion/scripts/jitter/`（README写了10-30的结论）。jflag会把「换字、打字」的地方报成来回抖，看jshow排除。
- 查抖动的工具在 `纳西妲生日会正片/06_总装/抖动检查/工具/`（README有用法）：jflag全片初筛，jshow看逐帧位移，jpos量绝对位置（别把逐帧位移累加起来画曲线，会有偏差）。`cv2.phaseCorrelate` 会改写输入，要传副本。
- 用60帧低清源查，别拿30帧小样查。
- 相关：[[motion-smoothness-frame-by-frame]]、[[nahida-video-round7-status]]
