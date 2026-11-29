#!/usr/bin/env python3
"""抖音合作版的新增尾段：黑底共创名单（两屏）→ 官方横版落版（方式三）。

10-26 用户要做「抖音合作版」：字幕已修好的保守版整片后面，加组委会给的 35 人抖音名单，再接官方 6 秒落版。
名单照原表顺序、原始字形（数据来自 Codex 逐行核对的 JSON），不改名、不补人。

  python3 scripts/assemble/make_douyin_tail.py stills   # 只出两屏名单静帧（先看名单有没有漏字错字）
  python3 scripts/assemble/make_douyin_tail.py tail     # 编码尾段（名单 + 落版，1080p60，和成片同一套 ENC）
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))          # 05_动效工程
PROJ = os.path.dirname(ROOT)
SRC = '<Codex文档工作区>/2026-10-25/qin/work/抖音合作片尾_20261026'
LIST = f'{SRC}/名单_逐行核对.json'
OUTRO = f'{SRC}/【方式三-横版-2K】活动视频落版.mp4'
OUT = f'{PROJ}/06_总装/抖音合作版'
W, H, FPS = 1920, 1080, 60

FONT = f'{ROOT}/public/fonts/FangYuan-VF.ttf'
FALLBACK = f'{ROOT}/public/fonts/FangYuanFallback-Main.ttf'    # の 玹 藴 这几个方圆体没有
EMOJI = '/System/Library/Fonts/Apple Color Emoji.ttc'           # 单品作者C💤
CREAM, SOFT, DIM = (247, 252, 232), (201, 222, 147), (140, 160, 110)

_cmap = {p: TTFont(p).getBestCmap() for p in (FONT, FALLBACK)}
_fonts = {}

def font(path, size):
    if (path, size) not in _fonts:
        f = ImageFont.truetype(path, size)
        if path == FONT:
            f.set_variation_by_axes([700, 100])   # 方圆体 Bold Round
        _fonts[path, size] = f
    return _fonts[path, size]

def runs(text):
    """按字切成「同一种字体」的几段：方圆体 → 方圆补字 → emoji"""
    out = []
    for ch in text:
        k = FONT if ord(ch) in _cmap[FONT] else FALLBACK if ord(ch) in _cmap[FALLBACK] else EMOJI
        if out and out[-1][0] == k:
            out[-1][1] += ch
        else:
            out.append([k, ch])
    return out

def measure(text, size):
    return sum(size * 1.05 * len(t) if k == EMOJI else font(k, size).getlength(t) for k, t in runs(text))

def draw_text(img, cx, cy, text, size, color):
    """水平居中写一行，cy 是这行的竖直中心"""
    d = ImageDraw.Draw(img)
    x = cx - measure(text, size) / 2
    for k, t in runs(text):
        if k == EMOJI:
            for ch in t:
                e = Image.new('RGBA', (200, 200))
                ImageDraw.Draw(e).text((0, 0), ch, font=ImageFont.truetype(EMOJI, 160), embedded_color=True)
                e = e.crop(e.getbbox()).resize((round(size * 0.95), round(size * 0.95)), Image.LANCZOS)
                img.paste(e, (round(x + size * 0.05), round(cy - e.height / 2)), e)
                x += size * 1.05
        else:
            d.text((x, cy), t, font=font(k, size), fill=color, anchor='lm')
            x += font(k, size).getlength(t)

def spaced(text, gap=' '):
    return gap.join(text)

def douyin(i):
    return f'抖音号 {i}'   # 10-26 用户：「抖音名单必须带抖音号」——照原表原样（含末尾的点、大小写）

def grid(img, people, top, cols=3, colw=560, rowh=90, size=40):
    """名字一行、抖音号一行（小一号、暗一点）；按列从上往下排，保持原表顺序"""
    rows = (len(people) + cols - 1) // cols
    for j, (n, i) in enumerate(people):
        c, r = j // rows, j % rows
        x = W / 2 + (c - (cols - 1) / 2) * colw
        draw_text(img, x, top + r * rowh, n, size, CREAM)
        draw_text(img, x, top + r * rowh + 36, douyin(i), 21, DIM)

def screens():
    L = json.load(open(LIST, encoding='utf-8'))
    head = [(x['name'], x['douyin_id']) for x in L if x['role'] == '发起者']
    sup = [(x['name'], x['douyin_id']) for x in L if x['role'] == '创作支持']
    assert len(L) == 35 and [h[0] for h in head] == ['纳西妲相关收集站'] and len(sup) == 34, '名单条数和交接文件对不上'
    a, b = sup[:17], sup[17:]
    s1 = Image.new('RGB', (W, H), (0, 0, 0))
    draw_text(s1, W / 2, 130, spaced('共创名单'), 30, SOFT)
    draw_text(s1, W / 2, 205, '发起者', 26, DIM)
    draw_text(s1, W / 2, 262, head[0][0], 52, CREAM)
    draw_text(s1, W / 2, 312, douyin(head[0][1]), 24, DIM)
    draw_text(s1, W / 2, 395, '创作支持', 26, DIM)
    grid(s1, a, 455)
    s2 = Image.new('RGB', (W, H), (0, 0, 0))
    draw_text(s2, W / 2, 130, spaced('共创名单'), 30, SOFT)
    draw_text(s2, W / 2, 300, '创作支持', 26, DIM)
    grid(s2, b, 360)
    return [s1, s2], [n for n, _ in a + b]

SCREEN, FADE = 8.0, 0.5     # 每屏 8 秒（17 个名字加抖音号），前后各 0.5 秒淡入淡出
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '120',
       '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']   # 和 build_rough --hd 的 ENC 一样，范围写明电视范围（和抖音版主体一致）

def tail(badge=None):
    """名单两屏（静音）→ 官方落版（原声，44.1k 转 48k，按画面长度补齐）。badge：整片常驻角标层（1920×1080 透明 PNG），名单上也叠，落版不叠"""
    n_out = int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                'stream=nb_read_packets', '-of', 'csv=p=0', OUTRO], capture_output=True, text=True).stdout.strip().strip(','))
    roster = 2 * SCREEN
    M709 = 'scale=out_color_matrix=bt709:out_range=tv'   # PNG 是 RGB：按 709 转，和成片的标记一致（默认会按 601 转，绿色会偏）
    fc = [f'[{k}:v]{M709},fade=t=in:st=0:d={FADE},fade=t=out:st={SCREEN - FADE}:d={FADE},format=yuv420p[s{k}]' for k in (0, 1)]
    fc.append('[s0][s1]concat=n=2:v=1:a=0,setsar=1[r]')   # 写明方形像素：和主体的编码头一致，才能直接拷贝拼接
    inp = ['-loop', '1', '-framerate', str(FPS), '-t', str(SCREEN), '-i', f'{OUT}/名单静帧/名单_1.png',
           '-loop', '1', '-framerate', str(FPS), '-t', str(SCREEN), '-i', f'{OUT}/名单静帧/名单_2.png', '-i', OUTRO]
    if badge:
        inp += ['-loop', '1', '-framerate', str(FPS), '-t', str(roster), '-i', badge]
        fc.append(f'[3:v]{M709},format=yuva420p[bd];[r][bd]overlay=0:0:shortest=1,format=yuv420p[rb]')
    fc.append(f'[2:v]scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p,setsar=1[o]')
    fc.append(f'[{"rb" if badge else "r"}][o]concat=n=2:v=1:a=0[v]')
    fc.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{roster}[sil]')
    fc.append(f'[2:a]aresample=48000,apad,atrim=0:{n_out / FPS:.6f}[oa]')
    fc.append('[sil][oa]concat=n=2:v=0:a=1[a]')
    out = f'{OUT}/抖音合作版_新增尾段{"_带角标" if badge else ""}_1080p60.mp4'
    subprocess.run(['nice', '-n', '5', 'ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]',
                    '-threads', '4', *ENC, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out], check=True)
    print(out, '应为', int(roster * FPS) + n_out, '帧')
    return out

if __name__ == '__main__':
    os.makedirs(f'{OUT}/名单静帧', exist_ok=True)
    imgs, names = screens()
    for k, im in enumerate(imgs, 1):
        im.save(f'{OUT}/名单静帧/名单_{k}.png')
    print('两屏共', 1 + len(names), '人，静帧在', f'{OUT}/名单静帧')
    if sys.argv[1:2] == ['tail']:
        tail(sys.argv[2] if len(sys.argv) > 2 else None)
