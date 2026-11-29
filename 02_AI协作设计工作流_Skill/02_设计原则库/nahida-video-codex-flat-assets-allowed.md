---
name: nahida-video-codex-flat-assets-allowed
description: 正片包装10-22起可以直接用Codex生成的透明底素材（必须扁平 / SVG风格），每张都要留备注说明是AI生成
metadata:
  type: feedback
---

用户2026-10-22晚说："修改约束，现在开始可以直接使用codex生成的透明背景素材，但一定要是扁平风格（SVG风格），然后留下备注"。

**Why:** 之前的规矩是"Codex图只作参考，成品不用扩散模型图"（[[nahida-birthday-aigc-policy]]）。正片包装要的小元素很多，自己画来不及，用户放宽了。

**How to apply:**
- 只在正片包装里用；风格必须是扁平平涂、像SVG的那种，不要渲染感、不要纹理质感。
- 要透明底（或者纯色底再抠干净）。
- 每张都要留备注：放一个清单文件，写明文件名、哪次Codex生成的、提示词、用在哪里。正片工程里是 `04_视觉/视觉语言/v2/AI素材备注.md`。
- 印刷物料的规矩没变。
- 相关：[[codex-image-reference-prompting]]、[[nahida-birthday-main-video]]
