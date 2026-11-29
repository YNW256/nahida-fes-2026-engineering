"""门票的另外四个概念（预览用）：D 明信片（窗是邮票）／E 花窗（窗是尖拱）／F 合影卡（大窗）／G 电影胶片（窗是一格）。
复用 make_ticket.py 里自己画的零件。运行后在 输出/ 里生成各面 SVG 和每个概念一张总览图。"""
import json, math, os
import make_ticket as T
from make_ticket import m, txt, seal, seal_d, xmarks, barcode, rr_path, PATHS, SIL, SIL_ASPECT, CREAM, GREEN, DEEP, MID, RULE, T_BG, T_LINE, T_HI, T_DIM, ROUND, PIXEL, INK

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = T.OUT
KAI = "font-family:'LXGW WenKai','Kaiti SC',serif"
SERIF = "font-family:'LXGW Neo ZhiSong Plus','Songti SC',serif"
PAPER_D = '#22361a'          # dark paper for backs
IVORY = '#eef3d8'

if 'signature' not in PATHS:                      # the handwritten "Nahida", taken from the user's own vector source
    items = {}
    for line in open(os.path.join(HERE, '..', '素材_矢量', '贴纸设计', '_原始数据.txt'), encoding='utf-8'):
        if line.startswith('LEAVES '):
            for it in json.loads(line[7:])['items']: items[it['path']] = it
    cs = [c for p in ('4/12/0', '4/12/1', '4/12/2') for c in items[p]['curves']]
    xs = [v for c in cs for v in c['p'][0::2]]; ys = [v for c in cs for v in c['p'][1::2]]; x0, y0 = min(xs), min(ys); d = []
    for c in cs:
        q = c['p']; d.append('M%.2f,%.2f' % (q[0] - x0, q[1] - y0))
        for i in range(2, len(q), 6): d.append('C' + ' '.join('%.2f,%.2f' % (q[i + k] - x0, q[i + k + 1] - y0) for k in (0, 2, 4)))
        if c['z']: d.append('Z')
    PATHS['signature'] = {'w': max(xs) - x0, 'h': max(ys) - y0, 'd': ''.join(d)}

def mark(key, x, y, width, fill, extra=''):
    k = m(width) / PATHS[key]['w']
    return '<path d="%s" fill="%s" fill-rule="evenodd" transform="translate(%s,%s) scale(%.5f)" %s/>' % (PATHS[key]['d'], fill, m(x), m(y), k, extra)

def svg_open(w, h): return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s">' % (m(w), m(h), m(w), m(h))

def film_group(uid, wp, cx, cy, content, mirror):
    return ('<defs><clipPath id="f%s"><path d="%s"/></clipPath></defs><g clip-path="url(#f%s)"><g transform="translate(%s,%s) matrix(%s,0,0,1,0,0)">%s</g></g>' % (uid, wp, uid, m(cx), m(cy), -1 if mirror else 1, content))

def tint(uid, r, strength=.3):
    return ('<radialGradient id="tn%s" cx="0" cy="0" r="%s" gradientUnits="userSpaceOnUse"><stop offset=".5" stop-color="#84b403" stop-opacity="0"/><stop offset="1" stop-color="#6f9f00" stop-opacity="%s"/></radialGradient>' % (uid, m(r), strength) +
            '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#tn%s)"/>' % (m(-r), m(-r), m(2 * r), m(2 * r), uid))

def sil_img(x, y, hgt, op=.9): return '<image href="%s" x="%s" y="%s" width="%s" height="%s" opacity="%s"/>' % (SIL, m(x), m(y), m(hgt * SIL_ASPECT), m(hgt), op)
def sparkles(pts): return ''.join(seal(m(x), m(y), m(r), INK, hollow=.42 if r > 1 else 0, extra='opacity=".8"') for x, y, r in pts)

