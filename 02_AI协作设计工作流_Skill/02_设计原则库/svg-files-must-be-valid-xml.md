---
name: svg-files-must-be-valid-xml
description: 交付 .svg文件前要按XML解析一遍；含妲猫猫（Affinity导出的图形）的SVG曾因没声明xmlns:affinity全是坏的，用户看到的是"缩略图坏了"
metadata:
  type: feedback
---

2026-10-09我把成果整理进素材库后，用户说："目前缩略图似乎还是坏的，请再修复一下"。查出来是 `杯套（矢量）.svg` 不是合法XML：妲猫猫的图形（`信封信纸/素材/图形.json`，取自用户的Affinity导出）带 `affinity:id` 属性，我的脚本写 .svg文件时根节点没声明 `xmlns:affinity`。浏览器、访达、Affinity都打不开这种文件；但渲染PNG时SVG是嵌在HTML里的，HTML解析器不挑，所以每次"放大检查"都看不出来。同样的毛病在工作区里有31个文件（几条线都有），素材整理分支之前修过一次妲猫猫差分SVG，就是同一个原因——所以用户说"还是"。

**Why:** 我的检查全是看渲染出来的PNG，从没验证过交出去的 .svg文件本身能不能打开。用户拿SVG是要放进Affinity用的，打不开等于没交。

**How to apply:**
- 任何写到磁盘、会交给用户的 .svg：写完用 `xml.etree.ElementTree.parse` 解析一遍，再在浏览器里当 `<img>` 加载一次（或看素材浏览网站里有没有缩略图）。PNG好不代表SVG好。
- 根上的修复已做：`工具/kit.py` 的 `svg_doc` 会自动声明affinity / serif命名空间；自己拼 `<svg …>` 根节点的脚本要照做（`xmlns:affinity="https://www.affinity.studio/"`）。已有坏文件用 `工具/fix_svg_xmlns.py <文件夹>` 修（`--check` 只列）。
- 用户说"缩略图坏了"时，先把范围查全再动手：缓存图是否都在且能解码、全部SVG是否合法、页面从硬盘直接打开（file://）是否正常。逐页用脚本查图时注意加载竞态，标成坏的要单独复查一次再下结论。
相关：[[affinity-mcp-access]]、[[nahida-agent-project-folder]]、[[nahida-birthday-handbook-and-site]]
