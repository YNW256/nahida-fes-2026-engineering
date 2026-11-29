"""门票草案（第二轮）：中间开窗放胶片，正面机票、背面终端。
三套方案：A 叶（正面竖看、背面横看）／B 剪影（两面竖看）／C 扫描线剪影（两面竖看）。
单位：1mm = 10 个 SVG 单位。运行后在 输出/ 里生成各面 SVG 和每套方案一张总览图。"""
import base64, json, math, os, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '输出'); os.makedirs(OUT, exist_ok=True)
PATHS = json.load(open(os.path.join(HERE, '素材', '路径.json')))
SIL_FILE = os.path.join(HERE, '素材', '剪影_纯形.png')
SIL = 'data:image/png;base64,' + base64.b64encode(open(SIL_FILE, 'rb').read()).decode()
SIL_ASPECT = 1259 / 1602
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

U = 10
W, H, TEAR = 66, 150, 118
CREAM, GREEN, DEEP, MID, RULE = '#f5f7e6', '#84b403', '#35520f', '#5f8d0c', '#dbe6b8'
T_BG, T_LINE, T_HI, T_DIM = '#1b2a0d', '#3f5d18', '#cdf463', '#93bf45'
INK = 'rgba(96,150,0,.82)'          # translucent film ink
ROUND = "font-family:'Alimama FangYuanTi VF';font-variation-settings:'BEVL' 100"
PIXEL = "font-family:'Fusion Pixel 12px Mono zh-Hans','LXGW WenKai Mono',monospace"

SCHEMES = {
    'A_叶':   dict(win=dict(cx=33, cy=42, hw=23, hh=23, r=12), film='leaf', rows=3, back='landscape'),
    'B_剪影': dict(win=dict(cx=33, cy=45, hw=21, hh=26, r=19), film='sil', rows=2, back='portrait'),
    'C_扫描线': dict(win=dict(cx=33, cy=45, hw=21, hh=26, r=19), film='scan', rows=2, back='portrait'),
}

def m(v): return round(v * U, 2)

# ---------------- self-drawn parts ----------------
def seal_d(cx, cy, R):
    n, k, tx, ty = 0.315 * R, 0.33 * R, 0.043 * R, 0.145 * R; segs = []
    for q in range(4):
        a = math.radians(90 * q); c, s = math.cos(a), math.sin(a)
        rot = lambda x, y: (cx + x * c - y * s, cy + x * s + y * c)
        segs.append((rot(-n, -n - k), rot(-tx, -R + ty), rot(0, -R), rot(tx, -R + ty), rot(n, -n - k), rot(n, -n), rot(-n, -n)))
    d = 'M%.2f,%.2f' % segs[0][6]
    for c1, c2, T, c3, c4, N2, _ in segs:
        d += 'C%.2f,%.2f %.2f,%.2f %.2f,%.2f' % (*c1, *c2, *T) + 'C%.2f,%.2f %.2f,%.2f %.2f,%.2f' % (*c3, *c4, *N2)
    return d + 'Z'

def seal(cx, cy, R, fill, hollow=0.0, extra=''):
    return '<path d="%s" fill="%s" fill-rule="evenodd" %s/>' % (seal_d(cx, cy, R) + (seal_d(cx, cy, R * hollow) if hollow else ''), fill, extra)

def xmarks(x, y, n, size, pitch, fill):
    out = []
    for i in range(n):
        op = ' opacity=".35"' if i == n - 1 else ''
        out.append('<g transform="translate(%.2f,%.2f)"%s stroke="%s" stroke-width="%.2f" stroke-linecap="round">' % (x + i * pitch, y, op, fill, size * 0.2) +
                   ''.join('<path d="M%.2f,%.2f L%.2f,%.2f"/>' % (sx * size * .5, sy * size * .5, sx * size * .16, sy * size * .16) for sx in (-1, 1) for sy in (-1, 1)) + '</g>')
    return ''.join(out)

