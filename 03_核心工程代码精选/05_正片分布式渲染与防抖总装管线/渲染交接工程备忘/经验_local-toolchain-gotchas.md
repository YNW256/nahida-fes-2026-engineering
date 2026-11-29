---
name: local-toolchain-gotchas
description: 本机 ffmpeg / zsh 的坑：没有 -vsync 和 drawtext、拼审片视频要用 concat 滤镜重置时间戳、zsh 不拆变量里的命令（后台渲染整串白跑）
metadata:
  node_type: memory
  type: reference
  modified: 2026-10-23T14:47:10.138Z
---

10-23 做正片审片接法视频（屏与导视第三阶段，[[nahida-v3-extension-sideline]]）时踩到的，都会让命令直接失败或出错片：

- **ffmpeg 没有 `-vsync`**：抽帧拼图用 `-fps_mode vfr`。也没有 drawtext 滤镜（[[nahida-human-is-cat-animation]] 也记过），要带字的占位帧就用 Remotion 画，或拿纯色 `-f lavfi -i color=c=0x...:s=960x540:r=60:d=0.5` 顶上。
- **拼审片视频别用 concat 分离器（`-f concat`）**：用 `-sseof` 截出来的片段带着原片的时间戳，拼出来 10 秒变 62 秒。用 concat 滤镜，每段先 `setpts=PTS-STARTPTS`：
  `-filter_complex "[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]" -map "[v]"`
- **zsh 不拆变量里的命令**：`R="nice -n 10 npx remotion render ..."; $R id out.mp4` 会报 "no such file or directory"，后台整串渲染一开始就失败。要复用前缀就写成函数：`r() { nice -n 10 npx remotion render src/... "$@" --scale=0.5 --concurrency=2; }`。
- zsh 下通配符没匹配到文件会中断 `&&` 链。

**How to apply:** 写一长串后台渲染加拼接之前，先对照这几条检查；拼完用 `ffprobe -show_entries format=duration` 核对时长。
- ffmpeg 两遍编码：两遍的 `-passlogfile` 必须同名（10-24 写成 `sy2pass_$pass`，第二遍找不到统计文件 → libx264 "can't open stats file"、error -22、输出 0 字节）。
- 本机没有 `timeout` 命令（zsh: command not found），长 Python 用 Bash 工具的 timeout 参数或放后台。
- **Remotion 出很多静帧别每张都起一次 `remotion still`，也别反复 `remotion bundle`**：正片工程 public/ 有 310 MB，每次打包都整份拷一遍。10-25 下午我在临时目录攒了约 20 个打包目录，把磁盘写满（ENOSPC），所有会话都卡住。做法：写个 node 脚本，用 `@remotion/bundler` 只打一次包，再开一个浏览器连着 `renderStill`；整段渲染直接把这个包目录当入口传给 `remotion render`；用完删掉包目录。
- 临时目录（scratchpad）会被清掉，生成数据的脚本（比如字形取样）别只放在那里。
