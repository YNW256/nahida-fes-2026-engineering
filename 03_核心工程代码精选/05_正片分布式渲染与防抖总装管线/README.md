# 05 · 正片分布式渲染调度、响度总装与亚像素防抖管线

- `分布式渲染与粗剪装配/`：Mac与Windows台式机跨平台局域网分发渲染管线（`dist_render.py`包指纹校验与PSNR对照帧比对、`lan_channel.py`断点续传与双向留言板）、全片自动响度归一（`-14 LUFS`）与动态压限垫乐粗剪装配器（`build_rough.py`）及H.264参数头一致性无损拼接检查（`h264_headers_equal.py`）；
- `亚像素防抖审计与终渲脚本/`：逐帧测量静止元件质心位移、捕获并消除Chromium整像素吸附（Subpixel Snapping）锯齿抖动的扫描工具集（`jscan.py`、`jflag.py`、`jplot.py`、`jcompare.py`）及1080p/4K/直播版/应急垫片终渲脚本；
- `音画对齐与工程探针工具/`：`ffprobe`+`ebur128`批量响度与规格探针（`probe_media.py`）、音画节拍网格对齐（`av_align.py`、`beat_grid.py`）、Freesound CC0音效检索试听与字幕条导出工具；
- `渲染交接工程备忘/`：跨平台可变字体`STAT`表越界修复、局部最小重渲与点阵字体等7篇实战备忘。