def ogee_tiles(x0, y0, x1, y1, w, fill):
    h = w / 0.776; out = []
    def tile(ox, oy):
        P = lambda u, v: '%.1f,%.1f' % (ox + u * w, oy + v * h)
        return ('M' + P(0, .5) + 'C' + P(0, .7) + ' ' + P(.27, .7) + ' ' + P(.27, .81) + 'C' + P(.42, .81) + ' ' + P(.5, .94) + ' ' + P(.5, 1) +
                'C' + P(.5, .94) + ' ' + P(.58, .81) + ' ' + P(.73, .81) + 'C' + P(.73, .7) + ' ' + P(1, .7) + ' ' + P(1, .5) +
                'C' + P(1, .3) + ' ' + P(.73, .3) + ' ' + P(.73, .19) + 'C' + P(.58, .19) + ' ' + P(.5, .06) + ' ' + P(.5, 0) +
                'C' + P(.5, .06) + ' ' + P(.42, .19) + ' ' + P(.27, .19) + 'C' + P(.27, .3) + ' ' + P(0, .3) + ' ' + P(0, .5) + 'Z')
    y = y0 - h
    while y < y1:
        x = x0 - w
        while x < x1:
            out.append(tile(x, y)); out.append(tile(x + w / 2, y + h / 2)); x += w
        y += h
    return '<path d="%s" fill="%s"/>' % (''.join(out), fill)

def barcode(x, y, w, h, fill, digits12='202610270000'):
    L = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
    R = [''.join('1' if c == '0' else '0' for c in s) for s in L]; G = [s[::-1] for s in R]
    par = ['LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL']
    d = [int(c) for c in digits12]; d.append((10 - (sum(d[0::2]) + 3 * sum(d[1::2])) % 10) % 10)
    bits = '101' + ''.join((L if par[d[0]][i] == 'L' else G)[d[1 + i]] for i in range(6)) + '01010' + ''.join(R[v] for v in d[7:]) + '101'
    mw = w / len(bits); out = []; i = 0
    while i < len(bits):
        if bits[i] == '1':
            j = i
            while j < len(bits) and bits[j] == '1': j += 1
            out.append('M%.2f,%.2f h%.2f v%.2f h%.2f Z' % (x + i * mw, y, (j - i) * mw, h, -(j - i) * mw)); i = j
        else: i += 1
    return '<path d="%s" fill="%s"/>' % (''.join(out), fill)

def leaf(L, Wd, fill, uid):
    """a leaf pointing +x: gently bent midrib, fuller upper side, alternating veins knocked out so light passes through."""
    a, b = L / 2, Wd / 2; bend = -L * .045
    def mid(t):                                   # point on the midrib, t in [-1, 1]
        u = (t + 1) / 2; return (-a + 2 * a * u, 4 * bend * u * (1 - u))
    tip = (a, 0)
    blade = ('M%.1f,0 C%.1f,%.1f %.1f,%.1f %.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,0 Z' %
             (-a, -a * .62, -b * 1.5 + bend, a * .30, -b * 1.25 + bend, *tip, a * .34, b * 1.02 + bend, -a * .5, b * 1.22 + bend, -a))
    veins = ['M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f' % (-a - 1, 0, 0, 2 * bend, a * .93, 0)]
    for i in range(11):
        t = -0.80 + i * 0.145; sgn = -1 if i % 2 == 0 else 1
        x, y = mid(t); reach = b * (1.12 if sgn < 0 else .92) * (1.0 - abs(t + .12) * .62)
        veins.append('M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f' % (x, y, x + a * .15, y + sgn * reach * .5, x + a * .33, y + sgn * reach * .9))
    return ('<mask id="lm%s"><rect x="%.0f" y="%.0f" width="%.0f" height="%.0f" fill="#000"/><path d="%s" fill="#fff"/><path d="%s" fill="none" stroke="#000" stroke-width="%.1f" stroke-linecap="round"/></mask>' % (uid, -L, -L, 2 * L, 2 * L, blade, ''.join(veins), L * .015) +
            '<path d="%s" fill="%s" mask="url(#lm%s)"/>' % (blade, fill, uid) +
            '<path d="M%.1f,0 Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>' % (-a + 1, -a - L * .05, L * .012, -a - L * .13, L * .035, fill, L * .02))

