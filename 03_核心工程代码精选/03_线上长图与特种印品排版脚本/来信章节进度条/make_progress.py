# 叶间来信整合视频（15:27.67，主办统筹 10-31 给的章节时间）底部进度条 + 开头标题（定格 1 秒），直接出给 宣发运营同伴 发的全片（比原片长 1 秒）。
#   python3 make_bar.py still        三种风格各出两张静帧（150 秒在读来信读者B、420 秒在读单品作者B）+ 底条 100% 裁切
#   python3 make_bar.py sample       小样：正片前 20 秒（开头定格 1 秒 + 标题、进度条浮上来、第一封开始）
#   python3 make_bar.py full         全片
#   风格 A 信笺条：照视频里信纸卡的灰绿；B 航空信封：照正片来信卡的航空条纹（主办统筹选的）；C 驿路邮戳：照五站进度的站点线
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = '<正片工程>/02_资料/原始素材/叶间来信成片/叶间来信成片（10-26 11:14 下载夹）.mp4'
END = 927.667
CH = [(0, None, '开始拆开大家的祝福'), (16, '来信读者A', None), (100, '来信读者B', None), (191, None, '再拆两封新的贺卡'),
      (200, '单品作者K', None), (279, '来信读者D', None), (375, None, '休息一下 再来看信'), (384, '单品作者B', None),
      (453, '单品作者C', None), (535, None, '还有好多祝福想读给你听'), (547, '来信读者F', None), (643, '来信读者G', None),
      (723, None, '今天最后两封来信'), (742, '来信读者H', None), (805, '来信读者J', None), (907, None, '接下来 该轮到我写回信啦')]
SEG = []   # (开始, 结束, 第几封 or 0, 名字)
n = 0
for i, (t, name, _) in enumerate(CH):
    if name: n += 1
    SEG.append((t, CH[i + 1][0] if i + 1 < len(CH) else END, n if name else 0, name))
LET = [s for s in SEG if s[2]]

W, H, BAND, SS = 1920, 1080, 150, 3
TOP = H - BAND
X0, X1 = 96, 1824
FY = '<本地字体目录>/AlimamaFangYuanTiVF-Thin.ttf'
NOTO = '<本地字体目录>/NotoSansSC-%s.ttf'
_fc = {}


def fy(size, w=700):
    k = ('fy', size, w)
    if k not in _fc: _fc[k] = ImageFont.truetype(FY, round(size * SS)); _fc[k].set_variation_by_axes([w, 100])
    return _fc[k]


def noto(size, w='Medium'):
    k = ('noto', size, w)
    if k not in _fc: _fc[k] = ImageFont.truetype(NOTO % w, round(size * SS))
    return _fc[k]


def tx(t): return X0 + (X1 - X0) * t / END
def P(x, y): return (round(x * SS), round((y - TOP) * SS))                      # 整帧坐标的点 → 底条画布
def B(x0, y0, x1, y1): return [round(x0 * SS), round((y0 - TOP) * SS), round(x1 * SS), round((y1 - TOP) * SS)]   # 整帧坐标 → 底条画布
def layer(): return Image.new('RGBA', (W * SS, BAND * SS), (0, 0, 0, 0))
def tw(s, f): return f.getlength(s) / SS


def current(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]


def envelope(d, cx, cy, w, h, fill, line, seal, lw=2):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.rounded_rectangle(B(x0, y0, x1, y1), radius=round(2.5 * SS), fill=fill, outline=line, width=round(lw * SS))
    tip = (cx, y0 + h * .58)
    d.line([P(x0 + lw, y0 + lw), P(*tip), P(x1 - lw, y0 + lw)], fill=line, width=round(lw * SS), joint='curve')
    r = h * .17
    d.ellipse(B(tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r), fill=seal)


def mask_left(px, y0=TOP, y1=H):
    m = Image.new('L', (W * SS, BAND * SS), 0)
    ImageDraw.Draw(m).rectangle(B(0, y0, px, y1), fill=255)
    return m


def finish(img): return img.resize((W, BAND), Image.LANCZOS)


