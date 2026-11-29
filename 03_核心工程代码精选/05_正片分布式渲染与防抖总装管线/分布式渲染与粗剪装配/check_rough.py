#!/usr/bin/env python3
"""总装核对：整片时长、音画是否等长、意外黑场、每个接缝前后两帧拼成一张总览图。
用法：python3 scripts/assemble/check_rough.py <整片.mp4> <时间码表.csv>
"""
import csv, re, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont

mp4, table = sys.argv[1], sys.argv[2]
out_dir = os.path.dirname(mp4)
FPS = 30

def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

r = sh(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration,nb_frames', '-of', 'csv=p=0', mp4])
print('流：', r.stdout.strip().replace('\n', ' | '))

rows = list(csv.DictReader(open(table, encoding='utf-8-sig')))
def sec(tc):
    h, m, s = tc.split(':'); s, f = s.split('.')
    return int(h) * 3600 + int(m) * 60 + int(s) + int(f) / FPS

# 黑场（≥0.5 秒）
r = sh(['ffmpeg', '-v', 'info', '-nostats', '-i', mp4, '-vf', 'blackdetect=d=0.5:pix_th=0.08', '-an', '-f', 'null', '-'])
blacks = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r.stderr)
print(f'黑场 {len(blacks)} 处')
for a, b in blacks:
    a, b = float(a), float(b)
    hit = [x['内容'] for x in rows if sec(x['开始']) <= a < sec(x['结束'])]
    print(f'  {a:8.2f}–{b:8.2f}s  在「{hit[0] if hit else "?"}」')

# 接缝：前一段最后一帧 | 后一段第一帧
tiles = []
for a, b in zip(rows, rows[1:]):
    t = sec(b['开始'])
    pair = []
    for tt in (t - 1 / FPS, t):
        p = f'/tmp/_seam_{len(tiles)}_{len(pair)}.png'
        sh(['ffmpeg', '-v', 'error', '-y', '-ss', f'{tt:.4f}', '-i', mp4, '-frames:v', '1', '-vf', 'scale=320:180', p])
        pair.append(p)
    tiles.append((f'{a["段"]}→{b["段"]} {a["内容"]} → {b["内容"]}', pair))
font = ImageFont.truetype(os.path.join(os.path.dirname(__file__), '../../public/fonts/FangYuan-VF.ttf'), 14)
cols = 3
cw, chh = 650, 210
sheet = Image.new('RGB', (cols * cw, ((len(tiles) + cols - 1) // cols) * chh), (30, 30, 30))
d = ImageDraw.Draw(sheet)
for k, (name, pair) in enumerate(tiles):
    x, y = (k % cols) * cw, (k // cols) * chh
    for j, p in enumerate(pair):
        try:
            sheet.paste(Image.open(p), (x + 4 + j * 324, y + 26))
            os.remove(p)
        except FileNotFoundError:
            pass
    d.text((x + 6, y + 6), name[:44], font=font, fill=(240, 240, 220))
sheet.save(f'{out_dir}/接缝总览.jpg', quality=82)
print(f'接缝总览：{out_dir}/接缝总览.jpg（{len(tiles)} 个接缝）')
