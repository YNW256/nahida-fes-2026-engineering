# v4 全片镜头表：从 src/data/program.json 的 sequence 按 v4 的镜头类型展开，算时间码，
# 输出 ① 03_节目单与分镜/v4_镜头总表.md（逐镜头表格）② 03_节目单与分镜/v4_镜头总览.jpg（按站排的镜头条，带缩略图）。
# 改了节目顺序或时长，重跑这个脚本就行：python3 scripts/v4_shotlist.py
import json, os, glob
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser('<正片工程>')
P = json.load(open(ROOT + '/05_动效工程/src/data/program.json'))
ITEMS, SEQ = P['items'], P['sequence']
PAGES = ROOT + '/04_视觉/视觉语言/v4/页/'
OUTD = ROOT + '/03_节目单与分镜/'

# v4 的镜头类型：时长（秒）、现状、示意图
TYPES = {
    'OP':   ('开场「梦之星」', 6, '要改', 'v4_title.jpg'),
    'PC':   ('报幕卡', 8, '已有', 'v4_program_wide.jpg'),
    'PC-op': ('报幕卡·开场曲', 8, '小改', 'v4_program_wide.jpg'),
    'PC-lt': ('报幕卡·来信', 8, '新做', None),
    'PC-ch': ('报幕卡·结束曲', 8, '新做', None),
    'RT-same': ('收卡·同站', 2.5, '新做', None),
    'RT-next': ('收卡·换站', 3.4, '已有', 'v4_return_wide.jpg'),
    'RT-go':   ('收卡·启程', 3.4, '要改', 'v4_return_wide.jpg'),
    'RT-home': ('收卡·回须弥', 3.4, '新做', None),
    'ST':   ('站名卡', 7, '已有', 'v4_station_cq.jpg'),
    'GD':   ('引导段', 45, '新做', None),
    'ED':   ('结束卡', 6, '新做', None),
}
CITY = P['stations']

def card_type(i):
    return 'PC-op' if i == 'suyuan' else 'PC-lt' if i.startswith('letters') else 'PC-ch' if i == 'chorus' else 'PC'

shots, t, station = [], 0.0, 0          # station：当前在第几站（0 = 还在须弥）
for k, s in enumerate(SEQ):
    ty = s['type']; nxt = SEQ[k + 1]['type'] if k + 1 < len(SEQ) else None
    if ty == 'notebook':
        continue                         # v4 里"本子翻开"并进了启程收卡
    if ty == 'title':
        row = ('OP', '标题「旅叶知微」→ 推向须弥', None)
    elif ty == 'card':
        it = ITEMS[s['item']]; row = (card_type(s['item']), it['title'], s['item'])
    elif ty == 'item':
        it = ITEMS[s['item']]
        shots.append(dict(code='', kind='body', name=it['title'], item=s['item'], dur=it['duration'], t=t, station=station,
                          status={'done': '已交付', 'wip': '有预览', 'pending': '待交付·估'}[it['status']], form=it['form']))
        t += it['duration']; continue
    elif ty == 'return':
        it = ITEMS[s['item']]
        sub = 'RT-go' if nxt == 'notebook' else 'RT-next' if nxt == 'station' else 'RT-home' if nxt == 'guide' else 'RT-same'
        to = {'RT-go': '须弥 → 重庆', 'RT-next': f'{CITY[station - 1]} → {CITY[station] if station < 5 else ""}', 'RT-home': '黄山 → 须弥',
              'RT-same': f'落在{CITY[station - 1]}'}[sub] if station or sub == 'RT-go' else ''
        row = (sub, f'{it["title"]}（{to}）', s['item'])
    elif ty == 'station':
        station = s['n']; row = ('ST', f'第{s["n"]}站 · {s["city"]}', None)
    elif ty == 'guide':
        row = ('GD', '旅程结束，回到须弥城 → 回互动会场', None)
    elif ty == 'end':
        row = ('ED', '结束卡', None)
    code, name, item = row
    d = TYPES[code][1]
    st_ = TYPES[code][2]
    if code == 'ST' and station > 2: st_ = '换数据'
    shots.append(dict(code=code, kind='pack', name=name, item=item, dur=d, t=t, station=station, status=st_))
    t += d