def rr_path(cx, cy, hw, hh, r, grow=0.0):
    """rounded rectangle, clockwise from the start of the top edge."""
    hw, hh, r = hw + grow, hh + grow, r + grow; x0, y0, x1, y1 = cx - hw, cy - hh, cx + hw, cy + hh
    return ('M%s,%s H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,%s H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,%s Z' %
            (m(x0 + r), m(y0), m(x1 - r), m(r), m(r), m(x1), m(y0 + r), m(y1 - r), m(r), m(r), m(x1 - r), m(y1), m(x0 + r), m(r), m(r), m(x0), m(y1 - r), m(y0 + r), m(r), m(r), m(x0 + r), m(y0)))

def rr_len(hw, hh, r, grow=0.0):
    hw, hh, r = hw + grow, hh + grow, r + grow
    return 4 * (hw + hh) - 8 * r + 2 * math.pi * r

def microtext(cx, cy, win, grow, phrase, size, fill, style, uid, weight=600):
    """one line of tiny text running all the way round the window frame; only readable up close."""
    per = rr_len(win['hw'], win['hh'], win['r'], grow); n = max(1, round(per / (len(phrase) * size * .66)))
    return ('<path id="mt%s" d="%s" fill="none"/>' % (uid, rr_path(cx, cy, win['hw'], win['hh'], win['r'], grow)) +
            '<text font-size="%s" fill="%s" font-weight="%s" style="%s"><textPath href="#mt%s" textLength="%s" lengthAdjust="spacing">%s</textPath></text>' % (m(size), fill, weight, style, uid, m(per - size * .5), phrase * n))

def card_outline(w, h, tear, vertical_tear):
    r, n = 3.2, 2.2; t = tear
    if not vertical_tear:
        return ('M%s,0 H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 0 %s,%s V%s A%s,%s 0 0 1 %s,%s H%s A%s,%s 0 0 1 0,%s V%s A%s,%s 0 0 0 0,%s V%s A%s,%s 0 0 1 %s,0 Z' %
                (m(r), m(w - r), m(r), m(r), m(w), m(r), m(t - n), m(n), m(n), m(w), m(t + n), m(h - r), m(r), m(r), m(w - r), m(h), m(r), m(r), m(r), m(h - r), m(t + n), m(n), m(n), m(t - n), m(r), m(r), m(r), m(r)))
    return ('M%s,0 H%s A%s,%s 0 0 0 %s,0 H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,%s H%s A%s,%s 0 0 0 %s,%s H%s A%s,%s 0 0 1 0,%s V%s A%s,%s 0 0 1 %s,0 Z' %
            (m(r), m(t - n), m(n), m(n), m(t + n), m(w - r), m(r), m(r), m(w), m(r), m(h - r), m(r), m(r), m(w - r), m(h), m(t + n), m(n), m(n), m(t - n), m(h), m(r), m(r), m(r), m(h - r), m(r), m(r), m(r), m(r)))

def txt(x, y, s, size, fill, style=ROUND, weight=500, anchor='start', ls=0, extra=''):
    return '<text x="%s" y="%s" font-size="%s" fill="%s" font-weight="%s" text-anchor="%s" letter-spacing="%s" style="%s" %s>%s</text>' % (m(x), m(y), m(size), fill, weight, anchor, m(ls), style, extra, s)

# ---------------- film, in window-centred coordinates as seen from the front ----------------
_mask = None
def sil_cover(x, y, box, cell):
    """share of a cell (centre x,y in mm, window-centred) covered by the silhouette placed in box=(x0,y0,w,h)."""
    global _mask
    if _mask is None: _mask = Image.open(SIL_FILE).getchannel('A')
    x0, y0, w, h = box; sx = _mask.width / w; sy = _mask.height / h
    l, t, r, b = (x - cell / 2 - x0) * sx, (y - cell / 2 - y0) * sy, (x + cell / 2 - x0) * sx, (y + cell / 2 - y0) * sy
    if r <= 0 or b <= 0 or l >= _mask.width or t >= _mask.height: return 0.0
    c = _mask.crop((int(max(l, 0)), int(max(t, 0)), int(min(r, _mask.width)), int(min(b, _mask.height))))
    if c.width == 0 or c.height == 0: return 0.0
    full = (r - l) * (b - t); return sum(c.getdata()) / 255.0 / full

