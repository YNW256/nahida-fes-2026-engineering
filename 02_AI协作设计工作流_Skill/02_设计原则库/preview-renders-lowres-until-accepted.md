---
name: preview-renders-lowres-until-accepted
description: 正片包装 / 开场前动画迭代期只渲低清（--scale=.5），全部验收之后再渲高清版
metadata:
  node_type: memory
  type: feedback
  modified: 2026-10-23T08:16:26.985Z
---

迭代、给用户看效果的视频一律渲低清（Remotion `--scale=.5`，960×540），全部验收之后再统一渲高清版。

**Why:** 用户10-23说"后续渲染的时候只需要低清一些的就好哈哈，全部验收之后再渲染高清版"——开场前动画90秒一段全高清要15～20分钟，还会挡住子会话排队的渲染（它们会等到没有remotion在跑才开渲）。

**How to apply:** 预览、抽帧都用低清；文件名带「低清」；在进度.md里记哪些段已验收、还没出高清。和 [[long-renders-hog-the-computer]] 一起用：长渲染前说时长、nice降优先级。
