---
name: freeze-assembly-code-during-final-render
description: 终渲/转码期间别碰build_rough.py的make_video、ENC、签名和片序——中间文件按签名命名，一改就全部失效重转（10-26撞过一次）
metadata:
  node_type: memory
  type: feedback
  modified: 2026-10-26T08:21:49.618Z
---

正片终渲时，别的会话（最终渲染会话、台式机）会按 `build_rough.py` 当时的代码导出转码命令，中间文件名是make_video签名（输入、文件大小/时间、滤镜相关字段）的哈希。10-26 15:39我在make_video里试加颜色转换又3秒后退回，正好夹住对方导出命令的时刻，两台机器转好的25条节目全部对不上，总装停下重转约15分钟。

**Why:** 用户要「尽快给我」，重转直接拖慢出片；签名一变，缓存全废。

**How to apply:** 终渲开始到出片之间，`build_rough.py` 的make_video（滤镜、签名）、ENC、`01_片序.json`、音效表一律冻结；要改先问最终渲染会话。想做实验（比如颜色）就复制到草稿目录里测，确认要改再和对方约时间。颜色那次的结论：Remotion的yuvj420p/bt470bg交给ffmpeg自动转就是对的，别手动指定矩阵。10-26夜补充：用户定统一电视范围，矩阵仍然交给自动转，只显式加了 `out_range=tv` 和accurate_rnd。这次改动在台式机统一编码之前，已通知最终渲染会话重新导出。相关：[[nahida-final-render-dual-machine]]、[[remotion-1080-render-settings]]

**10-26傍晚4K阶段**：用户在最终渲染会话说「你就按照4K的全部需求来做……后续我们只要拼接就能用的那种」。我给build_rough.py加了 `--uhd`（自动带 --hd的全部行为，只换3840×2160、full4k/pkg、full4k/work、06_总装/终版_4K60），1080签名经干跑确认没变（干跑脚本scratchpad/dry_build.py：替换run/probe_frames、在混音前return）。4K素材做完前同样冻结；片序60合成要临时切换（重拼账号主页版）先问最终渲染会话。