def film(kind, win, uid):
    hw, hh = win['hw'] + 4, win['hh'] + 4
    g = ['<radialGradient id="tint%s" cx="0" cy="0" r="%s" gradientUnits="userSpaceOnUse"><stop offset=".5" stop-color="#84b403" stop-opacity="0"/><stop offset="1" stop-color="#6f9f00" stop-opacity=".30"/></radialGradient>' % (uid, m(max(hw, hh) + 7)),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#tint%s)"/>' % (m(-hw), m(-hh), m(2 * hw), m(2 * hh), uid)]
    if kind == 'leaf':          # everything lies along the up-right diagonal, so the flipped-and-turned back reads the same way
        g.append('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s" stroke-linecap="round" opacity=".7"/>' % (m(-20.5), m(20.5), m(-14), m(15.5), m(-9.6), m(9.4), INK, m(.5), m(1.4), m(1.9)))
        g.append('<g transform="translate(%s,%s) rotate(-45)">%s</g>' % (m(3.4), m(-3.4), leaf(m(26), m(11.5), INK, uid)))
        for (x, y, r) in ((-5, -15.5, 1.9), (15.5, 5, 1.9), (-14.5, -4.5, 1.1), (4.5, 14.5, 1.1), (-17, -13, .6), (13, 17, .6)):
            g.append(seal(m(x), m(y), m(r), INK, hollow=.42 if r > 1 else 0, extra='opacity=".8"'))
        return ''.join(g)
    hgt = 39.0; box = (-6.0, -9.6, hgt * SIL_ASPECT, hgt)        # she stands at the window's lower right, facing the sky
    if kind == 'sil':
        g.append('<image href="%s" x="%s" y="%s" width="%s" height="%s" opacity=".9"/>' % (SIL, m(box[0]), m(box[1]), m(box[2]), m(box[3])))
    else:                       # the same silhouette drawn as screen scan lines: each line runs exactly across her outline
        global _mask
        if _mask is None: _mask = Image.open(SIL_FILE).getchannel('A')
        pitch, thick, step = 1.12, .7, .08; d = []; y = box[1] + pitch * .5
        while y < hh:
            iy = int((y - box[1]) / box[3] * _mask.height); runs = []; start = None
            if 0 <= iy < _mask.height:
                n = int(box[2] / step)
                for i in range(n + 1):
                    ix = min(_mask.width - 1, int(i * step / box[2] * _mask.width)); on = i < n and _mask.getpixel((ix, iy)) > 127
                    if on and start is None: start = i * step
                    if not on and start is not None: runs.append([start, i * step]); start = None
            merged = []
            for r_ in runs:
                if merged and r_[0] - merged[-1][1] < .28: merged[-1][1] = r_[1]
                else: merged.append(r_)
            for a_, b_ in merged:
                if b_ - a_ >= .45: d.append('M%s,%s h%s a%s,%s 0 0 1 0,%s h%s a%s,%s 0 0 1 0,%s Z' % (m(box[0] + a_ + thick / 2), m(y - thick / 2), m(max(b_ - a_ - thick, 0.01)), m(thick / 2), m(thick / 2), m(thick), m(-max(b_ - a_ - thick, 0.01)), m(thick / 2), m(thick / 2), m(-thick)))
            y += pitch
        g.append('<path d="%s" fill="rgba(62,110,0,.92)"/>' % ''.join(d))
    for (x, y, r) in ((-12.5, -14.5, 1.8), (-5.5, -21, 1.2), (-16, -5.5, .95)):
        g.append(seal(m(x), m(y), m(r), INK, hollow=.42, extra='opacity=".8"'))
    return ''.join(g)

def film_layer(sc, uid, cx, cy, view):
    """view: 'front', 'back' (flipped left-right) or 'back-turned' (flipped, then the card turned a quarter clockwise)."""
    mat = {'front': '1,0,0,1', 'back': '-1,0,0,1', 'back-turned': '0,-1,-1,0'}[view]
    return '<g clip-path="url(#film%s)"><g transform="translate(%s,%s) matrix(%s,0,0)">%s</g></g>' % (uid, m(cx), m(cy), mat, film(sc['film'], sc['win'], uid))

# ---------------- face 1: boarding pass (portrait, front) ----------------
def face_boarding(name):
    sc = SCHEMES[name]; win = sc['win']; cx, cy = win['cx'], win['cy']; uid = 'b' + sc['film']
    outline = card_outline(W, H, TEAR, False); wp = rr_path(cx, cy, win['hw'], win['hh'], win['r'])
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s">' % (m(W), m(H), m(W), m(H)),
         '<defs><clipPath id="film%s"><path d="%s"/></clipPath><clipPath id="card%s"><path d="%s"/></clipPath><clipPath id="stub%s"><rect x="0" y="%s" width="%s" height="%s"/></clipPath></defs>' % (uid, wp, uid, outline, uid, m(TEAR), m(W), m(H - TEAR)),
         film_layer(sc, uid, cx, cy, 'front'),
         '<path d="%s %s" fill="%s" fill-rule="evenodd"/>' % (outline, wp, CREAM), '<g clip-path="url(#card%s)">' % uid,
         '<g clip-path="url(#stub%s)"><rect x="0" y="%s" width="%s" height="%s" fill="#e6eec8"/>%s</g>' % (uid, m(TEAR), m(W), m(H - TEAR), ogee_tiles(0, m(TEAR), m(W), m(H), m(6.4), '#f1f6dc'))]
    # header
    k = m(9.6) / PATHS['wordmark']['h']
    s.append('<path d="%s" fill="%s" fill-rule="evenodd" transform="translate(%s,%s) scale(%.5f)"/>' % (PATHS['wordmark']['d'], GREEN, m(6), m(3.9), k))
    s.append(txt(60, 7.9, 'BOARDING PASS', 2.55, DEEP, weight=650, anchor='end', ls=.34))
    s.append(txt(60, 12.0, '登机牌 · 入场凭证', 2.15, GREEN, weight=500, anchor='end', ls=.12))
    s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(6), m(14.75), m(60), GREEN, m(.28)))
    # porthole frame on the paper: a hairline, then a ring of tiny text
    s.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (rr_path(cx, cy, win['hw'], win['hh'], win['r'], 1.5), GREEN, m(.3)))
    s.append(microtext(cx, cy, win, 2.25, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026 + HAPPY BIRTHDAY NAHIDA + 10.27 + ', 1.05, MID, ROUND, uid))
    # route
    yb = cy + win['hh']
    s.append(txt(6, yb + 7.6, 'FROM', 1.75, GREEN, weight=600, ls=.3)); s.append(txt(60, yb + 7.6, 'TO', 1.75, GREEN, weight=600, anchor='end', ls=.3))
    s.append(txt(5.6, yb + 17.4, 'SMR', 10.6, GREEN, weight=700, ls=.1)); s.append(txt(60.3, yb + 17.4, 'ETH', 10.6, GREEN, weight=700, anchor='end', ls=.1))
    s.append('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s" stroke-linecap="round"/>' % (m(29.4), m(yb + 14.0), m(33.2), m(yb + 8.6), m(36.4), m(yb + 11.6), MID, m(.3), m(.9), m(1.0)))
    s.append('<g transform="translate(%s,%s) rotate(38)">%s</g>' % (m(37.7), m(yb + 12.6), leaf(m(4.8), m(2.3), MID, uid + 'r')))
    s.append(txt(6, yb + 21.9, '须弥 SUMERU', 2.05, DEEP, ls=.1)); s.append(txt(60, yb + 21.9, '地球 EARTH', 2.05, DEEP, anchor='end', ls=.1))
    s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(6), m(yb + 25.4), m(60), GREEN, m(.2), m(.8), m(.8)))
    # fields
    rows = [('PASSENGER 旅客', '旅行者', 'FLIGHT 航班', 'NHD1027'), ('DATE 日期', '2026.10.24', 'GATE 登机口', '04'), ('SEAT 座位', '靠窗', 'ADMIT 人数', '01')][:sc['rows']]
    y0 = yb + 29.9
    for i, (l1, v1, l2, v2) in enumerate(rows):
        y = y0 + i * 7.9
        s.append(txt(6, y, l1, 1.6, GREEN, weight=600, ls=.12)); s.append(txt(6, y + 4.0, v1, 3.0, DEEP, weight=600, ls=.06))
        s.append(txt(25.5, y, l2, 1.6, GREEN, weight=600, ls=.12)); s.append(txt(25.5, y + 4.0, v2, 3.0, DEEP, weight=600, ls=.06))
    # arrival stamp circle: the venue stamps its city here
    sy = (y0 - 2.2 + y0 + (len(rows) - 1) * 7.9 + 5.2) / 2; sr = 8.6 if len(rows) == 3 else 7.6
    s.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(50.6), m(sy), m(sr), GREEN, m(.22), m(.9), m(.9)))
    s.append(seal(m(50.6), m(sy - 1.0), m(2.3), RULE, hollow=.42)); s.append(txt(50.6, sy + 4.7, 'ARRIVAL', 1.35, '#b9cf7a', weight=600, anchor='middle', ls=.22))
    # tear line and stub
    s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(2.6), m(TEAR), m(W - 2.6), MID, m(.18), m(1), m(1)))
    s.append(barcode(m(6), m(123.4), m(38), m(10.6), DEEP)); s.append(txt(6, 137.9, 'NHD-2026-1027', 2.0, DEEP, weight=600, ls=.36))
    s.append(seal(m(53.2), m(128.7), m(5.3), GREEN, hollow=.44)); s.append(seal(m(53.2), m(128.7), m(1.25), GREEN))
    s.append(txt(53.2, 137.9, 'SMR · ETH', 1.5, MID, weight=600, anchor='middle', ls=.2))
    s.append(txt(6, 143.4, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 1.52, MID, weight=600, ls=.13))
    s.append('<path d="M%s,%s H%s M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(6), m(144.75), m(44), m(6), m(145.45), m(44), MID, m(.1)))
    s.append(xmarks(m(48.4), m(143.0), 5, m(1.9), m(2.75), MID))
    s.append('</g></svg>')
    return ''.join(s)

# ---------------- face 2: terminal (back) ----------------
BIN = '01001110 01000001 01001000 01001001 01000100 01000001 '      # "NAHIDA" in ASCII
def term_lines(wide):
    ev = [('o', '  EVENT  旅叶知微 第四届纳西妲生日会')] if wide else [('o', '  EVENT  旅叶知微'), ('o', '         第四届纳西妲生日会')]
    return ([('p', '> login --pass NHD-2026-1027'), ('ok', '  ACCESS GRANTED'), ('p', '> cat ticket.txt')] + ev +
            [('o', '  DATE   2026.10.24'), ('o', '  ROUTE  SMR -> ETH'), ('o', '  ADMIT  1'), ('p', '> ls ./for_you'), ('o', '  joy.ost  leaf.sav  wish.txt'), ('c', '> ')])

def term_text(lines, x0, y0, fs, lh):
    s = []
    for i, (k, t) in enumerate(lines):
        y = y0 + i * lh
        if k == 'ok':
            s.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (m(x0 + fs - .5), m(y - fs * .86), m(7 * fs + 1), m(fs * 1.12), T_HI)); s.append(txt(x0, y, t.replace(' ', '&#160;'), fs, T_BG, style=PIXEL))
        else:
            s.append(txt(x0, y, t.replace(' ', '&#160;'), fs, T_HI if k in ('p', 'c') else T_DIM, style=PIXEL))
        if k == 'c': s.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (m(x0 + fs), m(y - fs * .86), m(fs * .55), m(fs * 1.05), T_HI))
    return ''.join(s)

