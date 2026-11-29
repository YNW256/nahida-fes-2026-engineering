#!/bin/zsh
# 直播版（10-27）：用户「直播版本需要一个单一完整的视频，包含前面十分钟的预热，以及后面的引导。片尾曲结束之后直接进入轮播视频……可能需要多循环几轮」
#   规格（用户 10-26）：「h264 1920x1080 60fps abr 8mbps aac 48k 320kbps」；引导「保守版，一律保守版」；「建议至少到10点吧」→ 轮播 5 轮（一轮 8 分 31 秒），到约 22:07:33
#   画面：1080 母版（保守版整片）+ 轮播 × 5，用 concat 滤镜各自解码再整条重编（全片今晚已统一电视范围，不会在接缝重建滤镜图）
#   声音：母版的无损混音（总装 mix.wav，拼母版时另存的）+ 轮播首轮带淡入版 + 循环版 × 4，整条编 AAC 48k 320k，不从 192k 的 AAC 再转
#   zsh make_live.sh <1080 母版.mp4> <母版_混音.wav> <轮播.mp4> <轮播_首轮淡入.wav> <轮播_循环.wav> [vt]
#   最后加 vt：用苹果硬件编码器出一份快速备份（约快 3 倍；同样 8 Mbps 它实际只用一半左右、画质低一截，只当备份，正式版用 x264）
set -e
M=$1; MW=$2; C=$3; CW1=$4; CW=$5; N=5
D=<正片工程>/06_总装/直播版
MODE=${6:-x264}
OUT=$D/旅叶知微_直播版_1080p60_8Mbps（$(date +%m%d_%H%M)）.mp4
[ $MODE = vt ] && OUT=$D/旅叶知微_直播版_备份_硬件编码（$(date +%m%d_%H%M)）.mp4
if [ $MODE = vt ]; then VENC=(-c:v h264_videotoolbox -profile:v high -b:v 8M -maxrate 8M -bufsize 16M -g 120); else VENC=(-c:v libx264 -preset fast -b:v 8M -maxrate 8M -bufsize 16M -g 120 -keyint_min 120 -sc_threshold 0); fi
AW=$D/_直播版_声音_${MODE}.wav
for f in $M $MW $C $CW1 $CW; do [ -f "$f" ] || { echo "缺文件：$f"; exit 1; }; done
fr(){ ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets -of csv=p=0 "$1" | tr -d ,; }
NM=$(fr $M); NC=$(fr $C); echo "母版 $NM 帧，轮播一轮 $NC 帧，直播版应为 $((NM + N * NC)) 帧"
# 声音先拼好（无损）
ffmpeg -v error -y -i $MW -i $CW1 -i $CW -i $CW -i $CW -i $CW -filter_complex "[0:a][1:a][2:a][3:a][4:a][5:a]concat=n=6:v=0:a=1,aresample=48000[a]" -map '[a]' -c:a pcm_s24le $AW
# 画面：concat 滤镜（每个输入自己解码），整条 x264 平均 8 Mbps、峰值也压在 8 Mbps，关键帧 2 秒一个（推流友好）
nice -n 5 ffmpeg -v error -y -i $M -i $C -i $C -i $C -i $C -i $C -i $AW -filter_complex \
  "[0:v][1:v][2:v][3:v][4:v][5:v]concat=n=6:v=1:a=0,format=yuv420p[v]" -map '[v]' -map 6:a \
  $VENC -pix_fmt yuv420p -r 60 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart $OUT
rm -f $AW
echo "$OUT"; echo "实际 $(fr $OUT) 帧（应 $((NM + N * NC))）"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,color_range,bit_rate,sample_rate,duration:format=bit_rate,duration -of compact $OUT
