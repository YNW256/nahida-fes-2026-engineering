---
name: fangyuan-middle-dot-no-spaces
description: 阿里妈妈方圆体排字时「·」前后不加空格（这款字的间隔点自带很宽的左右空白，加空格就显得太散）
metadata:
  type: feedback
---

2026-10-18用户（做北京一图流时）："使用阿里妈妈方圆体时，·的前后不要加空格，否则间距过大了。"

**Why:** 方圆体的「·」本身左右留白就大，再加空格，「北京场 · 场地升级」看起来像断成两截。

**How to apply:** 凡是用阿里妈妈方圆体排的字（生日会稿件几乎全是），写「A·B」不写「A · B」。已改过的：`线上_一图流_上海/make_yitu.py`、`线上_一图流_北京/make_yitu_bj.py`、`线下_扭蛋机KT板/make_kt.py`（2026-10-18统一替换；之前已交付的上海长图、扭蛋机门头印刷文件还是带空格的旧版，没重出）。其他旧脚本里还有带空格的，改到哪件再顺手改。相关：[[nahida-wordmark-use-sparingly]]、[[nahida-birthday-graphic-design]]
