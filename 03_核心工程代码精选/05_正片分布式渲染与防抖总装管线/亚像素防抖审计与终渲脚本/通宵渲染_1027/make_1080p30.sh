#!/bin/zsh
# 1080p30（用户：「这个确实可能需要，但低优先级」）：通用版和《叶幕降临》从 1080p60 直接隔帧转 30 帧，声音原样拷贝。最低优先级，不和轮播抢
set -e
J=<正片主目录>/30_交付
mk(){ nice -n 19 ffmpeg -v error -y -i "$1" -vf fps=30 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -g 60 -threads 4 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a copy -movflags +faststart "$2.part.mp4" && mv "$2.part.mp4" "$2"
  echo "$2  $(ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets,r_frame_rate -of csv=p=0 "$2")"; }
mk "$J/发布用/旅叶知微_正片_通用版_1080p60（1027_0045）.mp4" "$J/发布用/旅叶知微_正片_通用版_1080p30（1027_0045）.mp4"
mk "$J/叶幕降临_开场前_1080p60_定稿.mp4" "$J/叶幕降临_开场前_1080p30_定稿.mp4"
echo "完成 $(date +%T)"
