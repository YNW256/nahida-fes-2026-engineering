---
name: remotion-1080-render-settings
description: 正片1080p60全片渲染实测（10-26）：包装段用 --gl=angle、开场前翻牌墙用默认、两进程×4标签页；全片65分钟；脚本render_full_1080.py
metadata:
  node_type: memory
  type: project
  modified: 2026-10-25T20:44:55.739Z
---

10-26用户要「测试全片渲染的时长」，实测结果（M1 Pro 16 GB，边用电脑边渲，nice 10）：

- 包装段一律加 `--gl=angle`（走GPU）：片尾名单C5-Credits 1.7 → 15.7帧/秒，结尾花车6.7 → 18，报幕卡12.9 → 18；画面逐帧比过一致。
- 开场前翻牌墙（P-Preshow-*）**不要**加，GPU上反而慢15–30%。
- 两个Remotion进程并行、各 `--concurrency=4`，比一个进程6个标签页吞吐多约43%。硬件编码没用。
- 全片88.6分钟（开场前10分钟 + 正片）共65分钟：Remotion 38.6 + 节目转码/统一编码/拼片26.4。全用默认设置估计约4小时。
- 瓶颈是片尾名单（占Remotion耗时三分之一）；中间文件按段缓存，改一段只重渲那段。

**How to apply:** 正片定稿后渲高清直接用 `python3 scripts/assemble/render_full_1080.py`（05_动效工程 下；先按文件头说明打包到out/v3x/full1080/bundle/），它调 `build_rough.py --v2 --hd`。节目临时替换写在build_rough.py的SRC_OVERRIDE（只在 --hd里生效、不改片序；10-26上午主线四城/夙愿终版/大合唱已写进片序，SRC_OVERRIDE只剩12单品作者D待确认版）。报告在06_总装/全片_1080p60_测试/渲染耗时.md。

片源问题：《夙愿》10-24版1:29.8–1:36.7有剪辑软件的蓝色「New frames need analyzing」提示条；10-26终版MV-2已去掉（逐帧比过，其余一样）。查提示条可用「蓝色占满一行」检测（b>r+70且b>g+70的像素占一行六成以上）。最终交付规格按10-25用户答复：最高4K 60fps、标准1080p 30fps。相关：[[nahida-video-main-folder]]、[[long-renders-hog-the-computer]]、[[preview-renders-lowres-until-accepted]]

**改了public里的素材以后**：1080用的是预先打好的包（out/v3x/full1080/bundle/<入口>/public是打包时拷的一份），换图要同步进对应包的public（或重新打包），并把out/v3x/full1080/pkg里受影响段的缓存挪走——render_full_1080.py只按帧数判断要不要重渲，帧数没变就会沿用旧画面。10-26叶间来信成片换cafe_1–5.jpg时这么做过（缓存挪到pkg/_旧_来信预览占位/）。

**缓存判断（10-26修）**：build_rough.py的节目 / 包装中间文件原来只看帧数，同样长的新片源（重庆10-26、叶间来信成片）会沿用旧画面；现在每个work/v###.mp4旁边有 .sig（源文件、大小、修改时间、入点、段名），对不上就重转。render_full_1080.py的包装段缓存原来也只看帧数，现在还要比打包目录里最新的文件新。打包是10-26 03:21打的，之后改过的代码（60、61、62等）要重新打包才会进1080；最终交付前把所有入口重新打包一遍。

**开场前交接（10-26）**：开场前「叶幕降临」归开场前会话（就是启动本会话的「纳西妲生日会正片」那个会话）。render_full_1080.py不再渲P-Preshow、不再配声音，只检查out/v3x/full1080/preshow_1080p60.mp4（开场前会话把带最终声音的1080p60成片放这里，第七轮605.5秒）；build_rough --hd按它的实际长度接开场曲。

**局部替换（10-26用户：「中间部分也要考虑局部快速替换」）**：build_rough的中间文件改成按内容命名（work/v_<签名哈希>.mp4，签名含源文件大小/修改时间/入点/段名/淡出），插段删段不连带重做，拼片 -c copy。render_full_1080.py：--only=合成名 只重渲点名的卡（其余有就用，不管包是不是更新过）；--refresh-comps重新打包后刷新comps_all.txt帧数；--skip-render只总装。换一段 ≈ 那张卡的渲染 + 3–5分钟拼片混音。旧的work/v###.mp4 + .sig已不再用，可以清。
