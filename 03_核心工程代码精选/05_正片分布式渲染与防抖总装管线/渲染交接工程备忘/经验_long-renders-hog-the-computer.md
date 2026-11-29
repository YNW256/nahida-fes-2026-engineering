---
name: long-renders-hog-the-computer
description: 长时间后台渲染（Blender 动画等）会占满用户电脑资源；开渲前先说要多久，优先只渲短的测试段，用户说暂停就立刻停
metadata:
  node_type: memory
  type: feedback
  modified: 2026-10-21T03:16:19.241Z
---

后台跑 Blender 动画渲染（几十分钟级）会明显拖慢用户的电脑。2026-10-21 MC 动画项目里，两版低清预览接力渲染约 40 分钟，用户中途请我先暂停。

**Why:** 用户在用同一台电脑做别的事，渲染一直占着 CPU/GPU。

**How to apply:** 开长渲染前说清要跑多久；测试镜头之类的改动先只渲能说明问题的几秒（`--range`）或更低分辨率，确认方向后再整段渲；用户说暂停就用 TaskStop 停掉，并确认没有残留的 Blender 进程，告诉他渲到哪一帧、之后怎么接着渲。另见 [[nahida-mc-firstperson-clip]]、[[reply-language-chinese]]。

**暂停（不取消）渲染（10-23）**：用户说"暂停、让出资源、稍后继续"时，给渲染的进程树发 SIGSTOP（node 加它下面所有 chrome-headless-shell），继续时发 SIGCONT。找进程别用 `pgrep -f "<命令里的字>"` 在同一条 shell 里 kill——会匹配到这条 shell 自己、把自己也停住；先拿到 node 的 PID，再按父子关系往下找。停住时 CPU 归零、内存还占着；Remotion 每帧有超时（--timeout），超时按墙钟算：10-23 停了三小时，SIGCONT 后立刻超时、整条白渲（一整条视频渲完前不落盘）。所以长片一开始就按段渲成多个文件再 ffmpeg concat 无损拼（正片开场前用 `--frames` 或分段合成，一段一两分钟），要暂停就停在段与段之间或直接停掉当前段，继续时跳过已有的段。