def term_open(sc, uid, lw, lh, outline, wp, cx, cy, view):
    return ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s">' % (m(lw), m(lh), m(lw), m(lh)),
            '<defs><clipPath id="film%s"><path d="%s"/></clipPath><clipPath id="card%s"><path d="%s"/></clipPath>' % (uid, wp, uid, outline),
            '<radialGradient id="vg%s" cx=".5" cy=".5" r=".75"><stop offset=".5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".32"/></radialGradient>' % uid,
            '<pattern id="scan%s" width="%s" height="%s" patternUnits="userSpaceOnUse"><rect width="%s" height="%s" fill="#000" opacity=".16"/></pattern></defs>' % (uid, m(1), m(.62), m(1), m(.26)),
            film_layer(sc, uid, cx, cy, view),
            '<path d="%s %s" fill="%s" fill-rule="evenodd"/>' % (outline, wp, T_BG), '<path d="%s %s" fill="url(#scan%s)" fill-rule="evenodd"/>' % (outline, wp, uid),
            '<path d="%s %s" fill="url(#vg%s)" fill-rule="evenodd"/>' % (outline, wp, uid), '<g clip-path="url(#card%s)">' % uid]

def bezel(cx, cy, win, uid):
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (rr_path(cx, cy, win['hw'], win['hh'], win['r'], 1.5), T_HI, m(.26)) +
            microtext(cx, cy, win, 2.3, BIN, 1.15, T_DIM, PIXEL, uid, weight=400) +
            '<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (rr_path(cx, cy, win['hw'], win['hh'], win['r'], 3.6), T_LINE, m(.5)))

