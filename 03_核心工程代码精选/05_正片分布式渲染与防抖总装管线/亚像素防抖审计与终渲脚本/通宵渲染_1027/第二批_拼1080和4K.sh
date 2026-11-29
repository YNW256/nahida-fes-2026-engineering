#!/bin/zsh
# 10-27 通宵第二批：等第一批（1080 渲染）跑完，按用户定的顺序「先 1080 全部做完，再 4K」：
#   ④ 1080 母版（保守版整片：开场前 → 正片 → 保守版结尾 → 片尾），留一份无损混音给直播版
#   ⑤ 1080 平台通用版（从嘉宾口播开始、投稿版结尾、完整片尾）
#   ⑥ 两版只读核对（换新成片.py check，报告和抽帧在成片旁边的 _换版核对_<时分>/）
#   ⑦ 4K 包装段补渲（render_4k_mac.py：4K 没有或比 1080 旧的）
#   ⑧ 4K 通用版   ⑨ 4K 母版（硬盘剩 30 GB 以上才做，不够就跳过，模块都在，之后随时能拼）
# 直播版要等轮播定稿，不在这里。拼接前总装会自动核对编码头和色彩范围，对不上会停下。
set -e
ENG=<正片工程>/05_动效工程
L=<正片工程>/06_总装/通宵渲染_1027
T=<正片主目录>/_工具/换新成片.py
cd $ENG
while pgrep -f "1080_第一批.sh" >/dev/null; do sleep 30; done
grep -q "第一批完成" $L/1080_第一批.log || { echo "第一批没有跑完（看 1080_第一批.log），第二批不开始"; exit 1; }
F=<正片工程>/06_总装/终版_1080p60
echo "== ④ 1080 母版  $(date +%T)"
python3 scripts/assemble/build_rough.py --v2 --hd --final
mkdir -p ../06_总装/直播版 && cp out/v3x/full1080/work/mix.wav ../06_总装/直播版/母版_混音.wav
M=$(ls -t $F/旅叶知微_正片_终版_1027_*_1080p60.mp4 | head -1)
echo "== ⑤ 1080 通用版  $(date +%T)"
python3 scripts/assemble/build_rough.py --v2 --hd --final --no-preshow --swap 60=E1-Ending-Upload --tag 通用版
U=$(ls -t $F/旅叶知微_正片_终版_通用版_*_1080p60.mp4 | head -1)
echo "== ⑥ 核对  $(date +%T)"
python3 $T check $M --expect W5-item-hongshi,W5-item-huashenyinyou,W5-item-huayushu,W5-item-xukong,W5-item-yiqiannian,W5-item-zuikeai,W5-pend-doudou,X16-Sta-15-Shanghai,X16-Sta-21-Chengdu,X16-Sta-26-Huangshan,C5-Credits,C6-End,E1-Ending-NoCTA,preshow_1080p60.mp4 || true
python3 $T check $U || true
echo "== ⑦ 4K 包装段  $(date +%T)"
python3 scripts/assemble/render_4k_mac.py
echo "== ⑧ 4K 通用版  $(date +%T)"
python3 scripts/assemble/build_rough.py --v2 --uhd --final --no-preshow --swap 60=E1-Ending-Upload --tag 通用版
FREE=$(df -g <本地桌面> | tail -1 | awk '{print $4}')
if [ "$FREE" -ge 30 ]; then
  echo "== ⑨ 4K 母版  $(date +%T)"
  python3 scripts/assemble/build_rough.py --v2 --uhd --final
else
  echo "== ⑨ 4K 母版：硬盘只剩 ${FREE} GB，跳过"
fi
echo "== 第二批完成  $(date +%T)"
