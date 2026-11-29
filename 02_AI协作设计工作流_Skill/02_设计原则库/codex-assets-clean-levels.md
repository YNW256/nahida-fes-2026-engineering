---
name: codex-assets-clean-levels
description: Codex生成的扁平素材用之前先过色阶清理（tools/clean_flat.py），去掉脏纹理；原图先备份
metadata:
  type: feedback
---

Codex出的扁平图（地图、云、熊猫这类）放进片子之前，先用 `<正片工程>/tools/clean_flat.py <原图> <输出> -k <主色数>` 滤一遍：保边平滑 → k-means主色归并（靠近色板的吸到色板色，色板色一直留作候选，小面积点缀色不丢）→ 2倍大小归色 + 中值去斑 → 缩回原大。原图备份在同目录的 `_raw_*` 里。

**Why:** 用户2026-10-26：「codex生成的素材很容易有脏脏的纹理感，你看看能否使用前用"色阶"一类的功能滤一下」。

**How to apply:** 地图k取10–12、云6、角色/动物8；清理后放大看一眼小面积的点缀色（比如故宫暖黄屋顶）还在不在，再渲。相关：[[codex-image-reference-prompting]]、[[nahida-video-codex-flat-assets-allowed]]。
