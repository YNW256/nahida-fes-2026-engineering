---
name: local-toolchain-gotchas
description: 本机ffmpeg / zsh的坑（含ffmpeg 9按输出色彩标签自动换算、要先setparams）：没有 -vsync和drawtext、拼审片视频要用concat滤镜重置时间戳、zsh不拆变量里的命令（后台渲染整串白跑）
metadata:
  node_type: memory
  type: reference
  modified: 2026-10-23T14:47:10.138Z
---

10-23做正片审片接法视频（屏与导视第三阶段，[[nahida-v3-extension-sideline]]）时踩到的，都会让命令直接失败或出错片：

- **ffmpeg没有 `-vsync`**：抽帧拼图用 `-fps_mode vfr`。也没有drawtext滤镜（[[nahida-human-is-cat-animation]] 也记过），要带字的占位帧就用Remotion画，或拿纯色 `-f lavfi -i color=c=0x...:s=960x540:r=60:d=0.5` 顶上。
- **拼审片视频别用concat分离器（`-f concat`）**：用 `-sseof` 截出来的片段带着原片的时间戳，拼出来10秒变62秒。用concat滤镜，每段先 `setpts=PTS-STARTPTS`：
  `-filter_complex "[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]" -map "[v]"`
- **zsh不拆变量里的命令**：`R="nice -n 10 npx remotion render ..."; $R id out.mp4` 会报 "no such file or directory"，后台整串渲染一开始就失败。要复用前缀就写成函数：`r() { nice -n 10 npx remotion render src/... "$@" --scale=0.5 --concurrency=2; }`。
- zsh下通配符没匹配到文件会中断 `&&` 链。

**How to apply:** 写一长串后台渲染加拼接之前，先对照这几条检查；拼完用 `ffprobe -show_entries format=duration` 核对时长。
- ffmpeg两遍编码：两遍的 `-passlogfile` 必须同名（10-24写成 `sy2pass_$pass`，第二遍找不到统计文件 → libx264 "can't open stats file"、error -22、输出0字节）。
- 本机没有 `timeout` 命令（zsh: command not found），长Python用Bash工具的timeout参数或放后台。
- **Remotion出很多静帧别每张都起一次 `remotion still`，也别反复 `remotion bundle`**：正片工程public/ 有310 MB，每次打包都整份拷一遍。10-25下午我在临时目录攒了约20个打包目录，把磁盘写满（ENOSPC），所有会话都卡住。做法：写个node脚本，用 `@remotion/bundler` 只打一次包，再开一个浏览器连着 `renderStill`；整段渲染直接把这个包目录当入口传给 `remotion render`；用完删掉包目录。
- 临时目录（scratchpad）会被清掉，生成数据的脚本（比如字形取样）别只放在那里。

**整片叠图重编的坑（10-26抖音合作版，白跑三遍）**：正片成片里Remotion出的段是全范围（yuvj420p/pc），外部节目是电视范围，拼在一个MP4里来回切。ffmpeg解到切换点会**重建滤镜图**：外部 `-i 图.png` 叠的图重建后就没了，`-loop 1` 的图会让时间戳错乱（-r 60补出几十万复制帧），画面和声音放同一个滤镜图里concat还会卡死。30秒小样碰不到切换点，测不出来。做法：底片加 `-reinit_filter 0`，先 `scale=out_color_matrix=bt709:out_range=tv` 逐帧统一范围再叠；画面和声音分开做，最后 `-c copy` 合并；试跑要跨过一个切换点（如590–620秒）。拼接前比编码头用 `scripts/assemble/h264_headers_equal.py`（比SPS/PPS原始字节；trace_headers在 -v error下什么都不打印，比了等于没比）。
- 10-27：`npx remotion render/still <入口.ts>` 每次都会把整个public拷进 `$TMPDIR/remotion-webpack-bundle-*`（每个约1.2 GB），渲完不删，攒到过54 GB。
  - 渲正式版用打好的包（out/v3x/full1080/bundle/<入口>）。
  - 隔一阵清掉一小时以前的：`find "$TMPDIR" -maxdepth 1 -name "remotion-*" -mmin +60 -exec rm -rf {} +`。
- 10-27：工程package.json是 "type": "module"，esbuild打出来给node跑的临时文件要用 .cjs后缀，用 .js会报require is not defined。
- 10-27：zsh里 `$T[fl]` 会被当成数组下标（ffmpeg滤镜写 `atrim=0:$T[fl]` 时标签被吃掉，报「wav muxer does not support more than one stream」）。滤镜标签前的变量一律写 `${T}`。另外本机ffmpeg 9没有 `-vsync`，要用 `-fps_mode passthrough`。
- 10-27分卷压缩：
  - 系统自带的zip（Info-ZIP 3.0）有两个问题：不给中文名标UTF-8，Windows上会乱码；`zip -s 0` 把分卷合回去会把数据弄坏，CRC对不上，所以没法用它自己验证。
  - 本机没有7z / rar。
  - 改用 `旅叶知微_正片/_工具/分卷打包.py`：Python写只存不压的zip，UTF-8，自动Zip64，写的时候切成 `.zip.001/.002…`。
  - 验证两步：用bsdtar把各卷接起来流式解出比MD5；按中央目录做CRC校验。10 GB一个大约1.5分钟。
- 10-31（叶间来信进度条）：**ffmpeg 9输出标 `-colorspace/-color_trc bt709` 时，输入标签不一样就会自动换算一遍**。叶间来信成片标的是「矩阵未知 + sRGB曲线（iec61966-2-1）」，叠完整片Y偏 -1.5、V偏 -1.0，肉眼几乎看不出，量才发现。做法：输入一解码就 `setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv`，叠的图也接同一个setparams，各路标签一致就只叠不换算。出完拿同帧和原片比Y/U/V平均偏差（应接近0）。另外PIL的 `Image.blend` 向下取整，压暗系数接近1时也比原片暗约1级，和原片接缝的帧用numpy四舍五入。