def tc(x):
    x = int(round(x)); h, m, s = x // 3600, x % 3600 // 60, x % 60
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'

# ── ① 表格 ──
pack = [s for s in shots if s['kind'] == 'pack']
n = 0; lines = ['| # | 时间码 | 镜头 | 内容 | 时长 | 现状 |', '|---|---|---|---|---|---|']
for s in shots:
    if s['kind'] == 'pack':
        n += 1; s['no'] = n
        lines.append(f'| {n} | {tc(s["t"])} | **{TYPES[s["code"]][0]}** | {s["name"]} | {s["dur"]:g} s | {s["status"]} |')
    else:
        lines.append(f'| | {tc(s["t"])} | 〔节目〕 | *{s["name"]}（{s["form"]}）* | {tc(s["dur"])} | {s["status"]} |')
tot_pack = sum(s['dur'] for s in pack)
cnt = {}
for s in pack: cnt[s['code']] = cnt.get(s['code'], 0) + 1
summary = [f'全片约 **{tc(t)}**，包装镜头 **{len(pack)} 个**、合计约 **{tc(tot_pack)}**。', '',
           '| 镜头类型 | 个数 | 每个时长 | 现状 |', '|---|---|---|---|']
for c, (nm, d, st, _) in TYPES.items():
    if c in cnt: summary.append(f'| {nm} | {cnt[c]} | {d:g} s | {st if c != "ST" else "已有（重庆、成都），北京上海黄山换数据"} |')
open(OUTD + 'v4_镜头总表.md', 'w').write('# v4 全片镜头总表（脚本生成，别手改）\n\n由 `05_动效工程/scripts/v4_shotlist.py` 从 `program.json` 生成。节目顺序是暂定的（主线导演的正式节目单还没来），待交付节目的时长是估计。\n\n'
                                    + '\n'.join(summary) + '\n\n' + '\n'.join(lines) + '\n')

# ── ② 总览图：每站一行，镜头按顺序排成小卡（包装带缩略图和类型色，节目是灰卡） ──
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
F = lambda s, b=0: ImageFont.truetype(FONT, s, index=1 if b else 0)
COL = {'OP': (132, 180, 3), 'PC': (88, 184, 152), 'RT': (220, 170, 70), 'ST': (63, 143, 128), 'GD': (140, 120, 210), 'ED': (120, 120, 120)}
TW, TH, G, M = 150, 84, 14, 40
CAP = 70; W = 2400
rows = {}
for s in shots: rows.setdefault(s['station'], []).append(s)
names = {0: '开场 · 须弥', 1: '第 1 站 · 重庆', 2: '第 2 站 · 成都', 3: '第 3 站 · 北京', 4: '第 4 站 · 上海', 5: '第 5 站 · 黄山'}
LABW = 200
# 先算高度
per = (W - M * 2 - LABW) // (TW + G)
H = 170 + sum(((len(r) + per - 1) // per) * (TH + CAP + G) + 30 for r in rows.values()) + 120
img = Image.new('RGB', (W, H), (246, 248, 241)); d = ImageDraw.Draw(img)
d.text((M, 40), 'v4 全片镜头总览（暂定顺序）', font=F(46, 1), fill=(40, 74, 52))
d.text((M, 104), f'全片约 {tc(t)}；包装镜头 {len(pack)} 个、合计约 {tc(tot_pack)}。彩色小卡是我们做的包装镜头（左上角是序号），灰卡是节目本体。角标：已有 / 要改 / 新做', font=F(24), fill=(110, 120, 106))
thumbs = {}
def thumb(path):
    if path not in thumbs:
        im = Image.open(path).convert('RGB'); r = max(TW / im.width, TH / im.height)
        im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1)); x0, y0 = (im.width - TW) // 2, (im.height - TH) // 2
        thumbs[path] = im.crop((x0, y0, x0 + TW, y0 + TH))
    return thumbs[path]
