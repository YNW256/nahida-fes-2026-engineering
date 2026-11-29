---
name: vendor-zip-gbk-jpeg
description: 给国内印刷厂商发文件：zip里中文文件名按GBK写（macOS自带压缩会乱码）、图给JPEG（手环厂商说PNG打不开）；做法和核对方法
metadata:
  type: feedback
---

2026-10-16手环厂商（1688上的"手环阿明"）反馈：用户用macOS自带压缩发的包，解压后文件名全是乱码；"就是png打不开""我时间要JPGE的"。用户让我重新打包，"注意兼容性哦"。

**Why:** macOS自带压缩写UTF-8文件名但不打UTF-8标记，中文Windows的解压工具按GBK读，就乱码。小印刷厂多用中文Windows和只认JPG的排版 / 打印软件。

**How to apply:**
- 给国内厂商的包：zip里文件名按GBK写、不打0x800标记，另加Info-ZIP Unicode Path字段（0x7075）；Python写法见 `纳西妲生日会稿件/手环/pack_vendor.py` 的 `GBKInfo` 和 `pack()`。这样中文Windows各种工具都对；代价是Mac上双击会乱码，要提前告诉用户。
- 图默认给JPEG：基线（不渐进）、4:4:4、质量95、标dpi、嵌ICC；CMYK和RGB各一份，内容相同。
- **不按大小拆包**：交付默认打成一个包，没有30 MiB上限（见文末10-19、10-22两条）。
- 核对：Python `ZipFile(..., metadata_encoding='gbk')` 读回名字；`bsdtar -tf` 看Unicode名；JPG用段结构判断SOF0（别在整段字节里搜FFC2，ICC数据里会碰巧有）；CMYK版用 `sips` 转回sRGB和原稿比。
- 之前 `会场物料_新厂商_整理_20261012/_整理脚本.py pack` 打的是UTF-8标记的包，新版工具能读，老工具可能乱码；那批厂商没反馈过问题，没改。相关：[[nahida-venue-vendor-batch]]。

- 2026-10-19用户："不用在意30MB限制哦，打成一个包就好"——交付包默认打成一个（两种色彩、有无出血都放进去），不按30 MiB拆；我之前按"手机转发上限"拆过北京套图和电视包边。注意SendUserFile发超过30 MiB的文件到不了他手机端，只在桌面app里可见，要告诉他。大幅面件出血默认给3 cm（"3mm太少了吧，3cm还差不多？"）。
- 2026-10-22用户又说了一次："「包超过30 MiB就拆开，方便手机转发」的约束直接删掉吧"。起因是我在四场一图流的回复里又提了这条。以后不再提它，也不再按它拆包（10.27第一版、北京、杭州的pack_sets.py里还留着按30 MiB拆的代码，那是旧交付的写法，不要照搬）。
