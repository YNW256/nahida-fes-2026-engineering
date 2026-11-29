# v4 素材总览两张：官方（米哈游）/ Codex
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.expanduser('<正片工程>')
PUB = ROOT + '/05_动效工程/public/dream/'
OUT = ROOT + '/04_视觉/视觉语言/v4/图/'
# Q 版纳西妲：npx remotion still src/index.ts V4-Spine-Test out/dream/spine_全身_f300.png --frame=300 --props='{"scale":0.95,"oy":600,"bg":"transparent"}' --image-format=png
SPINE = ROOT + '/05_动效工程/out/dream/spine_全身_f300.png'
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
F = lambda s, b=0: ImageFont.truetype(FONT, s, index=1 if b else 0)
W, M, G = 1920, 64, 28

def load(p): return Image.open(p).convert('RGBA')
def trim(im):
    bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    return im.crop(bb) if bb else im
def strip(paths, gap=30):
    ims = [trim(load(p)) for p in paths]; h = max(i.height for i in ims)
    out = Image.new('RGBA', (sum(i.width for i in ims) + gap * (len(ims) - 1), h))
    x = 0
    for i in ims: out.alpha_composite(i, (x, h - i.height)); x += i.width + gap
    return out
def key_grey(p):  # Spine 渲染底是 #9a9a9a，按色距抠掉
    a = np.asarray(Image.open(p).convert('RGB')).astype(float)
    d = np.sqrt(((a - 154) ** 2).sum(-1))
    al = np.clip((d - 6) / 26, 0, 1)
    rgb = np.where(al[..., None] > 0, (a - 154 * (1 - al[..., None])) / np.maximum(al[..., None], 1e-3), 0)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al * 255]).astype('uint8'), 'RGBA')
    return trim(im)

