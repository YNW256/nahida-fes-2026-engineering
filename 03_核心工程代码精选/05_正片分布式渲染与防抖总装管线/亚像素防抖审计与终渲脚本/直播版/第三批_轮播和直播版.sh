#!/bin/zsh
# 10-27 通宵第三批（用户：「今晚就完全交给你了」「多做备份也是好事，你按需来吧」）：
#   ① 渲轮播正式版（轮播会话的 render_afterlive_final.sh：Remotion 原生 → 转电视范围 → 检查）
#   ② 撤掉 轮播_渲染中.flag，第二批里排着的 4K 包装段开始渲
#   ③ 等 1080 母版和它的无损混音出来 → 先用硬件编码出直播版备份（快），再用 x264 出正式版
set -e
D=<正片工程>/06_总装/直播版
F=<正片工程>/06_总装/终版_1080p60
echo "== ① 轮播正式版  $(date +%T)"
cd <平面工作区>/线下_现场轮播屏/动效 && zsh render_afterlive_final.sh
C="$D/旅叶知微_轮播_1080p60（一轮8分32秒）.mp4"
[ -f "$C" ] || { echo "轮播没出来，停"; exit 1; }
rm -f $D/轮播_渲染中.flag; echo "== ② 已撤标记，4K 可以开  $(date +%T)"
until grep -q "== ⑤" <正片工程>/06_总装/通宵渲染_1027/第二批.log; do sleep 30; done   # 第二批拷完母版混音才打出 ⑤
M=$(ls -t $F/旅叶知微_正片_终版_1027_*_1080p60.mp4 | head -1)
echo "== ③ 直播版：母版 $M  $(date +%T)"
zsh $D/make_live.sh "$M" $D/母版_混音.wav "$C" $D/旅叶知微_轮播_音轨_首轮淡入.wav $D/旅叶知微_轮播_音轨_循环.wav vt
echo "== 硬件编码备份完成  $(date +%T)"
zsh $D/make_live.sh "$M" $D/母版_混音.wav "$C" $D/旅叶知微_轮播_音轨_首轮淡入.wav $D/旅叶知微_轮播_音轨_循环.wav
echo "== 第三批完成  $(date +%T)"