def ogee_pair(x0, y0, x1, y1, w):
    h = w / 0.776; A, B = [], []
    def tile(ox, oy):
        P = lambda u, v: '%.1f,%.1f' % (ox + u * w, oy + v * h)
        return ('M' + P(0, .5) + 'C' + P(0, .7) + ' ' + P(.27, .7) + ' ' + P(.27, .81) + 'C' + P(.42, .81) + ' ' + P(.5, .94) + ' ' + P(.5, 1) + 'C' + P(.5, .94) + ' ' + P(.58, .81) + ' ' + P(.73, .81) + 'C' + P(.73, .7) + ' ' + P(1, .7) + ' ' + P(1, .5) +
                'C' + P(1, .3) + ' ' + P(.73, .3) + ' ' + P(.73, .19) + 'C' + P(.58, .19) + ' ' + P(.5, .06) + ' ' + P(.5, 0) + 'C' + P(.5, .06) + ' ' + P(.42, .19) + ' ' + P(.27, .19) + 'C' + P(.27, .3) + ' ' + P(0, .3) + ' ' + P(0, .5) + 'Z')
    y = y0 - h
    while y < y1:
        x = x0 - w
        while x < x1: A.append(tile(x, y)); B.append(tile(x + w / 2, y + h / 2)); x += w
        y += h
    return ''.join(A), ''.join(B)

def tear_h(y, w, col): return '<path d="M%s,%s H%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(2.6), m(y), m(w - 2.6), col, m(.18), m(1), m(1))
def tear_v(x, h, col): return '<path d="M%s,%s V%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(x), m(2.6), m(h - 2.6), col, m(.18), m(1), m(1))

# =============== D 明信片：窗是一枚邮票 ===============
def stamp_path(x0, y0, w, h, nx, ny, r):
    """a postage-stamp outline: rectangle with round bites along every edge."""
    px, py = w / nx, h / ny; d = ['M%s,%s' % (m(x0), m(y0))]
    for i in range(nx): c = x0 + (i + .5) * px; d.append('H%s A%s,%s 0 0 0 %s,%s' % (m(c - r), m(r), m(r), m(c + r), m(y0)))
    d.append('H%s' % m(x0 + w))
    for j in range(ny): c = y0 + (j + .5) * py; d.append('V%s A%s,%s 0 0 0 %s,%s' % (m(c - r), m(r), m(r), m(x0 + w), m(c + r)))
    d.append('V%s' % m(y0 + h))
    for i in range(nx): c = x0 + w - (i + .5) * px; d.append('H%s A%s,%s 0 0 0 %s,%s' % (m(c + r), m(r), m(r), m(c - r), m(y0 + h)))
    d.append('H%s' % m(x0))
    for j in range(ny): c = y0 + h - (j + .5) * py; d.append('V%s A%s,%s 0 0 0 %s,%s' % (m(c + r), m(r), m(r), m(x0), m(c - r)))
    return ''.join(d) + 'Z'

D_W, D_H, D_TEAR = 150, 66, 28
D_ST = dict(x=106, y=9, w=36, h=44)
def d_film(uid):
    return tint(uid, 34) + sil_img(-9.5, -9.5, 37) + sparkles([(-11, -14, 1.7), (-5, -19.5, 1.1), (-14, -5, .9)])

def stripes(uid, c1, c2):
    return ('<pattern id="st%s" width="%s" height="%s" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><rect width="%s" height="%s" fill="%s"/><rect x="%s" width="%s" height="%s" fill="%s"/></pattern>' %
            (uid, m(7.2), m(7.2), m(1.8), m(7.2), c1, m(3.6), m(1.8), m(7.2), c2))

