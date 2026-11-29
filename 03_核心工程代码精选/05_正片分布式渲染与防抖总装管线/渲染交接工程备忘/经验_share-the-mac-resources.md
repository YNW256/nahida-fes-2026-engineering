---
name: share-the-mac-resources
description: 用户一边用电脑一边让我干活：computer use 会打扰他，用完就释放、不需要别申请；重计算降优先级、限线程，给他留约两成
metadata:
  node_type: memory
  type: feedback
  modified: 2026-10-22T01:21:30.204Z
---

2026-10-22 用户说：我用 computer use 读飞书时他那边"似乎会被影响"，没需求就先别申请；他同时要在电脑上做别的事，问能不能只占约 80% 的资源（"只是问问，实现不了用全部也可以"）。

**Why:** 全屏控制会把应用拉到前台、改窗口大小、占剪贴板；本机是 M1 Pro（8 性能核 + 2 能效核、16 GB 内存），重渲染很容易把他的工作挤卡，内存比 CPU 更紧。

**How to apply:**
- computer use 只在确实要用时申请，用完立刻 `release_full_control`；要读飞书类资料，优先请用户转发或截图。
- 重活一律 `nice -n 10` 起，限线程：ffmpeg `-threads 6`、Remotion `--concurrency 4`（或在 remotion.config.ts 设）、Blender `-t 6`；同一时间只跑一个重任务，视频类子代理最多两路并行。
- macOS 没有硬性按百分比限 CPU 的办法，`taskpolicy -b` 会只用 2 个能效核、太慢，不用。
- 相关：[[long-renders-hog-the-computer]]