y = 170
for st, r in rows.items():
    d.text((M, y + 20), names[st], font=F(26, 1), fill=(40, 74, 52))
    for i, s in enumerate(r):
        x = M + LABW + (i % per) * (TW + G); yy = y + (i // per) * (TH + CAP + G)
        if s['kind'] == 'pack':
            c = COL[s['code'][:2]]; ex = TYPES[s['code']][3]
            if s['code'] == 'ST': ex = {1: 'v4_station_cq.jpg', 2: 'v4_station_cd.jpg'}.get(s['station'])
            if ex and os.path.exists(PAGES + ex) and s['status'] not in ('新做', '换数据'):
                img.paste(thumb(PAGES + ex), (x, yy))
            else:
                d.rectangle([x, yy, x + TW, yy + TH], fill=tuple(int(v * .35 + 246 * .65) for v in c))
                d.text((x + TW / 2, yy + TH / 2), s['status'], font=F(26, 1), fill=c, anchor='mm')
            d.rectangle([x, yy, x + TW - 1, yy + TH - 1], outline=c, width=4)
            d.rectangle([x, yy, x + 34, yy + 24], fill=c); d.text((x + 17, yy + 12), str(s['no']), font=F(16, 1), fill='white', anchor='mm')
            if s['status'] in ('要改', '小改'):
                d.rectangle([x + TW - 52, yy + TH - 24, x + TW, yy + TH], fill=c); d.text((x + TW - 26, yy + TH - 12), s['status'], font=F(15, 1), fill='white', anchor='mm')
            d.text((x, yy + TH + 6), TYPES[s['code']][0], font=F(17, 1), fill=c)
            nm = s['name'] if s['code'][:2] in ('PC', 'RT') else s['name']
            nm = nm if len(nm) <= 9 else nm[:8] + '…'
            d.text((x, yy + TH + 30), nm, font=F(16), fill=(90, 100, 88))
        else:
            fr = sorted(glob.glob(ROOT + f'/02_资料/代表帧/{s["item"]}/*.jpg'))
            if fr:
                from PIL import ImageStat
                best = max(fr, key=lambda p: ImageStat.Stat(Image.open(p).convert('L').resize((64, 36))).mean[0] if '帧_' not in p else -1)
                im = thumb(best).copy(); im = Image.blend(im, Image.new('RGB', im.size, (246, 248, 241)), .35); img.paste(im, (x, yy))
            else:
                d.rectangle([x, yy, x + TW, yy + TH], fill=(225, 226, 220)); d.text((x + TW / 2, yy + TH / 2), '待交付', font=F(20), fill=(150, 150, 145), anchor='mm')
            d.rectangle([x, yy, x + TW - 1, yy + TH - 1], outline=(190, 192, 186), width=2)
            nm = s['name'] if len(s['name']) <= 9 else s['name'][:8] + '…'
            d.text((x, yy + TH + 6), nm, font=F(17, 1), fill=(120, 124, 118))
            d.text((x, yy + TH + 30), f'{tc(s["dur"])} · {s["status"]}', font=F(15), fill=(150, 152, 146))
    y += ((len(r) + per - 1) // per) * (TH + CAP + G) + 30
    d.line([M, y - 14, W - M, y - 14], fill=(222, 226, 214), width=2)
# 图例
lx = M
for k, nm in [('OP', '开场'), ('PC', '报幕卡'), ('RT', '收卡'), ('ST', '站名卡'), ('GD', '引导'), ('ED', '结束')]:
    d.rectangle([lx, y + 20, lx + 26, y + 46], fill=COL[k]); d.text((lx + 36, y + 20), nm, font=F(22), fill=(90, 100, 88)); lx += 160
img.save(OUTD + 'v4_镜头总览.jpg', quality=90)
print('镜头', len(pack), '全片', tc(t), '包装', tc(tot_pack), cnt)