# ---------- A 信笺条 ----------
def style_a(t):
    px, cur = tx(t), current(t)
    img = layer(); d = ImageDraw.Draw(img)
    d.rounded_rectangle(B(78, 1003, 1842, 1070), radius=20 * SS, fill=(112, 142, 106, 150))           # 后面一张
    d.rounded_rectangle(B(60, 994, 1860, 1062), radius=20 * SS, fill=(150, 178, 143, 200))           # 灰绿外框
    d.rounded_rectangle(B(67, 1001, 1853, 1055), radius=15 * SS, fill=(226, 230, 222, 246))          # 信纸
    y0, y1 = 1012, 1044

    def track(pill, num_c, name_c, dot_c):
        L = layer(); g = ImageDraw.Draw(L)
        for a, b, k, name in SEG:
            xa, xb = tx(a), tx(b)
            if not k:
                for i in range(3): cx = (xa + xb) / 2 + (i - 1) * 4.5; g.ellipse(B(cx - 1.3, 1026.7, cx + 1.3, 1029.3), fill=dot_c)
                continue
            g.rounded_rectangle(B(xa + 1.5, y0, xb - 1.5, y1), radius=10 * SS, fill=pill(k))
            fn, fm = noto(13), noto(17)
            g.text(P(xa + 11, 1028), '%02d' % k, font=fn, fill=num_c(k), anchor='lm')
            g.text(P(xa + 11 + tw('%02d' % k, fn) + 6, 1028), name, font=fm, fill=name_c(k), anchor='lm')
        return L
    ck = cur[2]
    up = track(lambda k: (204, 212, 199), lambda k: (126, 144, 121), lambda k: (55, 78, 55), (150, 166, 146))
    pl = track(lambda k: (74, 122, 68) if k == ck else (148, 180, 138), lambda k: (206, 228, 198), lambda k: (255, 255, 255), (118, 152, 110))
    img.alpha_composite(Image.composite(pl, up, mask_left(px)))
    d = ImageDraw.Draw(img)
    d.line(B(px, 1006, px, 1050), fill=(255, 255, 255), width=round(2 * SS))
    envelope(d, px, 990, 32, 22, (252, 252, 247), (74, 112, 68), (96, 162, 78))
    return finish(img)


# ---------- B 航空信封（10-31 主办统筹选定，做成品的就是这个）----------
G, G2, CREAM, INK = (118, 178, 24), (196, 226, 140), (248, 250, 238), (52, 92, 16)
PY0, PY1 = 984, 1064                 # 底板上下
LY = 1013                            # 邮票和名字那一行的中线
TY0, TY1 = 1039, 1049                # 进度轨
PMY = 1044                           # 邮戳（播放头）中心
STW, STH, NAME, NUM = 27, 26, 19, 13


