---
name: svg-borders-single-curve
description: 画SVG边框/细线要像人一样画：一根完整曲线加描边，不要用两条轮廓夹出一条色带；细线整根画长再用形状裁
metadata:
  type: feedback
---

用户2026-10-20（合作自拍机品牌标题底板、丝带）："要学习人类的SVG绘制思维哦，这种边框应该是一'根'完整的曲线，而不是两条线夹出来的边。这样更完美。"

**Why:** 我把Codex平涂图按颜色描成矢量时，白边、浅绿细带是"外轮廓减内轮廓"夹出来的填色带，边缘发毛、粗细不匀；人画会用一根路径加stroke。

**How to apply:**
- 底板/徽章：一根外轮廓（填底色 + 描边当白边）+ 往里收的一根曲线（只描边当内线）。轮廓从位图取时：左右对称 → 滑动平均去抖 → Douglas-Peucker抽成少量锚点 → 过点平滑；拉伸比例时换算锚点坐标，不用transform（线宽才不变形）。
- 丝带：上下沿各一根二次曲线；带上细线是平行的单根曲线，整根画长、用带子外形clipPath裁，不要两头提前收住。
- 书法字（有粗细）可以是填色的形。
- 例子：合作自拍机品牌e_title.py。相关 [[codex-image-reference-prompting]]、[[layout-defects-audit-globally]]