def checker(w, h, c1, c2, s=14):
    y, x = np.mgrid[0:h, 0:w]
    m = ((x // s + y // s) % 2)[..., None]
    a = np.where(m, np.array(c1), np.array(c2)).astype('uint8')
    return Image.fromarray(a, 'RGB').convert('RGBA')

def wrap(d, text, font, w):
    lines, cur = [], ''
    for ch in text:
        if d.textlength(cur + ch, font=font) > w and cur: lines.append(cur); cur = ch
        else: cur += ch
    if cur: lines.append(cur)
    return lines

def section(items, rowh, maxw=None):
    """items: (img, 名字, 用途)；按行排（justified），返回每个 tile 的 (img,name,use,x,w,h,row)"""
    pad = 22; rows, cur, cw = [], [], 0
    inner = W - 2 * M
    for it in items:
        im = it[0]; tw = min(maxw or 9e9, im.width * (rowh - 2 * pad) / im.height + 2 * pad); tw = max(tw, 300)
        if cur and cw + tw + G * len(cur) > inner: rows.append(cur); cur, cw = [], 0
        cur.append((it, tw)); cw += tw
    if cur: rows.append(cur)
    return rows

def draw_sheet(title, sub, groups, out):
    # groups: [(组名, 说明, items, rowh)]
    fT, fS, fH, fh, fN, fU = F(54, 1), F(26), F(34, 1), F(24), F(25, 1), F(21)
    tmp = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    blocks, y = [], 200
    for gname, gdesc, items, rowh in groups:
        gy = y + 30
        y += (80 + (40 if gdesc else 0)) if gname else 0
        for row in section(items, rowh):
            k = min(1.5, (W - 2 * M - G * (len(row) - 1)) / sum(tw for _, tw in row))  # 每行撑满，最多放大 1.5 倍
            x = M; capH = 0; laid = []
            for (im, name, use), tw in row:
                w = tw * k; cl = wrap(tmp, use, fU, w - 8)
                capH = max(capH, 40 + 30 * len(cl)); laid.append((im, name, cl, x, w)); x += w + G
            blocks.append(('row', y, rowh * k, capH, laid)); y += rowh * k + capH + 24
        if gname: blocks.append(('hdr', gy, gname, gdesc))
    H = int(y + 40)
    sheet = Image.new('RGBA', (W, H), (246, 248, 241, 255)); d = ImageDraw.Draw(sheet)
    d.text((M, 62), title, font=fT, fill=(40, 74, 52)); d.text((M, 136), sub, font=fS, fill=(110, 122, 108))
    for b in blocks:
        if b[0] == 'hdr':
            _, gy, gname, gdesc = b
            d.rectangle([M, gy + 8, M + 8, gy + 42], fill=(120, 170, 70)); d.text((M + 22, gy + 4), gname, font=fH, fill=(40, 74, 52))
            if gdesc: d.text((M + 22, gy + 52), gdesc, font=fh, fill=(120, 130, 116))
            continue
        _, ry, rh, capH, laid = b
        for im, name, cl, x, w in laid:
            x, w, rh_ = int(x), int(w), int(rh)
            cb = checker(w, rh_, (203, 210, 198), (190, 198, 185))
            m = Image.new('L', (w, rh_), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, rh_ - 1], 16, fill=255)
            sheet.paste(cb, (x, int(ry)), m)
            pad = 20; s = min((w - 2 * pad) / im.width, (rh_ - 2 * pad) / im.height)
            t = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            sheet.alpha_composite(t, (x + (w - t.width) // 2, int(ry) + (rh_ - t.height) // 2))
            cy = int(ry + rh + 12); d.text((x + 2, cy), name, font=fN, fill=(40, 60, 44))
            for i, ln in enumerate(cl): d.text((x + 2, cy + 38 + i * 30), ln, font=fU, fill=(105, 115, 102))
    sheet.convert('RGB').save(out, quality=92); print(out, sheet.size)

h5 = lambda n: load(PUB + 'h5/' + n + '.png')
ai = lambda n: load(PUB + 'ai/' + n + '.png')

# ── 官方 ──
spine = trim(load(SPINE))
draw_sheet('v4 在用的米哈游官方素材',
  '出处：原神 2023 周年 H5「a05 须弥页」的图层，以及同页的 Q 版纳西妲 Spine 动画',
  [('直接上画面（3 件）', None, [
      (spine, 'Q 版纳西妲 · Spine 动画', '片头站在小星球上、站名卡站在拱窗旁；入场 2 秒接待机循环，自带眨眼。能不能上正片还等你定'),
      (trim(h5('a05_shan')), 'a05_shan 层叠飘带', '站名卡、报幕卡背景右上，60% 透明度；报幕卡里左右翻过来用'),
    ], 420),
    ('', None, [(trim(h5('a05_di_3d')), 'a05_di_3d 地面', '站名卡、报幕卡最底下那一条地面，跟着镜头推')], 230),
   ('只当参考，没有直接上画面', '照着用程序画、或拼成风格图喂给 Codex', [
      (load(ROOT + '/04_视觉/视觉语言/v4/codex/输入/风格标准_须弥梦境.png').convert('RGBA'), '给 Codex 的风格标准图', '用官方图层拼的，Codex 生成素材时都带着它'),
      (trim(h5('a05_sky_bg')), 'a05_sky_bg 日月金环', '照着画了背景的金线日月环'),
      (trim(h5('a05_fanzi')), 'a05_fanzi 窗棂', '拱窗一开始照它画，现在换成 Codex 的拱窗'),
    ], 330),
    ('', None, [
      (trim(h5('a05_mask')), 'a05_mask 放射遮罩', '照片从中间往外显影的思路'),
      (trim(h5('a05_text')), 'a05_text 文字卡', '照着画了文字卡的样式'),
      (trim(h5('a05_sky')), 'a05_sky 天空', '只进了风格图'),
      (strip([PUB + 'h5/a05_hua_%s.png' % c for c in 'acde']), 'a05_hua 花 a/c/d/e', '只进了风格图'),
      (trim(h5('leaf_mask')), 'leaf_mask 叶形遮罩', '太圆读不出是叶子，转场换成了 Codex 叶 5 的剪影'),
    ], 260)],
  OUT + '素材总览_米哈游官方.jpg')

# ── Codex ──
draw_sheet('v4 在用的 Codex 生成素材',
  'Codex 图像生成（2026-10-22），官方 a05 图层当风格图；18 张 + 1 张派生，全部登记在 v4/AI素材备注.md',
  [('星球和远景', None, [
      (ai('梦之星'), '梦之星', '片头和收卡共用的小星球，五站地标立在上面跟着转'),
      (trim(ai('远景_01_须弥城')), '远景_01 须弥城', '站名卡拱窗后面；片头小星球上当「须弥」那一站'),
    ], 420),
    ('', None, [
      (trim(ai('远景_02_云带')), '远景_02 云带', '片头、站名卡、报幕卡、收卡都有，慢慢横移'),
      (trim(ai('远景_03_云团')), '远景_03 云团', '同上，片头里还从两边拨开'),
    ], 170),
   ('须弥框', '洞的遮罩（*_洞.png）是脚本按框算出来的，不另列', [
      (trim(ai('框_01_拱窗')), '框_01 拱窗', '站名卡：主线画面放进窗洞里'),
      (trim(ai('框_02_卡框')), '框_02 卡框', '报幕卡：节目封面放进框里，飞入翻面'),
    ], 400),
   ('梦境城市（五站地标）', None, [
      (trim(ai(n)), n.replace('梦境城市_', ''), u) for n, u in [
        ('梦境城市_01_重庆吊脚楼', '星球上 + 重庆站名卡右下'), ('梦境城市_02_成都熊猫', '星球上 + 成都站名卡右下'),
        ('梦境城市_03_北京天坛', '星球上（站名卡还没做）'), ('梦境城市_04_上海东方明珠', '星球上（站名卡还没做）'),
        ('梦境城市_05_黄山迎客松', '星球上（站名卡还没做）')]], 250),
   ('须弥花草', None, [
      (trim(ai('花草_01_垂藤')), '花草_01 垂藤', '片头、两张卡、收卡的上沿垂下来，分节摆动'),
      (trim(ai('花草_02_花束')), '花草_02 花束', '报幕卡卡框落定时在旁边开出来'),
      (trim(ai('花草_03_前景花簇')), '花草_03 前景花簇', '站名卡、报幕卡前景的角落'),
      (strip([PUB + 'ai/花草_0%d_叶%d.png' % (i + 4, i + 1) for i in range(5)], 24), '花草_04–08 叶 1–5', '每屏零星飘一两片'),
      (trim(load(PUB + 'leaf2_alpha.png')), 'leaf2_alpha（派生）', '叶 5 的剪影，做叶形转场的遮罩'),
    ], 360)],
  OUT + '素材总览_Codex.jpg')
