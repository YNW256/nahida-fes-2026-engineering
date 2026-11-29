#!/bin/zsh
# 应急垫片（翻牌墙「画面调整中」）成品：渲一圈 60 秒 → 电视范围 → 拷贝拼 10 圈（10 分钟）→ 配声音
#   声音：翻牌声（一圈无缝，见 slate_sound.py）+ 车站底（开场前那条 61 秒无缝循环）+ 候车配乐《遐风碧絮》压低（整个文件头尾各淡 2 秒）
#   zsh make_slate.sh            全部做
#   zsh make_slate.sh norender   跳过渲染，用已有的一圈重做后面
set -e
ENG=<正片工程>/05_动效工程
D=<正片工程>/06_总装/应急垫片
S=<Agent临时工作区>/project-workspace/<session-id>/scratchpad
B=$S/bundle_standby
N=10
BED="$ENG/../02_资料/原始素材/BGM/遐风碧絮 Breeze of Fabled Wisps - 原创配乐作者（2026生日会原创）.wav"
AMB=$ENG/out/preshow/sound/车站底_W01_无缝循环.wav
OUTF="<正片主目录>/30_交付/直播用/应急垫片_画面调整中_1080p60_10分钟.mp4"
cd $ENG
if [ "$1" != norender ]; then
  nice -n 10 npx remotion render $B S1-Slate $D/_一圈_原始.mp4 --concurrency=3 --muted --crf=16 --log=error
fi
nice -n 10 ffmpeg -v error -y -i $D/_一圈_原始.mp4 -vf "scale=out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 60 -g 120 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -an $D/_一圈.mp4
for i in $(seq $N); do echo "file '_一圈.mp4'"; done > $D/_圈.txt
ffmpeg -v error -y -f concat -safe 0 -i $D/_圈.txt -c copy $D/_画面.mp4
# 翻牌声事件表 → 一圈翻牌声
npx esbuild src/v3x/standby/slate_sfx_events.ts --bundle --platform=node --outfile=$S/slate_events.cjs --log-level=error
node $S/slate_events.cjs
nice -n 10 python3 $D/slate_sound.py $ENG/out/standby/slate_events.json $D/_翻牌一圈.wav
T=$((N * 60))
# 注意：zsh 里 $T[xx] 会被当成数组下标，滤镜标签前面的变量一律写成 ${T}
# 翻牌声 10 圈 + 车站底循环（-20 LU 上下，和开场前一样垫在底下）+ 配乐压低；整体 -20 LUFS、真峰值 -2
ffmpeg -v error -y -stream_loop -1 -i $D/_翻牌一圈.wav -stream_loop -1 -i $AMB -stream_loop -1 -i "$BED" -filter_complex \
  "[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:${T}[fl];\
   [1:a]aresample=48000,aformat=channel_layouts=stereo,volume=-8dB,atrim=0:${T}[amb];\
   [2:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-27:TP=-6:LRA=11,aresample=48000,atrim=0:${T},afade=t=in:d=2,afade=t=out:st=$((T - 2)):d=2[bed];\
   [fl][amb][bed]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-20:TP=-2:LRA=11,aresample=48000[a]" \
  -map '[a]' -c:a pcm_s16le -t $T $D/_声音.wav
ffmpeg -v error -y -i $D/_画面.mp4 -i $D/_声音.wav -map 0:v -map 1:a -c:v copy -c:a aac_at -b:a 320k -ar 48000 -shortest -movflags +faststart "$OUTF"
rm -f $D/_圈.txt $D/_画面.mp4 $D/_声音.wav
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,color_range,bit_rate,duration -of compact "$OUTF"