def face_terminal_landscape(name):
    """back of scheme A: flip the card, turn it a quarter clockwise, and read it sideways."""
    sc = SCHEMES[name]; win = dict(sc['win']); win['hw'], win['hh'] = sc['win']['hh'], sc['win']['hw']
    LW, LH = H, W; cx, cy = H - sc['win']['cy'], W - sc['win']['cx']; tear = H - TEAR; uid = 'tl' + sc['film']
    outline = card_outline(LW, LH, tear, True); wp = rr_path(cx, cy, win['hw'], win['hh'], win['r'])
    s = term_open(sc, uid, LW, LH, outline, wp, cx, cy, 'back-turned'); s.append(bezel(cx, cy, win, uid))
    s.append(txt(5.2, 15.4, 'ADMIT', 6.4, T_HI, style=PIXEL)); s.append(txt(5.2, 22.6, 'ONE', 6.4, T_HI, style=PIXEL))
    s.append(txt(5.2, 28.4, '入场凭证 · 一人一票', 2.2, T_DIM, style=PIXEL))
    s.append(barcode(m(5.2), m(39.2), m(21.6), m(8.4), T_HI)); s.append(txt(5.2, 51.6, 'NHD-2026-1027', 2.2, T_DIM, style=PIXEL, ls=.1))
    s.append(xmarks(m(6.2), m(57.6), 5, m(1.8), m(2.7), T_DIM))
    s.append('<path d="M%s,%s V%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(tear), m(2.6), m(LH - 2.6), T_DIM, m(.18), m(1), m(1)))
    k = m(3.5) / PATHS['akasha']['h']
    s.append('<path d="%s" fill="%s" fill-rule="evenodd" transform="translate(%s,%s) scale(%.5f)"/>' % (PATHS['akasha']['d'], T_HI, m(37.2), m(7.4), k))
    s.append(txt(37.2, 10.4, '&#160;&#160;&#160;AKASHA TERMINAL v4.0', 2.6, T_HI, style=PIXEL))
    s.append(term_text(term_lines(False), 37.2, 14.35, 2.6, 3.95))
    s.append(txt(37.2, 61.9, '本活动为非营利性玩家同人企划，与「原神」官方无关', 1.55, '#6f9230', style=PIXEL))
    s.append('<g transform="translate(%s,%s) rotate(90)">%s</g>' % (m(141.6), m(9.2), txt(0, 0, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 1.55, T_DIM, weight=600, ls=.2)))
    s.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (m(144.6), m(58.6), m(.75), T_HI)); s.append(txt(143.2, 59.15, 'PWR', 1.5, T_DIM, style=PIXEL, anchor='end'))
    s.append('</g></svg>')
    return ''.join(s)