def stripes(w, h, period=48, slant=1.0):
    L = Image.new('RGBA', (w, h), (0, 0, 0, 0)); g = ImageDraw.Draw(L)
    p, k = period * SS, 0
    for x in range(-h * 2, w + h * 2, p // 2):
        c = G if k % 2 == 0 else G2; k += 1
        bw = p * .3
        g.polygon([(x, h), (x + bw, h), (x + bw + h * slant, 0), (x + h * slant, 0)], fill=c)
    return L


def b_base(played):
    """底板 + 航空条纹边 + 进度轨。played=True 时整条轨都画成走过的条纹，逐帧按播放头位置左右拼"""
    img = layer(); d = ImageDraw.Draw(img)
    box = B(56, PY0, 1864, PY1)
    ring = Image.new('L', img.size, 0); rd = ImageDraw.Draw(ring)
    rd.rounded_rectangle(box, radius=6 * SS, fill=255); rd.rounded_rectangle(B(62, PY0 + 6, 1858, PY1 - 6), radius=3 * SS, fill=0)
    d.rounded_rectangle(box, radius=6 * SS, fill=CREAM + (250,))
    img.paste(stripes(*img.size), (0, 0), ring)
    sm = Image.new('L', img.size, 0); sd = ImageDraw.Draw(sm)
    dy = (TY0 + TY1) / 2
    for a, b, k, _ in SEG:
        if k: sd.rounded_rectangle(B(tx(a) + 2, TY0, tx(b) - 2, TY1), radius=5 * SS, fill=255)
        else:
            cx = (tx(a) + tx(b)) / 2; sd.ellipse(B(cx - 1.6, dy - 1.6, cx + 1.6, dy + 1.6), fill=255)
    if played: img.paste(stripes(*img.size, period=28), (0, 0), sm)
    else: img.paste(Image.new('RGBA', img.size, (222, 234, 200, 255)), (0, 0), sm)
    return finish(img)


def b_labels(t0):
    """t0 所在那段的邮票和名字：正在读的那封邮票填绿、名字加粗深绿；读过的填绿；还没到的白底描边"""
    cur = current(t0)
    img = layer(); d = ImageDraw.Draw(img)
    for a, b, k, name in SEG:
        if not k: continue
        x = tx(a) + 4; state = 'cur' if k == cur[2] else ('past' if b <= t0 else 'up')
        sx0, sy0, sx1, sy1 = x, LY - STH / 2, x + STW, LY + STH / 2
        d.rectangle(B(sx0, sy0, sx1, sy1), fill=G if state != 'up' else (255, 255, 255))
        yy = sy0 + 2
        while yy < sy1 - 1:                                                                        # 邮票齿孔
            for xx in (sx0, sx1): d.ellipse(B(xx - 1.2, yy - 1.2, xx + 1.2, yy + 1.2), fill=CREAM)
            yy += 4
        xx = sx0 + 3
        while xx < sx1 - 1:
            for yy in (sy0, sy1): d.ellipse(B(xx - 1.2, yy - 1.2, xx + 1.2, yy + 1.2), fill=CREAM)
            xx += 4
        if state == 'up': d.rectangle(B(sx0 + 2, sy0 + 2, sx1 - 2, sy1 - 2), outline=G, width=round(1.2 * SS))
        d.text(P(x + STW / 2, LY + .5), '%02d' % k, font=fy(NUM), fill=(255, 255, 255) if state != 'up' else G, anchor='mm')
        nc = INK if state == 'cur' else (G if state == 'past' else (98, 128, 70))
        d.text(P(x + STW + 7, LY + .5), name, font=fy(NAME, 700 if state == 'cur' else 560), fill=nc, anchor='lm')
    return finish(img)


def b_postmark(phase):
    """邮戳当播放头。phase 0–15：往右挪 phase/16 像素，慢慢走（每秒约 1.9 像素）也不一格一格跳"""
    n = 36; c = n / 2 + phase / 16
    img = Image.new('RGBA', (n * SS, n * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    def E(r, **k): d.ellipse([round((c - r) * SS), round((n / 2 - r) * SS), round((c + r) * SS), round((n / 2 + r) * SS)], **k)
    E(11, fill=CREAM, outline=G, width=round(2.4 * SS)); E(7, outline=G, width=round(1 * SS)); E(2.4, fill=G)
    return img.resize((n, n), Image.LANCZOS)


def b_ripple(cx, age, dur):
    """新拆开一封时，邮票外扩一圈涟漪"""
    n = 80; e = 1 - (1 - age / dur) ** 3
    img = Image.new('RGBA', (n * SS, n * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    r, ox = 15 + 20 * e, n / 2 + (cx - int(cx))
    d.ellipse([round((ox - r) * SS), round((n / 2 - r) * SS), round((ox + r) * SS), round((n / 2 + r) * SS)],
              outline=G + (round(230 * (1 - e)),), width=round((2.6 - 1.4 * e) * SS))
    return img.resize((n, n), Image.LANCZOS), (int(cx) - n // 2, LY - TOP - n // 2)


class BarB:
    RIP, ENTER = .6, .6

    def __init__(self, enter_at=1.2):           # enter_at（原片时间）：带开头时等标题走完（整片 2.2 秒）再浮上来；无开头版 0 秒就浮上来
        self.IN = enter_at
        self.up, self.pl = b_base(False), b_base(True)
        self.pm = [b_postmark(p) for p in range(16)]
        self.lab = {}

    def frame(self, t):
        px = tx(t); ip = int(px); fr = px - ip
        img = self.up.copy()
        img.paste(self.pl.crop((0, 0, ip, BAND)), (0, 0))
        img.paste(Image.blend(self.up.crop((ip, 0, ip + 1, BAND)), self.pl.crop((ip, 0, ip + 1, BAND)), fr), (ip, 0))
        si = max(i for i, s in enumerate(SEG) if s[0] <= t)
        if si not in self.lab: self.lab[si] = b_labels(SEG[si][0])
        img.alpha_composite(self.lab[si])
        a, _, k, _ = SEG[si]
        if k and t - a < self.RIP:
            spr, pos = b_ripple(tx(a) + 4 + STW / 2, t - a, self.RIP); img.alpha_composite(spr, pos)
        img.alpha_composite(self.pm[min(15, int(fr * 16))], (ip - 18, PMY - TOP - 18))
        if t < self.IN + self.ENTER:                                                            # 从下面浮上来
            e = 1 - (1 - max(0, t - self.IN) / self.ENTER) ** 3
            out = Image.new('RGBA', img.size, (0, 0, 0, 0)); out.paste(img, (0, round(16 * (1 - e))))
            out.putalpha(out.split()[3].point(lambda v: round(v * e)))
            img = out
        return img


_bar = None


def style_b(t):
    global _bar
    _bar = _bar or BarB()
    return _bar.frame(t)


# ---------- C 驿路邮戳 ----------
def style_c(t):
    px, cur = tx(t), current(t)
    img = layer()
    grad = Image.new('L', (1, BAND * SS)); grad.putdata([round(min(1, max(0, (y / SS - 30) / (BAND - 30))) ** 1.4 * 120) for y in range(BAND * SS)])
    img.paste(Image.new('RGBA', img.size, (14, 24, 12, 255)), (0, 0), grad.resize(img.size))
    d = ImageDraw.Draw(img)
    ly = 1024
    for x in range(round(X0), round(X1), 9): d.ellipse(B(x - 1.5, ly - 1.5, x + 1.5, ly + 1.5), fill=(255, 255, 255, 200))
    d.rounded_rectangle(B(X0 - 2, ly - 2.5, px, ly + 2.5), radius=3 * SS, fill=(150, 214, 70))
    for a, b, k, name in SEG:
        if not k: continue
        x = tx(a); state = 'cur' if k == cur[2] else ('past' if b <= t else 'up')
        if state == 'cur':
            d.ellipse(B(x - 15, ly - 15, x + 15, ly + 15), fill=(150, 214, 70, 90))
            d.ellipse(B(x - 12, ly - 12, x + 12, ly + 12), fill=(255, 255, 255), outline=(110, 178, 40), width=round(2.5 * SS))
            envelope(d, x, ly, 13, 9, (255, 255, 255), (80, 140, 30), (110, 178, 40), lw=1.3)
        elif state == 'past':
            d.ellipse(B(x - 7, ly - 7, x + 7, ly + 7), fill=(150, 214, 70), outline=(255, 255, 255), width=round(2 * SS))
        else:
            d.ellipse(B(x - 7, ly - 7, x + 7, ly + 7), fill=(30, 44, 26, 160), outline=(255, 255, 255), width=round(2 * SS))
    tl = layer(); g = ImageDraw.Draw(tl)
    for a, b, k, name in SEG:
        if not k: continue
        x = tx(a); state = 'cur' if k == cur[2] else ('past' if b <= t else 'up')
        f = fy(18 if state == 'cur' else 16, 700)
        c = (190, 240, 120) if state == 'cur' else ((255, 255, 255, 150) if state == 'past' else (255, 255, 255, 235))
        g.text(P(x, 1052), name, font=f, fill=c, anchor='mm')
        g.text(P(x, 1000), '%02d' % k, font=fy(12, 700), fill=c, anchor='mm')
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); sh.putalpha(tl.split()[3].filter(ImageFilter.GaussianBlur(3 * SS)).point(lambda v: v * .7))
    img.alpha_composite(sh); img.alpha_composite(tl)
    d = ImageDraw.Draw(img)
    d.ellipse(B(px - 4.5, ly - 4.5, px + 4.5, ly + 4.5), fill=(255, 255, 255), outline=(110, 178, 40), width=round(2 * SS))
    return finish(img)


STYLES = {'A_信笺条': style_a, 'B_航空信封': style_b, 'C_驿路邮戳': style_c}


def frame(t):
    p = os.path.join(HERE, '_帧', f'{t}.png')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', SRC, '-frames:v', '1', '-y', p], check=True)
    return Image.open(p).convert('RGBA')


def still():
    out = os.path.join(HERE, '静帧'); os.makedirs(out, exist_ok=True)
    for name, fn in STYLES.items():
        shots = []
        for t in (150, 420):
            f = frame(t); f.alpha_composite(fn(t), (0, TOP)); shots.append(f.convert('RGB'))
        sheet = Image.new('RGB', (W, H // 2 + BAND + 12), (24, 24, 24))
        for i, s in enumerate(shots): sheet.paste(s.resize((W // 2, H // 2), Image.LANCZOS), (i * W // 2, 0))
        sheet.paste(shots[0].crop((0, TOP, W, H)), (0, H // 2 + 12))
        sheet.save(os.path.join(out, f'{name}.jpg'), quality=92)
        print(name)


# ---------- 开头标题 + 出片 ----------
FPS, NF = 30, 27830                  # 原片 30 帧，27830 帧
FREEZE = 1.0                         # 开头定格秒数：标题出来时画面先停住，原片和配音晚这么多秒进，章节时间整体往后推这么多
OPEN = 2.8                           # 开头处理到整片这个时刻（含定格），之后原样
TITLE_PNG = os.path.join(HERE, '素材', '叶间来信标题（主线导演，主办统筹10-31发）.png')


def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3


def opening_frames():
    """10-31 用户：「片头背景完全不动似乎也不太好？3秒硬控太久了」「似乎可以冻结一秒再在底下开始播放？……否则配音有点重叠到前面」
    整片时间：0–1 秒原片第一帧定格，1 秒起原片（连配音）开始播。全程虚化压暗、放大 5% 慢慢拉回原大小（定格时也在动）；
    标题 0.5 秒淡入、停到 1.6 秒、0.6 秒淡出（纳西妲约 2.0 秒开口时已经走完），同时缓缓缩到原大小；
    1.7 秒起画面变清晰，2.8 秒正好回到原片（缩放和清晰度都是缓出，接上原片不顿）"""
    out = os.path.join(HERE, '_开头帧'); os.makedirs(out, exist_ok=True)
    n, fz = round(OPEN * FPS), round(FREEZE * FPS); last = (n - 1) / FPS
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC, '-frames:v', str(n - fz), '-vf', 'scale=in_color_matrix=bt709:in_range=tv,format=rgb24',
                          '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    tit = Image.open(TITLE_PNG).convert('RGBA')
    for i in range(n):
        tt, j = i / FPS, max(0, i - fz)
        f = Image.frombytes('RGB', (W, H), raw[j * W * H * 3:(j + 1) * W * H * 3])
        z = 1 + .05 * (1 - ease(tt / last))
        if z > 1.0001:
            cw, chh = W / z, H / z
            f = f.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - chh) / 2, (W + cw) / 2, (H + chh) / 2))
        u = ease((tt - 1.7) / (last - 1.7))
        if u < 1:                                                                             # 四舍五入地压暗（PIL 的 blend 向下取整，会和原片差一级亮度）
            if 16 * (1 - u) > .3: f = f.filter(ImageFilter.GaussianBlur(16 * (1 - u)))
            k = .45 + .55 * u
            f = Image.fromarray(np.round(np.asarray(f, np.float32) * k + np.array((8, 14, 6), np.float32) * (1 - k)).astype(np.uint8))
        a = ease(tt / .5) * (1 - ease((tt - 1.6) / .6))
        if a > 0:
            k = 1.03 - .03 * ease(tt / 2.2)
            lay = tit.resize((round(tit.width * k), round(tit.height * k)), Image.BICUBIC)
            lay.putalpha(lay.split()[3].point(lambda v: round(v * a)))
            f.paste(lay, ((W - lay.width) // 2, (H - lay.height) // 2), lay)
        f.save(os.path.join(out, '%03d.png' % i))
    return out, n, n - fz


# 原片标签是「矩阵未知 + sRGB 曲线」，输出标 BT.709 时 ffmpeg 9 会自动换算一遍（实测整片 Y 偏 -1.5、V 偏 -1.0）；
# 输入先原样标成 BT.709，各路标签一致，就只叠加不换算
TAG = 'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'


def render(out, t0=0.0, t1=END, crf=17, opening=True, douyin=False, badge=True):
    """opening：开头定格 1 秒出标题（只在从头出时有效）；douyin：最后接尾段；
    badge=True：整片叠官方角标，尾段是名单 → 官方落版；badge=False（11-03 起的抖音版）：不叠角标，尾段只有名单"""
    f0, f1 = round(t0 * FPS), min(NF, round(t1 * FPS))
    op = opening and f0 == 0
    cmd = ['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-stats', '-y']
    if op:
        odir, on, used = opening_frames()
        cmd += ['-framerate', str(FPS), '-i', os.path.join(odir, '%03d.png')]
    cmd += ['-ss', '%.4f' % (f0 / FPS), '-t', '%.4f' % ((f1 - f0) / FPS), '-i', SRC,
            '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{BAND}', '-framerate', str(FPS), '-i', 'pipe:0']
    vi = 1 if op else 0
    if op:
        fc = (f'[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,{TAG}[op];'
              f'[{vi}:v]{TAG},trim=start_frame={used},setpts=PTS-STARTPTS,setsar=1[rest];[op][rest]concat=n=2:v=1:a=0[main];')
    else:
        fc = f'[{vi}:v]{TAG},setpts=PTS-STARTPTS,setsar=1[main];'
    fc += (f'[{vi + 1}:v]setpts=PTS-STARTPTS,scale=out_color_matrix=bt709:out_range=tv,format=yuva420p,{TAG}[bar];'
           f'[main][bar]overlay=0:{TOP}:format=yuv420[mb];'
           f'[{vi}:a]asetpts=PTS-STARTPTS,pan=stereo|c0=c0|c1=c0' + (f',adelay={round(FREEZE * 1000)}:all=1' if op else '') + '[ma];')   # 原片声音不动，单声道复制成双声道；开头定格那 1 秒是静音
    if douyin:
        tail = os.path.join(HERE, '尾段', '抖音尾段_名单带角标_落版.mp4' if badge else '抖音尾段_仅名单.mp4')
        assert os.path.exists(tail), '先跑 python3 make_bar.py ' + ('tail' if badge else 'tail_plain')
        if badge:
            cmd += ['-i', BADGE]
            fc += f'[{vi + 2}:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p,{TAG}[bd];[mb][bd]overlay=0:0:eof_action=repeat:format=yuv420[mv];'
        else:
            fc += '[mb]null[mv];'
        ti = vi + (3 if badge else 2)
        cmd += ['-i', tail]
        fc += (f'[{ti}:v]{TAG},setsar=1[tv];[mv][tv]concat=n=2:v=1:a=0[v];'
               f'[{ti}:a]asetpts=PTS-STARTPTS[ta];[ma][ta]concat=n=2:v=0:a=1[a]')
    else:
        fc += '[mb]null[v];[ma]anull[a]'
    cmd += ['-filter_complex', fc, '-map', '[v]', '-map', '[a]',
            '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-profile:v', 'high', '-pix_fmt', 'yuv420p',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-threads', '6',
            '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', out]
    bar = BarB(1.2 if op else 0.0)
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    if op: pr.stdin.write(bytes(W * BAND * 4) * round(FREEZE * FPS))                          # 定格那 1 秒没有进度条
    for i in range(f0, f1): pr.stdin.write(bar.frame(i / FPS).tobytes())
    pr.stdin.close()
    if pr.wait(): raise SystemExit('ffmpeg 出错')
    print('→', out)


def chapters(offset=FREEZE, name='章节时间（开头定格 1 秒后）.txt'):
    """主办统筹给的章节时间；带开头的版本原片晚 FREEZE 秒进，整体往后推。给 宣发运营同伴 发评论 / 分段用"""
    lines = []
    for (t, nm, note), (_, _, k, _) in zip(CH, SEG):
        m, sec = divmod(round(t + offset) if t else 0, 60)
        lines.append('%02d:%02d %s' % (m, sec, ('第%s封 %s' % ('一二三四五六七八九十'[k - 1], nm)) if nm else ('叶间来信 ' + note if not t else note)))
    open(os.path.join(HERE, name), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


# ---------- 抖音版：官方角标 + 尾段（共创名单 → 官方落版），照正片抖音发布版的做法 ----------
DY = '<正片工程>/06_总装/抖音合作版'
BADGE = f'{DY}/角标方案/角标层_上沿_官方原样.png'     # 方式一横版反白，贴画面上沿，按官方原样（10-26 用户定：遮挡、看不清都不管）；名单上也叠，落版不叠
OUTRO = f'{DY}/官方素材/【方式三-横版-2K】活动视频落版.mp4'
ROSTER = os.path.join(HERE, '共创名单.json')          # 名字和抖音号照正片抖音名单原表（飞书「创作者抖音名单」）原样
LIST_SEC, LIST_FADE = 6.0, .5


def roster_still(badge=True):
    """黑底共创名单，一屏三行（11-03 主办统筹定）：特邀配音嘉宾单独一行 → 其他共创一行 → 入围来信人一行。
    分工小字在上、名字、抖音号（有才写）；配色字号和正片抖音尾段一样（借它的写字函数，方圆体缺字自动补）"""
    sys.path.insert(0, '<正片工程>/05_动效工程/scripts/assemble')
    import make_douyin_tail as mdt
    R = json.load(open(ROSTER, encoding='utf-8'))
    first, second, letters = R['第一行'], R['第二行'], R['入围来信']
    T = 281 if badge else 256                         # 标题中线；有角标时内容中线放在 565（上沿有角标，比画面正中略低一点），没角标就放正中 540
    img = Image.new('RGB', (W, H), (0, 0, 0))
    mdt.draw_text(img, W / 2, T, mdt.spaced('共创名单'), 30, mdt.SOFT)

    def person(x, y, p, size):
        if p['role']:                                  # 主办统筹没给分工的（妲站）就空着，不替他编
            mdt.draw_text(img, x, y, p['role'], 26, mdt.DIM)
        mdt.draw_text(img, x, y + 26 + size * .9, p['name'], size, mdt.CREAM)
        if p['douyin_id']:
            mdt.draw_text(img, x, y + 26 + size * .9 + size * .5 + 24, mdt.douyin(p['douyin_id']), 24, mdt.DIM)

    person(W / 2, T + 90, first[0], 52)
    colw = 420
    for j, p in enumerate(second):
        person(W / 2 + (j - (len(second) - 1) / 2) * colw, T + 305, p, 40)
    gap = 44
    widths = [mdt.measure(n, 32) for n in letters]
    x = W / 2 - (sum(widths) + gap * (len(letters) - 1)) / 2
    mdt.draw_text(img, W / 2, T + 515, '入围来信', 26, mdt.DIM)
    for n, w in zip(letters, widths):
        mdt.draw_text(img, x + w / 2, T + 565, n, 32, mdt.CREAM)
        x += w + gap
    os.makedirs(os.path.join(HERE, '尾段'), exist_ok=True)
    p = os.path.join(HERE, '尾段', '共创名单.png' if badge else '共创名单_无角标.png'); img.save(p)
    bb = img.getbbox()
    print('共创', len(first) + len(second), '人 + 来信', len(letters), '人 →', p, '| 内容范围', bb, '上下边距', bb[1], H - bb[3], '左右', bb[0], W - bb[2])
    return p


def tail():
    """尾段：名单 LIST_SEC 秒（静音，叠角标）→ 官方落版（原声 44.1k 转 48k，60 帧转 30 帧，不叠角标）"""
    png = roster_still()
    out = os.path.join(HERE, '尾段', '抖音尾段_名单带角标_落版.mp4')
    od = float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of', 'csv=p=0', OUTRO],
                              capture_output=True, text=True).stdout.strip().strip(','))
    M = 'scale=out_color_matrix=bt709:out_range=tv'
    fc = (f'[0:v]{M},format=yuv420p,{TAG},fade=t=in:st=0:d={LIST_FADE},fade=t=out:st={LIST_SEC - LIST_FADE}:d={LIST_FADE},setsar=1[l];'
          f'[1:v]{M},format=yuva420p,{TAG}[bd];[l][bd]overlay=0:0:eof_action=repeat:format=yuv420[lb];'
          f'[2:v]scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p,setsar=1,{TAG}[o];[lb][o]concat=n=2:v=1:a=0[v];'
          f'anullsrc=r=48000:cl=stereo,atrim=0:{LIST_SEC}[sil];[2:a]aresample=48000,apad,atrim=0:{od:.6f}[oa];[sil][oa]concat=n=2:v=0:a=1[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-t', str(LIST_SEC), '-i', png, '-i', BADGE, '-i', OUTRO,
                    '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', out], check=True)
    print('→', out)


def tail_plain():
    """11-03 抖音版尾段：只有名单 LIST_SEC 秒（静音、不叠角标），不接官方落版"""
    png = roster_still(badge=False)
    out = os.path.join(HERE, '尾段', '抖音尾段_仅名单.mp4')
    M = 'scale=out_color_matrix=bt709:out_range=tv'
    fc = (f'[0:v]{M},format=yuv420p,{TAG},fade=t=in:st=0:d={LIST_FADE},fade=t=out:st={LIST_SEC - LIST_FADE}:d={LIST_FADE},setsar=1[v];'
          f'anullsrc=r=48000:cl=stereo,atrim=0:{LIST_SEC}[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-t', str(LIST_SEC), '-i', png,
                    '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', out], check=True)
    print('→', out)


def douyin_still(t=150):
    """抖音版画面检查：原片一帧 + 进度条 + 角标"""
    f = frame(t); f.alpha_composite(BarB(0).frame(t), (0, TOP)); f.alpha_composite(Image.open(BADGE).convert('RGBA'))
    p = os.path.join(HERE, '静帧', f'抖音版_{t}秒.jpg'); f.convert('RGB').save(p, quality=92); print('→', p)


def sample():
    os.makedirs(os.path.join(HERE, '小样'), exist_ok=True)
    render(os.path.join(HERE, '小样', '小样4_开头定格1秒_前20秒.mp4'), 0, 20)


def full():
    os.makedirs(os.path.join(HERE, '成品'), exist_ok=True)
    render(os.path.join(HERE, '成品', '叶间来信_整合版_带进度条_1080p30.mp4'))
    chapters()


def noopen():
    """10-31 用户：「一个无开头」——没有定格和标题，进度条从第 0 秒浮上来，章节时间就是主办统筹原来那份"""
    os.makedirs(os.path.join(HERE, '成品'), exist_ok=True)
    render(os.path.join(HERE, '成品', '叶间来信_无开头_带进度条_1080p30.mp4'), opening=False)
    chapters(0, '章节时间（无开头版、抖音版）.txt')


def douyin():
    """10-31 用户：「一个无开头+抖音角标/结尾」"""
    os.makedirs(os.path.join(HERE, '成品'), exist_ok=True)
    render(os.path.join(HERE, '成品', '叶间来信_无开头_抖音版_带角标和片尾_1080p30.mp4'), opening=False, douyin=True)


def douyin_plain():
    """11-03 用户：抖音版「去掉叠加的水印等，以及活动片尾。只需要那个片尾名单」——不叠角标、不接官方落版，正片后只接名单"""
    os.makedirs(os.path.join(HERE, '成品'), exist_ok=True)
    render(os.path.join(HERE, '成品', '叶间来信_无开头_抖音版_带共创名单_1080p30.mp4'), opening=False, douyin=True, badge=False)


if __name__ == '__main__':
    {'still': still, 'sample': sample, 'full': full, 'chapters': chapters, 'noopen': noopen,
     'roster': roster_still, 'tail': tail, 'douyin_still': douyin_still, 'douyin': douyin,
     'tail_plain': tail_plain, 'douyin_plain': douyin_plain}[sys.argv[1]]()
