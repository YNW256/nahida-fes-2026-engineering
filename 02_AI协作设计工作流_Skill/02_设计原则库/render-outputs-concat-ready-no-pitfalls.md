---
name: render-outputs-concat-ready-no-pitfalls
description: 正片出片原则（用户10-26夜）：「以后尽可能不要再踩坑」「尽量渲染出来的东西能直接拼接」；全片统一电视范围、拼前自动核对编码头已做；Remotion直出直接拼还差一个色度位置标记
metadata:
  node_type: memory
  type: feedback
  modified: 2026-10-26T14:58:52.262Z
---

用户10-26夜说了三句：
- 「色彩范围这次一起统一成电视范围」
- 「原则就是以后尽可能不要再踩坑，可以实现吗」
- 「尽量渲染出来的东西能直接拼接？这样可以节省转码之类的？」

**Why：** 当晚之前的坑都出在拼接上：
- 抖音版叠角标：全范围、电视范围两种段混在一起，在605.5秒重建滤镜图，角标丢了。
- 编码头：尾段少SAR，SPS对不上；trace_headers在 -v error下比了等于没比。
- 机器差异：开场前源片是全范围，台式机那版ffmpeg默认帮它转成了电视范围，Mac的ffmpeg 9不转。
用户要的是靠机制兜住，不是靠细心。

**How to apply：**
- `build_rough.py` 已改（10-26夜）：
  - 所有中间文件转成电视范围：fit里加 `out_range=tv` 和 `accurate_rnd+full_chroma_int`（不加会整体偏暗约1级），ENC加 `-color_range tv`。
  - 签名里只有全范围的源多一个 `to_tv` 标记，电视范围的节目中间文件照旧复用。
  - 拼接前 `check_concat` 逐个核对yuv420p、电视范围、SPS/PPS一字不差，不一致就停下并报出是哪段。
  - 包装段如果渲出来就和ENC编码头一样，只拷贝画面流，不转码。
- 改总装、出新版本、叠东西之前，先想「拼接处会不会变」：用 `h264_headers_equal.py` 比编码头；色彩范围看ffprobe的color_range。
- **直接拼接还差一步（演出后再做）：**
  - Remotion加 `--color-space=bt709 --crf=20 --x264-preset=veryfast` 直出，颜色和旧包装段的偏差约0.1级。
  - 编码头差在两处：①色彩原色和传输特性标的是1（我们的中间文件是2「未指定」，-color_primaries没生效）；②多了色度位置信息。
  - `h264_metadata=colour_primaries=2:transfer_characteristics=2` 能改掉 ①，②的「有无」去不掉。
  - 要在remotion.config.ts里用overrideFfmpegCommand，把zscale换成swscale（`scale=out_color_matrix=bt709:out_range=tv`）再试；或者整体改ENC去对齐Remotion，但那样节目要全部重转一次。
  - 改完用direct_ok核对，再实拼一次、完整解码看接缝。
- 测试材料：scratchpad/range_test/。相关：[[freeze-assembly-code-during-final-render]]、[[local-toolchain-gotchas]]、[[nahida-final-render-dual-machine]]
- **10-27 00:39拼前核对第一次拦下22段**：x264会把源片的颜色标签（原色、传输特性）照抄进SPS，`-color_primaries/-color_trc` 压不住。
  - Remotion包装段是「未指定」，节目段有bt709也有sRGB。这些标签不影响解码。
  - 改法：比之前先用 `h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1` 统一（h264_headers_equal.NORM）。统一后90个中间文件一字不差，全范围标记照样要相同。
  - 总装最后拼接时同一个过滤器把整片标签写成bt709，不重编。
