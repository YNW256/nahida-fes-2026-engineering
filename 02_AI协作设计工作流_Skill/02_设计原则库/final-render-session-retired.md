---
name: final-render-session-retired
description: 用户10-26夜：「不要再使用最终渲染（废弃）这个会话了」——正片渲染、拼接、出版本由主会话自己做；台式机也不用，全部在Mac上渲
metadata:
  node_type: memory
  type: feedback
  modified: 2026-10-26T15:21:01.646Z
---

用户10-26约23:15说：「不要再使用最终渲染（废弃）这个会话了哦」。

**Why：** 当晚这个会话和台式机来回切换，出了好几次误操作：清缓存删掉了台式机交的4K片尾、通道关了又开、清单反复改。用户不想再走这条线。

**How to apply：**
- 不再给最终渲染会话 <local-session> 发消息，也不再把活派给它。
- 正片的渲染、转码、总装、换版都由主会话自己做，全部在Mac上跑，截止时间是10-27中午12:00（见 [[nahida-video-pending-deliveries-1026]]）。
- 它留下的东西可以照用：
  - 脚本：dist_render.py、render_full_1080.py、build_rough.py。
  - 清单：06_总装/最终渲染_交接/待渲染清单_1026夜.md（台式机那部分作废）。
- 台式机渲完交回的4K片尾C5-Credits（如果到了，在out/v3x/dist/inbox）：用户在那边说过「交件到Mac就行」。用不用要先看接缝，见 [[render-outputs-concat-ready-no-pitfalls]]。
