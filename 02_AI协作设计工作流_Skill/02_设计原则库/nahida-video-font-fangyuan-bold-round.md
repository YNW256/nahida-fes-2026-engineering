---
name: nahida-video-font-fangyuan-bold-round
description: 生日会最新字体要求：主要字体一律阿里妈妈方圆体Bold Round（wght 700、BEVL 100），艺术字可以用别的；不要看早期的视觉手册
metadata:
  type: feedback
---

用户2026-10-22说：不要看早期的视觉手册；最新要求是主要字体一律阿里妈妈方圆体Bold Round，艺术字可以是别的。

**Why:** 早期视觉手册里的字体搭配（普惠体正文、文楷信件等）已经过时。

**How to apply:**
- 标题、名单、标签、正文都用方圆体Bold Round。可变字体文件的轴：wght 700、BEVL 100就是Bold-Round（BEVL 80是普通Bold，1是Square）。CSS写 `font-variation-settings: "wght" 700, "BEVL" 100`。正片工程里是 `theme.ts` 的 `FY`。
- 只有艺术字（如立体大字的城市名）可以换别的字体。
- 「·」前后不加空格，见 [[fangyuan-middle-dot-no-spaces]]。
- 以前写过"用视觉手册三档绿"之类的规矩，遇到时先确认是不是早期手册来的。相关：[[nahida-birthday-handbook-and-site]]、[[nahida-wordmark-use-sparingly]]、[[nahida-birthday-main-video]]
