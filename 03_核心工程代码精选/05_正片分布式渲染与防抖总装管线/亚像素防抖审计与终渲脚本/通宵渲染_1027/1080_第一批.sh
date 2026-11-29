#!/bin/zsh
# 10-27 通宵第一批（1080 渲染）：用户 10-26 夜「梳理好渲染要求、拼接要求，然后彻夜渲染」，全部在 Mac 上跑、先 1080 后 4K。
#   ① 包装段 15 段：7 张收卡（补字校正）、上海成都黄山站名卡（人员名单、白底）、两段换站（引用站名卡）、片尾（顿挫走纸、第 5 版名单）、结束卡、保守版结尾
#   ② 投稿版结尾 E1-Ending-Upload（用户：「投稿版花车这样可以」）
#   ③ 叶幕降临：按 238 人定稿名单重出第 8～10 段并拼整场（拼的时候转成电视范围）
set -e
cd <正片工程>/05_动效工程
echo "== ① 包装段 15 段  $(date +%T)"
python3 scripts/assemble/render_full_1080.py --refresh-comps --only-render \
  --only=W5-item-hongshi,W5-item-huashenyinyou,W5-item-huayushu,W5-item-xukong,W5-item-yiqiannian,W5-item-zuikeai,W5-pend-doudou,X16-Sta-15-Shanghai,X16-Sta-21-Chengdu,X16-Sta-26-Huangshan,H1-Hop-09-Rail,H3-Hop-20-Coach,C5-Credits,C6-End,E1-Ending-NoCTA
echo "== ② 投稿版结尾  $(date +%T)"
nice -n 10 node node_modules/@remotion/cli/remotion-cli.js render out/v3x/full1080/bundle/ending E1-Ending-Upload out/v3x/full1080/pkg/E1-Ending-Upload.mp4 \
  --concurrency=4 --muted --crf=18 --gl=angle --log=error
echo "== ③ 叶幕降临  $(date +%T)"
python3 scripts/preshow/rebuild_preshow.py
echo "== 第一批完成  $(date +%T)"