def face_terminal_portrait(name):
    """back of schemes B and C: flip the card left-right and keep reading it upright."""
    sc = SCHEMES[name]; win = sc['win']; cx, cy = W - win['cx'], win['cy']; uid = 'tp' + sc['film']
    outline = card_outline(W, H, TEAR, False); wp = rr_path(cx, cy, win['hw'], win['hh'], win['r'])
    s = term_open(sc, uid, W, H, outline, wp, cx, cy, 'back'); s.append(bezel(cx, cy, win, uid))
    k = m(4.2) / PATHS['akasha']['h']
    s.append('<path d="%s" fill="%s" fill-rule="evenodd" transform="translate(%s,%s) scale(%.5f)"/>' % (PATHS['akasha']['d'], T_HI, m(6), m(6.5), k))
    s.append(txt(11.2, 10.2, 'AKASHA TERMINAL', 3.0, T_HI, style=PIXEL)); s.append(txt(60, 10.2, 'v4.0', 3.0, T_DIM, style=PIXEL, anchor='end'))
    s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(6), m(13.6), m(60), T_LINE, m(.3)))
    yb = cy + win['hh']
    s.append(term_text(term_lines(True), 6, yb + 9.6, 2.6, 3.86))
    s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(2.6), m(TEAR), m(W - 2.6), T_DIM, m(.18), m(1), m(1)))
    s.append(txt(6, 129.4, 'ADMIT ONE', 5.6, T_HI, style=PIXEL)); s.append(txt(6, 134.9, '入场凭证 · 一人一票', 2.2, T_DIM, style=PIXEL))
    s.append(barcode(m(38.4), m(123.6), m(21.6), m(8.2), T_HI)); s.append(txt(60, 135.2, 'NHD-2026-1027', 2.0, T_DIM, style=PIXEL, anchor='end'))
    s.append(xmarks(m(7), m(140.4), 5, m(1.8), m(2.7), T_DIM)); s.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (m(59.2), m(140.4), m(.75), T_HI)); s.append(txt(57.8, 140.95, 'PWR', 1.5, T_DIM, style=PIXEL, anchor='end'))
    s.append(txt(6, 146.2, '本活动为非营利性玩家同人企划，与「原神」官方无关', 1.55, '#6f9230', style=PIXEL))
    s.append('</g></svg>')
    return ''.join(s)

