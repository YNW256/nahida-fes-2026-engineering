---
name: annotated-output-backup-before-rerender
description: 用户会直接在我的输出图（长图JPG）上写红字批注再让我改；重新出图前先把那张备份，否则会被同名输出覆盖
metadata:
  type: feedback
---

2026-10-19抖音征集长图：用户在 `输出/抖音创作征集_活动长图.jpg` 上直接加红字批注，我读完批注后重新出图，同名JPG被覆盖，批注原图丢了（只剩我截的半分辨率片段）。

**Why:** 用户的批注是他的工作成果，覆盖掉就没法回看、也没法和新版对照。

**How to apply:** 用户说"我编辑了 <某输出文件>"时，先 `cp` 一份到 `输出/批注_<日期>/` 再动脚本；找红字可以按颜色阈值（R>200, G<80, B<80）连通域定位后逐块截图看。相关：[[nahida-douyin-call-longimage]]
