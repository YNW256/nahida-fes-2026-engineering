---
name: online-graphics-use-recent-styles
description: 生日会线上图（置顶评论、通知等）别用账号旧的公告封面样式，要照最近做得好的——Coser出席确认那套或节目单那套；多看参考、素材去附近会话找（10-27用户）
metadata:
  type: feedback
---

10-27做B站置顶评论图「花神诞祭 正在进行中」。我第一版照素材库 `04宣发图/公告/` 里账号自己的公告封面做（左上账号标、左对齐大标题、浅绿渐变），用户说：「不要用这种旧版设计哦hh，去看一下最近做的优秀设计（其他Claude会话的）可以用coser那个风格，或者节目单的风格。素材也可以找找附近的会话。多看参考哦」。

**Why:** 那批公告封面是活动早期的旧视觉，太素；最近Coser出席确认（`线上_Coser出席确认/make_coser.py`）和节目单（`线上_节目单/`）是他认可的新样子，同一时期的线上图要和它们一套。

**How to apply:**
- 做线上宣发 / 通知图，先翻最近的成品：Coser出席确认（厚边贴纸照片、绿字贴纸大标题、暖黄斜条、斜色带、四叶星、半身妲猫猫）和节目单（绿顶带 + 浅色葫芦格 + 翻牌时刻）；不要回头用素材库的旧公告模板。
- Coser那套可以直接 `import make_coser as MC` 复用（DEFS、rays、dots、lib四叶印、title_block、spark、cat、finish），改 `MC.TITLE` / `MC.TAG` / `MC.TITLE_H` 换字。例子：`线上_花神诞祭置顶评论/make_poster.py`（主角换成会场实机截图贴纸）。
- 素材先去附近会话的工作区找（正片02_资料 的会场动画、素材库06界面设计 的透明底logo等），不要只用手边的一张。
相关：[[nahida-coser-attendance-posters]]、[[nahida-online-programme-longimage]]、[[cover-one-visual-language-thumbnail]]