def render(html, png, w, h):
    tmp = os.path.join(OUT, '_tmp.html'); open(tmp, 'w', encoding='utf-8').write(html)
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--screenshot=' + png, '--window-size=%d,%d' % (w, h), 'file://' + tmp], check=True, capture_output=True, timeout=180)
    os.remove(tmp)

def sheet(name, items, w, h):
    sky = 'background:linear-gradient(180deg,#5aa4e6 0%,#8cc3f0 45%,#cfe8fb 100%);'
    clouds = ''.join('<div style="position:absolute;left:%d%%;top:%d%%;width:%d%%;height:%d%%;border-radius:50%%;background:#fff;opacity:%.2f;filter:blur(%dpx)"></div>' % c for c in
                     [(-6, 62, 55, 30, .85, 70), (34, 74, 62, 28, .8, 80), (70, 60, 50, 32, .85, 75), (8, 14, 30, 12, .42, 60), (62, 20, 34, 13, .38, 60)])
    cards = ''.join('<div style="position:absolute;left:%dpx;top:%dpx">%s</div>' % (x, y, svg) for svg, x, y in items)
    png = os.path.join(OUT, name + '.png')
    render('<!doctype html><meta charset="utf-8"><body style="margin:0;width:%dpx;height:%dpx;position:relative;overflow:hidden;%s">%s%s</body>' % (w, h, sky, clouds, cards), png, w, h)
    Image.open(png).convert('RGB').save(os.path.join(OUT, name + '.jpg'), quality=92); os.remove(png)

if __name__ == '__main__':
    for f in os.listdir(OUT):
        if f.endswith(('.svg', '.png', '.jpg')): os.remove(os.path.join(OUT, f))
    for name, sc in SCHEMES.items():
        front = face_boarding(name); back = face_terminal_landscape(name) if sc['back'] == 'landscape' else face_terminal_portrait(name)
        open(os.path.join(OUT, name + '_正面机票.svg'), 'w', encoding='utf-8').write(front); open(os.path.join(OUT, name + '_背面终端.svg'), 'w', encoding='utf-8').write(back)
        if sc['back'] == 'landscape': sheet('方案' + name, [(front, 150, 150), (back, 960, 570)], 2610, 1800)
        else: sheet('方案' + name, [(front, 150, 150), (back, 960, 150)], 1770, 1800)
    print('ok', sorted(os.listdir(OUT)))
