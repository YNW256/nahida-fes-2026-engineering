---
name: macos-trackpad-gestures
description: 用户用MacBook：可缩放/平移的网页视图（时间轴、图谱、画布）都要接macOS触控板——双指滑平移、捏合以指针处缩放
metadata:
  type: feedback
---

用户提过两次：06-30知识图谱「希望能通过触控板的多指操作来缩放和位移」，10-29生日会时间轴「需要适配macOS触控板平移和缩放」。

**Why:** 用户主要在MacBook上看，库默认把双指滑当缩放会挡住平移，用起来很别扭。

**How to apply:** 自己接管wheel（passive: false + preventDefault）：`ctrlKey` 的wheel = 捏合（Chrome/Edge/Firefox），按指针位置缩放；其余deltaX/deltaY = 平移（时间轴是左右移时间、上下翻行，一次手势锁一个方向免得晃）；Safari另接gesturestart/gesturechange；`overscroll-behavior: none` 防左右滑触发浏览器后退。写法见 <本地技能模板目录> 模板和 旅叶知微_生日会总结/02_工作事件表/index.html。相关：[[nahida-birthday-summary-plan]]
