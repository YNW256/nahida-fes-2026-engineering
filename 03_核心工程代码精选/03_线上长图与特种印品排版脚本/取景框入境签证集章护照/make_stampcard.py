"""Stamp-collection card in the travel-set style: three alternative layouts, front and back.

  A 航线版   front: a flight path with three stops, each stop a stamp slot / back: the route via ten cities + how to collect
  B 签证页版 front: a passport visa page with three entry-stamp frames      / back: the passport cover, deep green and gold
  C 圆顶版   front: three slots above a hill carrying the wordmark           / back: the dome hangs from the top with the route

Size and stamp diameter are guesses until specs exist: change W / H / BLEED / SLOT_D and re-run.
    python3 make_stampcard.py  -> 输出/集章卡_<方案>_<正面|背面>_600dpi.png (with bleed) + 集章卡_总览_正反面.png
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), '工具'))
import kit as K
from kit import f, rect, GREEN, GREEN_D, CREAM, CREAM_D, RULE_L, OLIVE, GOLD

W, H, BLEED, CORNER = 148.0, 100.0, 3.0, 3.0         # mm, trimmed size (A6 landscape)
SLOT_D = 30.0                                        # stamp slot diameter
OUT = os.path.join(HERE, '输出'); B = BLEED
STOPS = [('01', '第一站'), ('02', '第二站'), ('03', '第三站')]
REWARD = '集齐三枚印章 · 兑换纪念奖励'                                             # placeholder wording
HOWTO = ['在三个集章点各盖一枚印章', '集齐三枚，前往兑奖处', '兑换纪念奖励，每卡限兑一次']   # placeholder wording
CITIES = ['北京', '深圳', '武汉', '南京', '哈尔滨', '西安', '天津', '青岛', '成都', '长沙']

def pat(): return K.pattern(-B, -B - 2.2, W + B, H + B, 7.0, cx=W / 2)
def base(p): return rect(-B, -B, W + 2 * B, H + 2 * B, CREAM_D) + '<path d="%s" fill="%s"/>' % (p, CREAM)

def band(o, left, right, mid=None, top=88.5, rule=True):
    if rule: o.append(rect(-B, top - 1.3, W + 2 * B, .65, GREEN))
    o.append(rect(-B, top, W + 2 * B, H + B - top, GREEN)); o.append('<g fill="#76a903">%s</g>' % K.halftone(-B, W + B, top, H + B, fade=11))
    y = top + 7.25
    o.append(K.text(left, 8, y, size=3.45, wght=500, ls=.02, fill=CREAM)); o.append(K.text(right, W - 8, y, 'end', size=3.45, wght=500, ls=.04, fill=CREAM))
    if mid:
        o.append(K.text(mid, W / 2, y - .1, 'middle', size=2.9, wght=600, ls=.16, fill=CREAM))
        for s in (-1, 1): o.append('<path transform="translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(W / 2 + s * 17.5), f(y - 1.15), K.seal(1.3, hollow=.5), CREAM))

def slot(cx, cy, d=None, frame='circle', rot=0, ink=GREEN):
    """a clean place for a stamp: plain cream so the impression stays readable, dashed edge, faint seal"""
    d = d or SLOT_D; r = d / 2
    g = ['<g transform="translate(%s,%s) rotate(%s)">' % (f(cx), f(cy), f(rot))]
    if frame == 'circle':
        g.append('<circle r="%s" fill="%s"/><circle r="%s" fill="none" stroke="%s" stroke-width=".3" stroke-dasharray="1.3 1.1"/>' % (f(r), CREAM, f(r), ink))
    else:
        g.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.6" fill="%s"/>' % (f(-r), f(-r), f(d), f(d), CREAM)); c = 4.2
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.append('<path d="M%s,%s V%s H%s" fill="none" stroke="%s" stroke-width=".35" stroke-linecap="round"/>' % (f(sx * r), f(sy * (r - c)), f(sy * r), f(sx * (r - c)), ink))
    g.append('<path d="%s" fill="#e9f2cf" fill-rule="evenodd"/></g>' % K.seal(r * .5, hollow=.5))
    return ''.join(g)

def howto(o, x, y, x1, ink=GREEN):
    o.append(K.text('HOW TO', x, y, size=1.95, wght=600, ls=.16, fill=ink)); o.append(K.text('集章方式', x + 13.6, y + .12, size=2.75, wght=700, ls=.12, fill=ink))
    o.append(K.hline(x + 27.8, x1, y - .65, ink)); o.append(K.rules(x, y + 5.9, HOWTO, ink, size=2.6, pitch=5.0, num_w=5.6))

def pill(o, x, y, w, h=6.8):
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(x), f(y), f(w), f(h), f(h / 2), GREEN))
    o.append('<path transform="translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(x + 5.2), f(y + h / 2), K.seal(1.55, hollow=.5), CREAM))
    o.append(K.text(REWARD, x + 9.2, y + h / 2 + .98, size=2.7, wght=600, ls=.06, fill=CREAM))

def holder(o, x, y, x1, pitch=6.6):
    for i, lab in enumerate(('TRAVELER', 'CITY')):
        o.append(K.text(lab, x, y + i * pitch, size=1.95, wght=600, ls=.16)); o.append(K.hline(x + 17.5, x1, y + i * pitch + .35))

def fine(o, x, y, colour=OLIVE, one_line=False, anchor='start', size=1.85):
    if one_line: o.append(K.text(K.FINE_1 + '，' + K.FINE_2, x, y, anchor, size=size, wght=500, ls=.04, fill=colour))
    else:
        o.append(K.text(K.FINE_1, x, y, anchor, size=size, wght=500, ls=.04, fill=colour)); o.append(K.text(K.FINE_2, x, y + size * 1.62, anchor, size=size, wght=500, ls=.04, fill=colour))

# ---------------------------------------------------------------- A 航线版
def a_front():
    o = []; add = o.append
    add(base(pat()))
    add(K.text('集章卡', 7.6, 18.2, size=8.6, wght=700, ls=.03))
    add(K.text('STAMP CARD', 37.5, 12.6, size=1.95, wght=600, ls=.16)); add(K.hline(37.6, 78, 14.6))
    add(K.text('三站打卡，把印章盖满', 37.5, 18.3, size=2.5, wght=500, ls=.06))
    add(K.route(96.5, W - 8, 17.9, 6.9, GREEN, sub=False))
    xs = [28.0, 68.0, 108.0]; y = 51.0
    add('<path d="M-4,60 Q 11,42 %s,%s T %s,%s T %s,%s T 131.5,46.6" fill="none" stroke="%s" stroke-width=".5" stroke-linecap="round" stroke-dasharray=".05 1.42"/>' % (f(xs[0]), f(y), f(xs[1]), f(y), f(xs[2]), f(y), GREEN))
    add('<g transform="translate(135.6,45.2) rotate(-22)"><path d="%s" fill="%s"/><path d="M-1.4,0 H1.75" stroke="%s" stroke-width=".3" stroke-linecap="round"/></g>' % (K.leaf(5.0), GREEN, CREAM))
    for x, (n, zh) in zip(xs, STOPS):
        add(slot(x, y))
        add(K.text('STOP ' + n, x, y + SLOT_D / 2 + 5.0, 'middle', size=1.95, wght=600, ls=.16)); add(K.text(zh, x, y + SLOT_D / 2 + 8.9, 'middle', size=2.7, wght=600, ls=.1))
    add(K.image(K.STICKER, 134.4, 67.8, 21.3, 22.0, rot=7))
    add(K.text('REWARD', 8, 82.2, size=1.95, wght=600, ls=.16)); add(K.text(REWARD, 23.2, 82.3, size=2.5, wght=500, ls=.06)); add(K.xrow(99.2, 81.5))
    band(o, '2026第四届纳西妲生日会', '纳西妲主题 · 十城生咖', mid='2026.10.24')
    return '\n'.join(o), ''

def a_back():
    o = []; add = o.append
    add(base(pat()))
    # the long way round: ten cities between SMR and ETH
    add(K.text('SMR', 8, 21.0, size=7.4, wght=700)); add(K.text('ETH', W - 8, 21.0, 'end', size=7.4, wght=700))
    add(K.text('FROM', 8.3, 13.6, size=1.75, wght=600, ls=.16)); add(K.text('TO', W - 8, 13.6, 'end', size=1.75, wght=600, ls=.16))
    add(K.text('须弥', 8.3, 24.6, size=2.0, wght=500, ls=.08)); add(K.text('地球', W - 8.1, 24.6, 'end', size=2.0, wght=500, ls=.08))
    yl = 18.3; add('<path d="M27.4,%s H115.6" stroke="%s" stroke-width=".42" stroke-linecap="round" stroke-dasharray=".05 1.3"/>' % (f(yl), GREEN))
    add('<g transform="translate(119.3,%s) rotate(-20)"><path d="%s" fill="%s"/><path d="M-1.1,0 H1.4" stroke="%s" stroke-width=".26" stroke-linecap="round"/></g>' % (f(yl - .3), K.leaf(4.0), GREEN, CREAM))
    for i, c in enumerate(CITIES):
        x = 33.6 + i * 8.72
        add('<circle cx="%s" cy="%s" r="2.0" fill="%s"/><path transform="translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(x), f(yl), CREAM, f(x), f(yl), K.seal(1.45, hollow=.5), GREEN))
        add(K.text(c, x, yl - 4.0 if i % 2 == 0 else yl + 6.1, 'middle', size=2.25, wght=600, ls=.06))
    add(K.text('VIA TEN CITIES', W / 2, 8.3, 'middle', size=1.75, wght=600, ls=.2))
    # how to + reward
    howto(o, 8, 38.4, 78); pill(o, 8, 59.2, 68)
    fine(o, 8, 73.6)
    # holder
    holder(o, 90, 39.0, W - 8)
    add(K.barcode(W - 8, 54.6, OLIVE, h=6.2, anchor='end'))
    add(K.outlined('signature', 101.2, 72.4, 19.5, rot=-5, inner=GREEN, ring='#ffffff', ring_w=.32, hair=GREEN, hair_w=.15))
    add(K.xrow(121.6, 76.6))
    band(o, '2026第四届纳西妲生日会', '集章卡 · STAMP CARD')
    return '\n'.join(o), ''

# ---------------------------------------------------------------- B 签证页版
def b_front():
    o = []; add = o.append
    add(base(pat()))
    add('<rect x="4.6" y="4.6" width="%s" height="%s" rx="2.6" fill="none" stroke="%s" stroke-width=".4"/>' % (f(W - 9.2), f(H - 9.2), GREEN))
    add('<rect x="5.7" y="5.7" width="%s" height="%s" rx="1.9" fill="none" stroke="%s" stroke-width=".16"/>' % (f(W - 11.4), f(H - 11.4), GREEN))
    add(K.text('VISA', 9.6, 16.4, size=6.6, wght=700, ls=.06)); add(K.text('入境签证', 30.2, 16.2, size=4.3, wght=600, ls=.1))
    add(K.text('SUMERU → EARTH', 52.5, 16.0, size=1.95, wght=600, ls=.16))
    add(K.outlined('wordmark', 129.6, 13.3, 15.5, inner=GREEN, ring='#ffffff', ring_w=.3, hair=GREEN, hair_w=.14))
    add(K.hline(9.6, W - 30, 20.1))
    add('<rect x="9.6" y="24.2" width="18" height="22.5" rx="1.8" fill="#e7f2cb" stroke="%s" stroke-width=".25"/>' % GREEN)
    add('<g clip-path="url(#photo)">%s</g>' % K.image(K.STICKER, 18.8, 36.6, 19.6, 20.3))
    add('<g transform="translate(26.4,44.4) rotate(-14)"><circle r="4.1" fill="none" stroke="%s" stroke-width=".3"/><circle r="3.3" fill="none" stroke="%s" stroke-width=".14"/><path d="%s" fill="%s" fill-rule="evenodd"/></g>' % (GREEN, GREEN, K.seal(2.2, hollow=.5), GREEN))
    def row(label, value, x, y, big=False):
        add(K.text(label, x, y, size=1.7, wght=600, ls=.16))
        if value: add(K.text(value, x, y + (4.4 if big else 3.7), size=3.6 if big else 2.7, wght=700 if big else 600, ls=.04))
    row('TRAVELER 旅行者', None, 31.2, 27.2); add(K.hline(31.2, 50.4, 33.6))
    row('FROM', 'SMR', 31.2, 38.4, True); row('TO', 'ETH', 42.4, 38.4, True)
    add(K.text('须弥', 31.2, 46.2, size=2.1, wght=500, ls=.08)); add(K.text('地球', 42.4, 46.2, size=2.1, wght=500, ls=.08))
    row('DATE', '2026.10.24', 9.6, 52.4); row('FLIGHT', 'NHD 1027', 31.2, 52.4)
    row('ENTRIES', '03', 9.6, 61.6); row('GATE', '4', 31.2, 61.6)
    fine(o, 9.6, 72.6, size=1.7)
    d = 24.6; xs = [68.4, 97.4, 126.4]
    for x, rot, (n, zh) in zip(xs, (-4, 3, -2), STOPS):
        add(slot(x, 44.6, d, 'frame', rot))
        add(K.text('ENTRY ' + n, x, 63.6, 'middle', size=1.95, wght=600, ls=.16)); add(K.text(zh, x, 67.5, 'middle', size=2.6, wght=600, ls=.1))
    add(K.hline(55.4, W - 9.6, 71.4)); add(K.text(REWARD, W - 9.6, 75.9, 'end', size=2.5, wght=500, ls=.06)); add(K.text('REWARD', 55.4, 75.8, size=1.95, wght=600, ls=.16))
    add(rect(6.2, 80.2, W - 12.4, 13.6, '#eef5d6', ' rx="1.4"'))
    mrz = "font-family:Menlo,'Courier New',monospace;font-size:3.05px;letter-spacing:.74px;fill:%s;opacity:.82" % OLIVE
    l1 = ('P<SMRNAHIDA<<KUSANALI' + '<' * 44)[:44]; l2 = ('NHD1027<<4SMR2610248ETH' + '<' * 44)[:42] + '04'
    for y_, s_ in ((85.6, l1), (90.6, l2)):
        add('<text x="%s" y="%s" text-anchor="middle" style="%s">%s</text>' % (f(W / 2), f(y_), mrz, s_.replace('<', '&lt;')))
    return '\n'.join(o), '<clipPath id="photo"><rect x="9.6" y="24.2" width="18" height="22.5" rx="1.8"/></clipPath>'

def b_back():
    """the passport cover: deep green with gold line work, after the packaging box"""
    o = []; add = o.append; g = GOLD
    add(rect(-B, -B, W + 2 * B, H + 2 * B, '#425a03')); add('<path d="%s" fill="%s"/>' % (pat(), OLIVE))
    add('<rect x="4.6" y="4.6" width="%s" height="%s" rx="2.6" fill="none" stroke="%s" stroke-width=".45"/>' % (f(W - 9.2), f(H - 9.2), g))
    add('<rect x="6.0" y="6.0" width="%s" height="%s" rx="1.7" fill="none" stroke="%s" stroke-width=".16"/>' % (f(W - 12.0), f(H - 12.0), g))
    for x in (10.2, W - 10.2):
        for y in (10.2, H - 10.2): add('<path transform="translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(x), f(y), K.seal(1.7, hollow=.5), g))
    ex, ey = 42.0, 50.0                                                           # emblem
    add('<g transform="translate(%s,%s)"><circle r="20" fill="none" stroke="%s" stroke-width=".45"/><circle r="18.4" fill="none" stroke="%s" stroke-width=".16"/>' % (f(ex), f(ey), g, g))
    add(''.join('<circle cx="%s" cy="%s" r=".24" fill="%s"/>' % (f(16.4 * math.cos(math.radians(a))), f(16.4 * math.sin(math.radians(a))), g) for a in range(0, 360, 9)))
    add('<path d="%s" fill="%s" fill-rule="evenodd"/><path d="%s" fill="%s"/>' % (K.seal(12.2, hollow=.52), g, K.seal(2.7), g))
    for a in (45, 135, 225, 315): add('<path transform="translate(%s,%s)" d="%s" fill="%s"/>' % (f(11.2 * math.cos(math.radians(a))), f(11.2 * math.sin(math.radians(a))), K.seal(1.0), g))
    add('</g>')
    tx = 101.0
    add(K.outlined('wordmark', tx, 32.6, 29, inner=OLIVE, ring=g, ring_w=.42))
    add(K.text('PASSPORT', tx + 1.1, 55.8, 'middle', size=4.3, wght=600, ls=.5, fill=g)); add(K.hline(tx - 21, tx + 21, 59.3, g, .2))
    add(K.text('集章护照', tx + .9, 65.6, 'middle', size=3.3, wght=600, ls=.52, fill=CREAM))
    add(K.text('SUMERU → EARTH', tx + .2, 71.8, 'middle', size=1.85, wght=600, ls=.22, fill=g))
    add(K.text('2026第四届纳西妲生日会', W / 2, 88.9, 'middle', size=2.5, wght=500, ls=.14, fill=g))
    add(K.text('NHD 1027', 15.2, 88.9, size=1.85, wght=600, ls=.2, fill=g))
    add('<g transform="translate(%s,87.9)" fill="none" stroke="%s" stroke-width=".3"><rect x="-4" y="-2.5" width="8" height="5" rx="1"/><circle r="1.25"/><path d="M-4,0 H-1.25 M1.25,0 H4"/></g>' % (f(W - 17.4), g))
    return '\n'.join(o), ''

# ---------------------------------------------------------------- C 圆顶版
def c_front():
    o = []; add = o.append; cx, cy, R = W / 2, 150.0, 95.0; p = pat()
    add(base(p))
    add('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(cx), f(cy), f(R), GREEN_D)); add('<path d="%s" fill="%s" clip-path="url(#hill)"/>' % (p, GREEN))
    add('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="1"/>' % (f(cx), f(cy), f(R - .5), RULE_L))
    add(K.text('STAMP CARD', 8, 10.4, size=1.95, wght=600, ls=.16)); add(K.text('集章卡', 27.6, 10.6, size=2.9, wght=700, ls=.14))
    add(K.hline(41.5, W - 30.5, 9.75)); add(K.text('2026.10.24', W - 8, 10.4, 'end', size=1.95, wght=600, ls=.16))
    xs = [34.0, 74.0, 114.0]; y = 33.2
    for x, (n, zh) in zip(xs, STOPS):
        add(slot(x, y)); add(K.text(n, x - SLOT_D / 2 - 1.2, y - SLOT_D / 2 + 4.2, 'end', size=3.0, wght=700, ls=.04))
    add(K.xrow(127.9, 51.0))
    rr = R - 3.6; a = math.radians(26)
    add('<path id="rim" d="M%s,%s A%s,%s 0 0 1 %s,%s" fill="none"/>' % (f(cx - rr * math.sin(a)), f(cy - rr * math.cos(a)), f(rr), f(rr), f(cx + rr * math.sin(a)), f(cy - rr * math.cos(a))))
    add('<text text-anchor="middle" style="%s"><textPath href="#rim" startOffset="50%%">THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026</textPath></text>' % K.style(1.9, 600, ls=.2, fill=CREAM))
    add(K.outlined('wordmark', cx, 73.4, 27.5, inner=GREEN, ring=CREAM, ring_w=.44))
    add(K.outlined('signature', 27.8, 74.4, 21.5, rot=-6, inner=GREEN, ring='#ffffff', ring_w=.34, hair=GREEN, hair_w=.16))
    add(K.image(K.STICKER, 121.4, 70.6, 20.3, 21.0, rot=7))
    add(rect(-B, 87.85, W + 2 * B, .65, CREAM)); band(o, '2026第四届纳西妲生日会', REWARD, rule=False)
    return '\n'.join(o), '<clipPath id="hill"><circle cx="%s" cy="%s" r="%s"/></clipPath>' % (f(cx), f(cy), f(R))

def c_back():
    o = []; add = o.append; cx, cy, R = W / 2, -50.0, 95.0; p = pat()
    add(base(p))
    add('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(cx), f(cy), f(R), GREEN_D)); add('<path d="%s" fill="%s" clip-path="url(#hill)"/>' % (p, GREEN))
    add('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="1"/>' % (f(cx), f(cy), f(R - .5), RULE_L))
    add(K.route(43, W - 43, 26.2, 9.0, CREAM, vein=GREEN_D))
    rr = R - 3.6; a = math.radians(21)
    add('<path id="rim" d="M%s,%s A%s,%s 0 0 0 %s,%s" fill="none"/>' % (f(cx - rr * math.sin(a)), f(cy + rr * math.cos(a)), f(rr), f(rr), f(cx + rr * math.sin(a)), f(cy + rr * math.cos(a))))
    add('<text text-anchor="middle" style="%s"><textPath href="#rim" startOffset="50%%">THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026</textPath></text>' % K.style(1.9, 600, ls=.2, fill=CREAM))
    howto(o, 8, 56.2, 78); pill(o, 8, 74.2, 68, h=6.4)
    holder(o, 90, 58.6, W - 8)
    add(K.barcode(W - 8, 70.4, OLIVE, h=5.6, anchor='end'))
    fine(o, 8, 85.2, one_line=True, size=1.7)
    add(K.xrow(91.1, 76.2))
    band(o, '2026第四届纳西妲生日会', '集章卡 · STAMP CARD', mid='2026.10.24')
    return '\n'.join(o), '<clipPath id="hill"><circle cx="%s" cy="%s" r="%s"/></clipPath>' % (f(cx), f(cy), f(R))

VARIANTS = [('A', '航线版', a_front, a_back), ('B', '签证页版', b_front, b_back), ('C', '圆顶版', c_front, c_back)]

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(HERE, 'svg'), exist_ok=True); rows = []
    for vk, vname, front, back in VARIANTS:
        imgs = []
        for side, fn in (('正面', front), ('背面', back)):
            body, defs = fn()
            svg, pw, ph = K.svg_doc(body, -B, -B, W + 2 * B, H + 2 * B, 600, defs)
            open(os.path.join(HERE, 'svg', '集章卡_%s_%s.svg' % (vk, side)), 'w', encoding='utf-8').write(svg)
            K.render_svg(svg, os.path.join(OUT, '集章卡_%s%s_%s_600dpi.png' % (vk, vname, side)), pw, ph, HERE)
            mask = '<mask id="trim"><rect x="0" y="0" width="%s" height="%s" rx="%s" fill="#fff"/></mask>' % (f(W), f(H), f(CORNER))
            svg2, pw2, ph2 = K.svg_doc('<g mask="url(#trim)">%s</g>' % body, 0, 0, W, H, 280, defs + mask)
            p2 = os.path.join(OUT, '_trim_%s_%s.png' % (vk, side)); K.render_svg(svg2, p2, pw2, ph2, HERE); imgs.append(p2)
        rows.append('<section><h2><b>%s</b>%s<i>正面 / 背面</i></h2><div class="pair"><img src="file://%s"><img src="file://%s"></div></section>' % (vk, vname, imgs[0], imgs[1]))
    css = ('.all{position:absolute;left:170px;right:170px;top:600px}section{margin-bottom:76px}'
           'h2{margin:0 0 22px;font-size:66px;font-variation-settings:"wght" 600,"BEVL" 100;display:flex;align-items:center;gap:22px}'
           'h2 b{display:inline-flex;width:92px;height:92px;border-radius:50%;background:#84b403;color:#f7fce8;align-items:center;justify-content:center;font-size:58px}'
           'h2 i{font-style:normal;font-size:40px;color:#4a6402;margin-left:18px;font-variation-settings:"wght" 500,"BEVL" 100}'
           '.pair{display:flex;justify-content:space-between}.pair img{width:1590px;display:block;filter:drop-shadow(0 22px 26px rgba(60,80,10,.24))}')
    K.preview_sheet('现场物料 - 集章卡 · 正反面', '<div class="all">%s</div>' % ''.join(rows), os.path.join(OUT, '集章卡_总览_正反面.png'), HERE, w=3600, h=600 + 3 * 1265 + 150, css=css,
                    note='风格练习稿 · 未定稿 · 暂按 %g × %g mm，章位直径 %g mm' % (W, H, SLOT_D))
    for fn_ in os.listdir(OUT):
        if fn_.startswith('_trim_'): os.unlink(os.path.join(OUT, fn_))
    print('ok')

if __name__ == '__main__':
    main()