def face_d_front():
    uid = 'df'; st = D_ST; cx, cy = st['x'] + st['w'] / 2, st['y'] + st['h'] / 2
    outline = T.card_outline(D_W, D_H, D_TEAR, True); wp = stamp_path(st['x'], st['y'], st['w'], st['h'], 12, 15, 1.0)
    s = [svg_open(D_W, D_H), film_group(uid, wp, cx, cy, d_film(uid), False),
         '<defs><clipPath id="c%s"><path d="%s"/></clipPath><clipPath id="b%s"><path clip-rule="evenodd" d="%s %s"/></clipPath><clipPath id="s%s"><rect width="%s" height="%s"/></clipPath>%s</defs>' % (uid, outline, uid, outline, rr_path(D_W / 2, D_H / 2, D_W / 2 - 2.4, D_H / 2 - 2.4, 1.6), uid, m(D_TEAR), m(D_H), stripes(uid, GREEN, '#b9d46a')),
         '<path d="%s %s" fill="%s" fill-rule="evenodd"/>' % (outline, wp, CREAM), '<g clip-path="url(#c%s)">' % uid,
         '<g clip-path="url(#s%s)"><rect width="%s" height="%s" fill="#e6eec8"/>%s</g>' % (uid, m(D_TEAR), m(D_H), T.ogee_tiles(0, 0, m(D_TEAR), m(D_H), m(6.4), '#f1f6dc')),
         '<rect width="%s" height="%s" fill="url(#st%s)" clip-path="url(#b%s)"/>' % (m(D_W), m(D_H), uid, uid)]
    # stub
    s.append(seal(m(15.2), m(15.6), m(5.2), GREEN, hollow=.44)); s.append(seal(m(15.2), m(15.6), m(1.2), GREEN))
    s.append(txt(15.2, 27.6, '入场凭证', 2.5, DEEP, weight=600, anchor='middle', ls=.2)); s.append(txt(15.2, 31.4, 'ADMIT ONE', 1.55, GREEN, weight=600, anchor='middle', ls=.28))
    s.append(barcode(m(6.6), m(36.6), m(17.2), m(8.6), DEEP)); s.append(txt(15.2, 48.6, 'NHD-2026-1027', 1.45, DEEP, weight=600, anchor='middle', ls=.16))
    s.append(xmarks(m(9.7), m(55.4), 5, m(1.8), m(2.75), MID)); s.append(tear_v(D_TEAR, D_H, MID))
    # header, postmark
    s.append(mark('wordmark', 34, 7.6, 12.4, GREEN)); s.append(txt(49.5, 12.2, 'POST CARD', 2.5, DEEP, weight=650, ls=.34)); s.append(txt(49.5, 16.3, '明信片 · 入场凭证', 2.0, GREEN, ls=.12))
    px, py = 92.5, 15.2
    s.append('<g opacity=".8" fill="none" stroke="%s"><circle cx="%s" cy="%s" r="%s" stroke-width="%s"/><circle cx="%s" cy="%s" r="%s" stroke-width="%s"/>' % (DEEP, m(px), m(py), m(7.6), m(.3), m(px), m(py), m(5.0), m(.18)) +
             ''.join('<path d="M%s,%s q%s,%s %s,0 t%s,0 t%s,0 t%s,0" stroke-width="%s"/>' % (m(72.2), m(py - 4.5 + i * 3), m(1.45), m(-1.5), m(2.9), m(2.9), m(2.9), m(2.9), m(.26)) for i in range(4)) + '</g>')
    s.append('<path id="pmt" d="M%s,%s A%s,%s 0 0 1 %s,%s" fill="none"/><path id="pmb" d="M%s,%s A%s,%s 0 0 0 %s,%s" fill="none"/>' % (m(px - 5.55), m(py), m(5.55), m(5.55), m(px + 5.55), m(py), m(px - 6.75), m(py), m(6.75), m(6.75), m(px + 6.75), m(py)))
    s.append('<text font-size="%s" fill="%s" opacity=".8" font-weight="600" letter-spacing="%s" style="%s" text-anchor="middle"><textPath href="#pmt" startOffset="50%%">SUMERU</textPath></text>' % (m(1.35), DEEP, m(.3), ROUND))
    s.append('<text font-size="%s" fill="%s" opacity=".8" font-weight="600" letter-spacing="%s" style="%s" text-anchor="middle"><textPath href="#pmb" startOffset="50%%">须 弥</textPath></text>' % (m(1.35), DEEP, m(.3), ROUND))
    s.append(txt(px, py - .9, '2026', 1.35, DEEP, weight=600, anchor='middle', ls=.14, extra='opacity=".8"')); s.append(txt(px, py + 2.1, '10.24', 2.3, DEEP, weight=700, anchor='middle', ls=.06, extra='opacity=".8"'))
    # the letter
    for y in (32.2, 39.7, 47.2): s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(34), m(y), m(100), RULE, m(.22)))
    s.append(txt(34, 30.0, '致 旅行者：', 3.5, DEEP, style=KAI)); s.append(txt(41, 37.5, '见字如面。十月二十四日，', 3.5, DEEP, style=KAI)); s.append(txt(34, 45.0, '在你的城市见。', 3.5, DEEP, style=KAI))
    s.append(mark('signature', 73.5, 42.2, 25, GREEN))
    s.append(txt(34, 59.6, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 1.5, MID, weight=600, ls=.13)); s.append(xmarks(m(88.6), m(59.1), 5, m(1.8), m(2.75), MID))
    # the box the stamp sits in
    s.append('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(st['x'] - 2.2), m(st['y'] - 2.2), m(st['w'] + 4.4), m(st['h'] + 4.4), GREEN, m(.2), m(.8), m(.8)))
    s.append(txt(cx, st['y'] + st['h'] + 6.2, 'SMR · ETH', 1.5, MID, weight=600, anchor='middle', ls=.24))
    s.append('</g></svg>'); return ''.join(s)

def face_d_back():
    uid = 'db'; st = D_ST; cx, cy = D_W - (st['x'] + st['w'] / 2), st['y'] + st['h'] / 2; tear = D_W - D_TEAR
    front = T.card_outline(D_W, D_H, D_TEAR, True)
    wp = stamp_path(D_W - st['x'] - st['w'], st['y'], st['w'], st['h'], 12, 15, 1.0)
    s = [svg_open(D_W, D_H), film_group(uid, wp, cx, cy, d_film(uid), True),
         '<defs><clipPath id="c%s"><path transform="translate(%s,0) scale(-1,1)" d="%s"/></clipPath><mask id="w%s"><rect width="%s" height="%s" fill="#fff"/><path d="%s" fill="#000"/></mask></defs>' % (uid, m(D_W), front, uid, m(D_W), m(D_H), wp),
         '<g mask="url(#w%s)"><g clip-path="url(#c%s)">' % (uid, uid), '<rect width="%s" height="%s" fill="%s"/>' % (m(D_W), m(D_H), PAPER_D), T.ogee_tiles(0, 0, m(D_W), m(D_H), m(7.4), '#293f1e')]
    s.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (stamp_path(D_W - st['x'] - st['w'] - 2.2, st['y'] - 2.2, st['w'] + 4.4, st['h'] + 4.4, 12, 15, 1.0), '#5f8d0c', m(.22)))
    s.append(mark('wordmark', 58.5, 11.5, 43, IVORY)); s.append(txt(80, 52.2, '2026 第四届纳西妲生日会', 3.0, IVORY, weight=500, anchor='middle', ls=.3))
    s.append('<path d="M%s,%s H%s M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(54), m(55.4), m(106), m(54), m(56.1), m(106), '#93bf45', m(.12)))
    s.append(txt(80, 60.0, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 1.5, '#93bf45', weight=600, anchor='middle', ls=.16))
    s.append(tear_v(tear, D_H, '#93bf45')); sx = (tear + D_W) / 2
    s.append(seal(m(sx), m(16), m(5.2), IVORY, hollow=.44)); s.append(seal(m(sx), m(16), m(1.2), IVORY))
    s.append(txt(sx, 28, 'ADMIT ONE', 1.7, IVORY, weight=600, anchor='middle', ls=.28)); s.append(txt(sx, 32.2, '一人一票', 2.3, '#93bf45', anchor='middle', ls=.2))
    s.append(barcode(m(sx - 8.6), m(37.4), m(17.2), m(8.6), IVORY)); s.append(xmarks(m(sx - 5.5), m(55.4), 5, m(1.8), m(2.75), '#93bf45'))
    s.append('</g></g></svg>'); return ''.join(s)

# =============== E 花窗：窗是须弥式的尖拱 ===============
E_W, E_H, E_TEAR = 66, 150, 118
E_A = dict(x=12, y=15, w=42, h=59)
def arch_path(x0, y0, w, h, sx=1.0, sy=1.0):
    cx, cyc = x0 + w / 2, y0 + h / 2
    P = lambda x, y: '%s,%s' % (m(cx + (x - cx) * sx), m(cyc + (y - cyc) * sy))
    ys, x1, y1, r = y0 + h * .40, x0 + w, y0 + h, 2.2
    return ('M' + P(x0 + r, y1) + 'Q' + P(x0, y1) + ' ' + P(x0, y1 - r) + 'L' + P(x0, ys) + 'C' + P(x0, ys - h * .2) + ' ' + P(cx - w * .26, y0 + h * .17) + ' ' + P(cx - w * .085, y0 + h * .085) +
            'C' + P(cx - w * .03, y0 + h * .055) + ' ' + P(cx - w * .008, y0 + h * .03) + ' ' + P(cx, y0) + 'C' + P(cx + w * .008, y0 + h * .03) + ' ' + P(cx + w * .03, y0 + h * .055) + ' ' + P(cx + w * .085, y0 + h * .085) +
            'C' + P(cx + w * .26, y0 + h * .17) + ' ' + P(x1, ys - h * .2) + ' ' + P(x1, ys) + 'L' + P(x1, y1 - r) + 'Q' + P(x1, y1) + ' ' + P(x1 - r, y1) + 'Z')

def e_film(uid):
    a = E_A; hw, hh = a['w'] / 2 + 3, a['h'] / 2 + 3
    A, B = ogee_pair(m(-hw), m(-hh), m(hw), m(hh), m(7.0)); lead = 'rgba(53,82,15,.6)'
    g = ['<path d="%s" fill="rgba(150,196,20,.30)" stroke="%s" stroke-width="%s"/>' % (A, lead, m(.24)), '<path d="%s" fill="rgba(96,150,0,.46)" stroke="%s" stroke-width="%s"/>' % (B, lead, m(.24))]
    g.append('<circle cx="0" cy="%s" r="%s" fill="rgba(245,247,230,.0)" stroke="%s" stroke-width="%s"/>' % (m(-12.5), m(10.6), lead, m(.4)))
    g.append('<circle cx="0" cy="%s" r="%s" fill="rgba(170,210,40,.42)"/>' % (m(-12.5), m(10.4)))
    g.append(seal(0, m(-12.5), m(8.6), 'rgba(62,110,0,.9)', hollow=.44)); g.append(seal(0, m(-12.5), m(2.1), 'rgba(62,110,0,.9)'))
    g.append(sil_img(-13.2, -1.5, 33.5, .94))
    return ''.join(g)

def face_e(back):
    uid = 'eb' if back else 'ef'; a = E_A; cx, cy = a['x'] + a['w'] / 2, a['y'] + a['h'] / 2
    outline = T.card_outline(E_W, E_H, E_TEAR, False); wp = arch_path(a['x'], a['y'], a['w'], a['h'])
    paper, ink, ink2, soft = (PAPER_D, IVORY, '#93bf45', '#5f8d0c') if back else (CREAM, DEEP, GREEN, RULE)
    s = [svg_open(E_W, E_H), film_group(uid, wp, cx, cy, e_film(uid), back),
         '<defs><clipPath id="c%s"><path d="%s"/></clipPath><clipPath id="s%s"><rect y="%s" width="%s" height="%s"/></clipPath></defs>' % (uid, outline, uid, m(E_TEAR), m(E_W), m(E_H - E_TEAR)),
         '<path d="%s %s" fill="%s" fill-rule="evenodd"/>' % (outline, wp, paper), '<g clip-path="url(#c%s)">' % uid]
    s.append('<g clip-path="url(#s%s)"><rect y="%s" width="%s" height="%s" fill="%s"/>%s</g>' % (uid, m(E_TEAR), m(E_W), m(E_H - E_TEAR), '#1b2a0d' if back else '#e6eec8', T.ogee_tiles(0, m(E_TEAR), m(E_W), m(E_H), m(6.4), '#22361a' if back else '#f1f6dc')))
    s.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (arch_path(a['x'], a['y'], a['w'], a['h'], 1.075, 1.055), ink2, m(.3)))
    s.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (arch_path(a['x'], a['y'], a['w'], a['h'], 1.15, 1.105), soft, m(.5)))
    s.append(seal(m(7.2), m(22), m(1.5), ink2, hollow=.42)); s.append(seal(m(58.8), m(22), m(1.5), ink2, hollow=.42))
    s.append(txt(33, 7.6, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL', 1.55, ink2, style=SERIF, weight=600, anchor='middle', ls=.32))
    yb = a['y'] + a['h']
    if not back:
        s.append(mark('wordmark', 21.5, yb + 6.2, 23, GREEN))
        s.append(txt(33, yb + 29.8, '第四届纳西妲生日会', 3.1, DEEP, style=SERIF, weight=600, anchor='middle', ls=.5))
        s.append('<path d="M%s,%s H%s M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(15), m(yb + 32.2), m(51), m(15), m(yb + 32.9), m(51), GREEN, m(.12)))
        s.append(txt(33, yb + 37.6, '2026 · 10 · 24', 2.7, DEEP, style=SERIF, weight=600, anchor='middle', ls=.5))
        s.append(txt(33, yb + 41.6, 'ADMISSION · 入场凭证', 1.5, GREEN, style=SERIF, weight=600, anchor='middle', ls=.3))
        s.append(tear_h(E_TEAR, E_W, MID))
        s.append(barcode(m(14), m(123.2), m(38), m(9.6), DEEP)); s.append(txt(33, 137.0, 'NHD-2026-1027', 1.9, DEEP, style=SERIF, weight=600, anchor='middle', ls=.42))
        s.append(txt(27, 143.6, 'ADMIT ONE', 1.5, MID, style=SERIF, weight=600, anchor='middle', ls=.3)); s.append(xmarks(m(40.5), m(143.1), 5, m(1.8), m(2.75), MID))
    else:
        s.append(txt(33, yb + 12.5, 'ADMIT ONE', 5.2, IVORY, style=SERIF, weight=600, anchor='middle', ls=.9))
        s.append('<path d="M%s,%s H%s M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(15), m(yb + 15.6), m(51), m(15), m(yb + 16.3), m(51), ink2, m(.12)))
        s.append(txt(33, yb + 21.6, '入场凭证 · 一人一票', 2.5, ink2, style=SERIF, weight=600, anchor='middle', ls=.4))
        s.append(seal(m(33), m(yb + 30.5), m(3.4), ink2, hollow=.44))
        s.append(txt(33, yb + 39.6, '本活动为非营利性玩家同人企划', 1.5, soft, style=SERIF, anchor='middle', ls=.1)); s.append(txt(33, yb + 42.1, '与「原神」官方无关', 1.5, soft, style=SERIF, anchor='middle', ls=.1))
        s.append(tear_h(E_TEAR, E_W, ink2)); s.append(barcode(m(14), m(123.2), m(38), m(9.6), IVORY)); s.append(txt(33, 137.0, 'NHD-2026-1027', 1.9, ink2, style=SERIF, weight=600, anchor='middle', ls=.42))
        s.append(xmarks(m(27.5), m(143.1), 5, m(1.8), m(2.75), ink2))
    s.append('</g></svg>'); return ''.join(s)

# =============== F 合影卡：一张大窗的即时成像相片 ===============
F_W, F_H, F_TEAR = 72, 124, 101
F_WIN = dict(cx=36, cy=39, hw=30, hh=32, r=2.4)
def f_film(uid):
    return ('<linearGradient id="hz%s" x1="0" y1="0" x2="0" y2="1"><stop offset=".62" stop-color="#84b403" stop-opacity="0"/><stop offset="1" stop-color="#6f9f00" stop-opacity=".34"/></linearGradient>' % uid +
            '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#hz%s)"/>' % (m(-34), m(-36), m(68), m(72), uid) + sil_img(5.5, 1.5, 33.5) + sparkles([(-1.5, 2.5, 1.5), (3.5, -4.5, 1.0), (-6, 10, .8)]))

def face_f(back):
    uid = 'fb' if back else 'ff'; w = F_WIN; cx = F_W - w['cx'] if back else w['cx']; cy = w['cy']
    outline = T.card_outline(F_W, F_H, F_TEAR, False); wp = rr_path(cx, cy, w['hw'], w['hh'], w['r'])
    s = [svg_open(F_W, F_H), film_group(uid, wp, cx, cy, f_film(uid), back),
         '<defs><clipPath id="c%s"><path d="%s"/></clipPath><clipPath id="s%s"><rect y="%s" width="%s" height="%s"/></clipPath></defs>' % (uid, outline, uid, m(F_TEAR), m(F_W), m(F_H - F_TEAR)),
         '<path d="%s %s" fill="%s" fill-rule="evenodd"/>' % (outline, wp, CREAM), '<g clip-path="url(#c%s)">' % uid,
         '<g clip-path="url(#s%s)"><rect y="%s" width="%s" height="%s" fill="#e6eec8"/>%s</g>' % (uid, m(F_TEAR), m(F_W), m(F_H - F_TEAR), T.ogee_tiles(0, m(F_TEAR), m(F_W), m(F_H), m(6.4), '#f1f6dc')),
         '<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (rr_path(cx, cy, w['hw'], w['hh'], w['r'], 1.2), RULE, m(.3))]
    if not back:
        s.append(mark('signature', 7.5, 75.2, 31, GREEN))
        s.append(txt(66, 82.6, '2026.10.24', 3.2, DEEP, weight=650, anchor='end', ls=.1)); s.append(txt(66, 87.4, '第四届纳西妲生日会', 2.1, GREEN, anchor='end', ls=.14))
        s.append(txt(66, 91.4, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL', 1.35, MID, weight=600, anchor='end', ls=.12))
        s.append(tear_h(F_TEAR, F_W, MID))
        s.append(barcode(m(7), m(105.4), m(36), m(8.8), DEEP)); s.append(txt(7, 118.4, 'NHD-2026-1027', 1.9, DEEP, weight=600, ls=.34))
        s.append(seal(m(56.5), m(109.6), m(4.5), GREEN, hollow=.44)); s.append(seal(m(56.5), m(109.6), m(1.05), GREEN)); s.append(txt(56.5, 118.4, 'ADMIT ONE', 1.45, MID, weight=600, anchor='middle', ls=.24))
    else:
        for i, lab in enumerate(('DATE 日期', 'PLACE 地点', 'WITH 同行')):
            y = 80.2 + i * 6.6; s.append(txt(7, y, lab, 1.6, GREEN, weight=600, ls=.12)); s.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (m(22), m(y + .4), m(46), MID, m(.16)))
        s.append(mark('signature', 25, 87.8, 15, GREEN))
        s.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (m(57), m(85.8), m(8.2), GREEN, m(.22), m(.9), m(.9)))
        s.append(seal(m(57), m(84.8), m(2.3), RULE, hollow=.42)); s.append(txt(57, 90.4, 'ARRIVAL', 1.35, '#b9cf7a', weight=600, anchor='middle', ls=.22))
        s.append(tear_h(F_TEAR, F_W, MID)); s.append(mark('wordmark', 7, 104.6, 13.5, GREEN))
        s.append(txt(65, 108.4, '入场凭证 · 一人一票', 2.1, DEEP, anchor='end', ls=.12)); s.append(txt(65, 112.6, '本活动为非营利性玩家同人企划，与「原神」官方无关', 1.3, MID, anchor='end'))
        s.append(xmarks(m(54), m(118.2), 5, m(1.8), m(2.75), MID))
    s.append('</g></svg>'); return ''.join(s)

# =============== G 电影胶片：窗是其中一格 ===============
G_W, G_H, G_TEAR = 62, 150, 96.8
G_BG, G_PANEL = '#16230b', '#22361a'
G_FR = [(12, 32.25), (56.4, 32.25), (105, 32.25)]     # (top, height) of the three frames; the middle one is the window
def g_film(uid): return tint(uid, 30) + sil_img(-3.5, -13.2, 37) + sparkles([(-13, -8.5, 1.6), (-8, -1.5, 1.0), (-16.5, 2.5, .8)])

def face_g(back):
    uid = 'gb' if back else 'gf'; fx0, fw = 9.5, 43; top, fh = G_FR[1]; cx, cy = G_W / 2, top + fh / 2
    outline = T.card_outline(G_W, G_H, G_TEAR, False); wp = rr_path(cx, cy, fw / 2, fh / 2, 1.6)
    s = [svg_open(G_W, G_H), film_group(uid, wp, cx, cy, g_film(uid), back), '<defs><clipPath id="c%s"><path d="%s"/></clipPath></defs>' % (uid, outline),
         '<path d="%s %s" fill="%s" fill-rule="evenodd"/>' % (outline, wp, G_BG), '<g clip-path="url(#c%s)">' % uid]
    y = 2.6
    while y < G_H - 2:                                   # sprocket holes, printed
        if abs(y + 1 - G_TEAR) > 3.2:
            for x in (2.3, G_W - 2.3 - 2.9): s.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (m(x), m(y), m(2.9), m(2.0), m(.55), IVORY))
        y += 4.75
    for i in (0, 2): s.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (m(fx0), m(G_FR[i][0]), m(fw), m(G_FR[i][1]), m(1.6), G_PANEL, T_LINE, m(.2)))
    s.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (rr_path(cx, cy, fw / 2, fh / 2, 1.6, .9), T_LINE, m(.3)))
    for (ty, num) in ((G_FR[0][0], '10'), (G_FR[1][0], '24'), (G_FR[2][0], '27')):               # edge print, like real film stock
        s.append('<g transform="translate(%s,%s) rotate(-90)">%s</g>' % (m(8.1), m(ty + 27), txt(0, 0, '&#9656; ' + num + 'A', 1.5, T_HI, style=PIXEL)))
        s.append('<g transform="translate(%s,%s) rotate(90)">%s</g>' % (m(G_W - 8.1), m(ty + 5), txt(0, 0, 'NAHIDA 400', 1.5, T_HI, style=PIXEL)))
    s.append(txt(31, 50.2, 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 1.4, T_DIM, weight=600, anchor='middle', ls=.14)); s.append(xmarks(m(25.5), m(53.2), 5, m(1.7), m(2.7), T_DIM))
    s.append(tear_h(G_TEAR, G_W, T_DIM)); y1, y3 = G_FR[0][0], G_FR[2][0]
    if not back:
        s.append(mark('wordmark', 17.5, y1 + 5.4, 27.5, IVORY))
        s.append(txt(13, y3 + 9.2, 'ADMIT ONE', 5.0, IVORY, style=PIXEL)); s.append(txt(13, y3 + 13.6, '入场凭证 · 一人一票', 2.0, T_DIM, style=PIXEL))
        s.append(barcode(m(13), m(y3 + 17.2), m(25), m(7.6), IVORY)); s.append(txt(13, y3 + 28.6, 'NHD-2026-1027', 2.0, T_DIM, style=PIXEL))
        s.append(seal(m(46), m(y3 + 21), m(3.8), T_HI, hollow=.44))
    else:
        s.append(txt(31, y1 + 13.4, '旅叶知微', 6.0, IVORY, weight=700, anchor='middle', ls=.8)); s.append(txt(31, y1 + 19.6, '第四届纳西妲生日会', 2.7, IVORY, anchor='middle', ls=.3))
        s.append(txt(31, y1 + 26.2, '2026.10.24', 2.9, T_HI, style=PIXEL, anchor='middle', ls=.2))
        s.append(seal(m(31), m(y3 + 9.4), m(4.2), T_HI, hollow=.44)); s.append(txt(31, y3 + 18.6, 'SMR -> ETH', 2.6, IVORY, style=PIXEL, anchor='middle'))
        s.append(txt(31, y3 + 24.2, '本活动为非营利性玩家同人企划', 1.5, T_DIM, style=PIXEL, anchor='middle')); s.append(txt(31, y3 + 27.2, '与「原神」官方无关', 1.5, T_DIM, style=PIXEL, anchor='middle'))
    s.append('</g></svg>'); return ''.join(s)

if __name__ == '__main__':
    out = {'D_明信片': (face_d_front(), face_d_back()), 'E_花窗': (face_e(False), face_e(True)), 'F_合影卡': (face_f(False), face_f(True)), 'G_胶片': (face_g(False), face_g(True))}
    for name, (fr, bk) in out.items():
        open(os.path.join(OUT, name + '_正面.svg'), 'w', encoding='utf-8').write(fr); open(os.path.join(OUT, name + '_背面.svg'), 'w', encoding='utf-8').write(bk)
    T.sheet('方案D_明信片', [(out['D_明信片'][0], 150, 150), (out['D_明信片'][1], 150, 960)], 1800, 1770)
    T.sheet('方案E_花窗', [(out['E_花窗'][0], 150, 150), (out['E_花窗'][1], 960, 150)], 1770, 1800)
    T.sheet('方案F_合影卡', [(out['F_合影卡'][0], 150, 150), (out['F_合影卡'][1], 1020, 150)], 1890, 1540)
    T.sheet('方案G_胶片', [(out['G_胶片'][0], 150, 150), (out['G_胶片'][1], 920, 150)], 1690, 1800)
    print('ok')
