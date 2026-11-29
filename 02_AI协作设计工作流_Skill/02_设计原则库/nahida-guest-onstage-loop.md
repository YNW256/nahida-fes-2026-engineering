---
name: nahida-guest-onstage-loop
description: 上海10.27「嘉宾登场」横版循环画面（特邀Coser、Coser C，16:9）：嘉宾登台时播放、不是出席确认宣传；工程位置、静帧v1做法、Coser C用她亲修版像素；Haiku初稿已归档
metadata:
  type: project
---

2026-10-27用户要给上海10.27两位特邀嘉宾（特邀Coser、Coser C）各做一条16:9横屏循环动态海报，先出静帧；中途改口径："轮播视频需要做成「嘉宾登场」画面，是嘉宾已经登台时播放的，不是活动前的「出席确认」宣传"。之前一个Haiku会话做的横版初稿"很差很差"，已归档到 `线上_Coser出席确认/_归档/`（只动它，不动更早认可的稿和原始素材）。属于 [[nahida-coser-attendance-posters]]，风格还学 [[nahida-changsha-big-screens]]、[[nahida-venue-carousel-screens]]。

- 工程：`纳西妲生日会稿件/线上_Coser出席确认/嘉宾登场_上海1027/`（进度.md是接着做的入口）；Remotion在 `动效/`（node_modules链到正片工程），人物素材 `prep_figures.py`（make_coser.figure() 按2倍版面跑，中间文件写在自己的 素材/，不碰出席确认那边）。
- Coser C要用Coser亲自修图指定版：她修的是出席确认成品（脸型、嘴、眼睛），整体颜色和我们流程几乎一样（中位差7/765）。做法是SIFT对齐后整个人换成她的像素，她那张被四叶星、胶囊、边框挡住的约3%用我们的补。只贴脸、按颜色线性拟合会把她的脸拟成发灰（拟合区被遮挡物带偏）。
- 静帧v1的版式、文案、假设见进度.md；等用户回话。

**How to apply:** 改文案或换照片先读进度.md；"登场"画面不写出席确认、日期、会场这类宣传信息，字组放中间偏上（台上的人会挡屏幕下半）。
