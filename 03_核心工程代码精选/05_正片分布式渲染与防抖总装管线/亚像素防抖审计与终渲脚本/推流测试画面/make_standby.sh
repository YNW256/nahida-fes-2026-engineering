#!/bin/zsh
# 推流测试画面（开播前垫片）成品：渲一圈 60 秒 → 转成电视范围（和正片统一）→ 拷贝拼 20 圈（20 分钟）→ 配声音（候车配乐 + 每 15 秒一声叮咚，和画面右下的同步灯同一帧）
#   zsh make_standby.sh            全部做
#   zsh make_standby.sh nolender   跳过渲染，用已有的一圈重做后面
set -e
ENG=<正片工程>/05_动效工程
D=<正片工程>/06_总装/推流测试画面
S=<Agent临时工作区>/project-workspace/<session-id>/scratchpad
B=$S/bundle_standby
N=20                                  # 圈数：20 圈 = 20 分钟，导播可以在推流软件里再循环
BED="$1"
cd $ENG
if [ "$2" != norender ]; then
  nice -n 10 npx remotion render $B S0-Standby $D/_一圈_原始.mp4 --concurrency=3 --muted --crf=16 --log=error
fi
# 电视范围、bt709 标记（写法和总装 build_rough 一样）
nice -n 10 ffmpeg -v error -y -i $D/_一圈_原始.mp4 -vf "scale=out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 60 -g 120 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -an $D/_一圈.mp4
for i in $(seq $N); do echo "file '_一圈.mp4'"; done > $D/_圈.txt
ffmpeg -v error -y -f concat -safe 0 -i $D/_圈.txt -c copy $D/_画面.mp4
T=$((N * 60))
# 叮咚：一声 + 静音补到 15 秒，循环；配乐：候车用的原创曲压低（-24 LUFS 左右）循环铺满
ffmpeg -v error -y -i $ENG/public/v3x/sfx/door_chime_01.wav -af "aresample=48000,aformat=channel_layouts=stereo,volume=-6dB,apad=whole_dur=15" -t 15 $D/_叮咚15秒.wav
ffmpeg -v error -y -stream_loop -1 -i $D/_叮咚15秒.wav -stream_loop -1 -i "$BED" -filter_complex \
  "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-24:TP=-3:LRA=11,aresample=48000[bed];[0:a][bed]amix=inputs=2:duration=longest:normalize=0,atrim=0:$T,afade=t=in:d=2[a]" \
  -map '[a]' -c:a pcm_s16le -t $T $D/_声音.wav
ffmpeg -v error -y -i $D/_画面.mp4 -i $D/_声音.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -shortest -movflags +faststart "$D/推流测试画面_1080p60_${N}分钟.mp4"
rm -f $D/_圈.txt $D/_画面.mp4 $D/_叮咚15秒.wav $D/_声音.wav
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,color_range,duration -of compact "$D/推流测试画面_1080p60_${N}分钟.mp4"
