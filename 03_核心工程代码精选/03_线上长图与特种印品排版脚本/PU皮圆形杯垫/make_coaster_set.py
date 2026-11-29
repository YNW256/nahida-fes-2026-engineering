#!/usr/bin/env python3
"""圆形杯垫, the set of line E. Fourth round (2026-10-09, later): the user found the three rings behind the 妲猫猫 restless ("三圈有点乱，试试一圈吧，
或者其他的环形背景样式"; he pointed to the tall stretched lettering behind the figure on his roll-up as one more way) and asked for the two lines on the band to be looked at.
  S3a .. S3d    ONE line of lettering behind her (the name of the festival, once, over the top), and the small line of the band now follows the rim:
                together they are one ring round the coaster, pale above, strong on the band. The band keeps one large line
  for comparison (输出/备选/): tall letters fanned out behind her, a halo of halftone dots, a pale rim that carries the name; the band in two straight lines and with a FLIGHT label
I3 and N3 are as in the third round. The files of the third round are in 归档_第三轮/.

Third round (2026-10-09): the organisers chose I3, S3a .. S3d and N3; these six are taken further.
  S3a .. S3d    behind her now lettering on three rings, paler ring by ring towards the middle (the user: "背后用一些装饰性的较浅的环绕文字")
  N3            HAPPY BIRTHDAY goes on round the rim as paler echoes of itself, behind her
  I3            the line on the rim sits in the middle of the rim; the name of the festival in cream, what follows it a step paler
The faces of the second round that were not chosen (I1 I2 N1 N2) and of the first (T1 T2 T3 S1 S2) still render by name; their files are in 归档_第二轮/ and 归档_第一轮/.

Second round (2026-10-08):

The user kept I1, I2, I3 and S3 of the first round ("还可以") and asked for more work on them and for tries after common anime
coasters. What that convention is (collab-cafe 特典コースター): a set with one skeleton and a different figure on each; the figure
large with lettering behind it; a rim that carries the name; a birthday face. So:
  I1 I2 I3      the three illustration faces, taken further (lettering now runs BEHIND the figure on I1 and I2)
  S3a .. S3d    the 妲猫猫 face as a set of four: same skeleton, another pose and another arrangement of the three greens each
  N1 N2 N3      new: BIRTHDAY in tall thin letters behind her (the user's roll-up, bent round); a close-up in a lettered rim; their own title lettering
The faces of the first round that were not kept (T1 T2 T3 S1 S2) still render by name; their files are in 归档_第一轮/.
Every face is a side of its own, so any two can be paired as front and back.

    python3 make_coaster_set.py            印刷稿/ (one 600 dpi PNG per current face with 3 mm bleed, the cut line as PNG + SVG), 输出/备选/ and 输出/杯垫_总览.png
    python3 make_coaster_set.py I2 N1      only these faces (and the overview from whatever is there)
    python3 make_coaster_set.py --sheet    only the overview

Millimetres, the middle of the coaster is (0, 0). ASSUMPTIONS: diameter 90 mm (the common paper coaster), 3 mm bleed, lettering
at least 4 mm inside the cut. All copy except the wordmark, the title lettering and the names the user already uses
(ERT, NAHIDA FES, THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026, 线下庆典) is a PLACEHOLDER.
Look: the user's own finished pieces (三档绿 + 奶白, lattice, band with gap and hairline, few large elements, lettering in front of
and behind the figure) and their key-visual promo pictures (scenery through halftone, butterflies). Illustrations are only cropped
and placed. Shared code (工具/kit.py, 现场与线上物料/vis.py) is only read.
"""
import json, math, os, re, sys, urllib.parse
ME = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ME)
sys.path.insert(0, os.path.join(ROOT, '工具'))
import kit as K
from kit import f
OUT = os.path.join(ME, '输出'); PRINT = os.path.join(ME, '印刷稿'); ASSET = os.path.join(ME, '素材')
LIB = '<美术素材库>'          # internal: never leaves the project
SYM = json.load(open(os.path.join(ROOT, '信封信纸', '素材', '图形.json'), encoding='utf-8'))   # the user's own vector drawings

D, BLEED, SAFE = 90.0, 3.0, 4.0; R = D / 2; RB = R + BLEED; RS = R - SAFE; DPI = 600
CUP = 30.0                                # radius of a cup's foot, for the "cup on it" row of the overview (idea from the other session's sketches)
GREEN, GREEN_D, PALE, CREAM, CREAM_D, DEEP, DARK = '#84b403', '#7bae02', '#e2ecc6', '#f7fce8', '#f0f7de', '#539108', '#4a6301'
EN, CN, SUB = 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', '2026第四届纳西妲生日会', '线下庆典'
DATE, ARTIST = '2026.10.24', '插画 @主视觉画师'

# ---------------------------------------------------------------- helpers
def url(p): return 'file://' + urllib.parse.quote(p)
def disc(r, fill, x=0, y=0, extra=''): return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (f(x), f(y), f(r), fill, extra)
def ring(r, colour, w, x=0, y=0, extra=''): return '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"%s/>' % (f(x), f(y), f(r), colour, f(w), extra)
def lattice(a, b, w=7.0):
    """a ground in colour a with the ogee lattice in colour b, a column centred"""
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/><path d="%s" fill="%s"/>' % (f(-RB), f(-RB), f(2 * RB), f(2 * RB), a, K.pattern(-RB - w, -RB - w, RB + w, RB + w, w, cx=0), b)

_uid = [0]; EXT = []                     # EXT: outer radius of every line set on an arc, checked against the safe line
def arc_text(txt, r, mid=0, bottom=False, size=3.0, wght=700, ls=.14, fill=CREAM, fit=None):
    """lettering on a circle round the middle. r = radius of the MIDDLE of the capitals; mid = where its centre sits, degrees clockwise from the top.
    bottom=True: it reads left to right along the lower half (letters stand towards the middle). fit = angle in degrees it must span exactly"""
    _uid[0] += 1; i = 'at%d' % _uid[0]; cap = .72 * size; rb = r + cap / 2 if bottom else r - cap / 2
    han = any(ord(ch) > 0x2e80 for ch in txt)                                                    # Chinese glyphs stand .86 em above the baseline and hang .12 em below it, capitals .72 and 0
    EXT.append(rb + size * (.12 if han else .02) if bottom else rb + size * (.86 if han else .72))
    if bottom: d = 'M0,%s A%s,%s 0 1 0 0,%s A%s,%s 0 1 0 0,%s' % (f(-rb), f(rb), f(rb), f(rb), f(rb), f(rb), f(-rb)); rot = mid - 180
    else:      d = 'M0,%s A%s,%s 0 1 1 0,%s A%s,%s 0 1 1 0,%s' % (f(rb), f(rb), f(rb), f(-rb), f(rb), f(rb), f(rb)); rot = mid
    tl = '' if fit is None else ' textLength="%s" lengthAdjust="spacing"' % f(math.radians(fit) * rb)
    return ('<g transform="rotate(%s)"><path id="%s" d="%s" fill="none"/><text style="%s" text-anchor="middle"><textPath href="#%s" startOffset="50%%"%s>%s</textPath></text></g>'
            % (f(rot), i, d, K.style(size, wght, 100, ls, fill), i, tl, txt))

def seal(x, y, r, colour, hollow=.5, rot=0): return '<path transform="translate(%s,%s) rotate(%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(x), f(y), f(rot), K.seal(r, hollow=hollow), colour)
def polar(r, deg): a = math.radians(deg); return r * math.sin(a), -r * math.cos(a)             # degrees clockwise from the top
def wordmark(cx, cy, w, fill, ring_c=None, ring_w=.5, rot=0):
    if ring_c: return K.outlined('wordmark', cx, cy, w, rot=rot, inner=fill, ring=ring_c, ring_w=ring_w)
    a = K.ASSETS['wordmark']; k = w / a['w']
    return '<path transform="translate(%s,%s) rotate(%s) scale(%s) translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(cx), f(cy), f(rot), f(k), f(-a['w'] / 2), f(-a['h'] / 2), a['d'], fill)
def band_edge(r, dark, light, gap=.7, line=.5):
    """the inner edge of a dark rim band at radius r: a gap in the light colour, then a hairline of the dark one (the user's band edge, bent round)"""
    return ring(r - gap / 2, light, gap) + ring(r - gap - line / 2, dark, line)
def uleaf(cx, cy, L, rot, colour):
    """the user's own leaf; L = length stem to tip, rot = where the tip points (degrees clockwise from the top)"""
    s = SYM['叶']; ax = math.degrees(math.atan2(176.55 - 28.0, 223.0)); k = L / math.hypot(176.55 - 28.0, 223.0)
    return '<path transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(cx), f(cy), f(rot - ax), k, f(-s['w'] / 2), f(-s['h'] / 2), s['paths'][0]['d'], colour)
def ucat(name, cx, top, H, ring_c='#ffffff', ring_mm=1.3):
    """one of the user's 妲猫猫, whole and in its own colours, over the same drawing in one colour with a round stroke (their thick outline)"""
    c = SYM['猫_' + name]; w, h = float(c['w']), float(c['h']); k = H / h
    under = re.sub(r'fill:[^;"]+', 'fill:%s;stroke:%s;stroke-width:%s;stroke-linejoin:round' % (ring_c, ring_c, f(2 * ring_mm / k)), c['svg'])
    return '<g transform="translate(%s,%s) scale(%.5f)">%s%s</g>' % (f(cx - w * k / 2), f(top), k, under, c['svg'])
def usym(name, cx, cy, w, rot=0, rc=None, halo=None, halo_mm=1.0):
    """one of the user's small symbols, w mm wide; halo = a colour: the same shape underneath with a round stroke, so that what lies behind stops short of it"""
    s = SYM[name]; k = w / s['w']; rc = rc or {}
    under = '' if not halo else ''.join('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (q['d'], halo, halo, f(2 * halo_mm / k)) for q in s['paths'])
    return '<g transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(%s,%s)">%s%s</g>' % (f(cx), f(cy), f(rot), k, f(-s['w'] / 2), f(-s['h'] / 2), under,
            ''.join('<path d="%s" fill="%s"%s/>' % (p['d'], rc.get(p.get('fill'), p.get('fill') or 'none'), ' fill-rule="evenodd"' if p.get('rule') else '') for p in s['paths']))

def mix(a, b, t):
    """colour a moved the share t towards colour b: flat tints for print, no transparency"""
    A = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; B = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * t) for x, y in zip(A, B))
GREET = 'HAPPY BIRTHDAY NAHIDA'                                                                  # PLACEHOLDER
RINGS = ((38.4, 1.0), (33.0, .8), (27.6, .5))                                                    # radius of each ring of lettering and how strong it is (the user's own steps: 80 %, 50 %)
def ripple(ground, towards, base, top=0.0, n=3, size=3.4):
    """decorative lettering on rings round the middle, behind the figure: paler ring by ring towards the middle, where she stands (the user fades the outer
    rows of his dot grid the same way). ground = the colour it lies on, towards = the colour it is tinted with, base = the share of it in the outer ring;
    top = where the dot between two greetings sits on the outer ring. The lines are chosen so that the letters stand equally far apart on all three rings"""
    lines = ((GREET + ' · ') * 4, (EN + ' · ') * 2, (GREET + ' · ') * 3); o = []
    for k, ((r, strength), line) in enumerate(zip(RINGS[:n], lines)):
        mid = (top + 1.25 * 360.0 / len(line), top + 90, top + 60)[k]                            # ring 2: the name of the festival passes behind her head; ring 3 is staggered
        o.append(arc_text(line, r, mid, size=size, ls=0, fill=mix(ground, towards, base * strength), fit=360))
    return ''.join(o)

def _arcpts(cx, cy, r, a0, a1, n=14): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def glyph(ch, W, Hn):
    """a capital as single lines in a box W wide and Hn high, y up from the feet (drawn here, not a font: the letters of HAPPY BIRTHDAY NAHIDA)"""
    r = .46 * W; ym = .5 * Hn
    def bowl(y1, y0, w=W): return [(0, y1), (w - r, y1)] + _arcpts(w - r, y1 - r, r, 90, 0) + _arcpts(w - r, y0 + r, r, 0, -90) + [(0, y0)]
    if ch == 'I': return [[(W / 2, 0), (W / 2, Hn)]]
    if ch == 'H': return [[(0, 0), (0, Hn)], [(W, 0), (W, Hn)], [(0, ym), (W, ym)]]
    if ch == 'T': return [[(0, Hn), (W, Hn)], [(W / 2, Hn), (W / 2, 0)]]
    if ch == 'A': return [[(0, 0), (W / 2, Hn), (W, 0)], [(.15 * W, .3 * Hn), (.85 * W, .3 * Hn)]]
    if ch == 'Y': return [[(0, Hn), (W / 2, .46 * Hn), (W, Hn)], [(W / 2, .46 * Hn), (W / 2, 0)]]
    if ch == 'P': return [[(0, 0), (0, Hn)], bowl(Hn, ym)]
    if ch == 'R': return [[(0, 0), (0, Hn)], bowl(Hn, ym), [(.42 * W, ym), (W, 0)]]
    if ch == 'B': return [[(0, 0), (0, Hn)], bowl(Hn, ym, .92 * W), bowl(ym, 0)]
    if ch == 'N': return [[(0, 0), (0, Hn), (W, 0), (W, Hn)]]
    if ch == 'D':
        R2 = min(1.5 * r, W); return [[(0, 0), (0, Hn), (W - R2, Hn)] + _arcpts(W - R2, Hn - R2, R2, 90, 0) + _arcpts(W - R2, R2, R2, 0, -90) + [(0, 0)]]
    raise KeyError(ch)
def fan(word, colour, r_base=26.0, h=13.5, sw=1.15, span=200.0, w=.44, mid=0.0):
    """tall thin capitals standing on a circle, feet at r_base, heads at r_base + h, spread evenly over span degrees: the user's stretched lettering behind the figure, fanned out"""
    W = w * h; n = len(word); o = []; EXT.append(r_base + h + sw / 2)
    for i, ch in enumerate(word):
        if ch == ' ': continue
        d = ' '.join('M' + ' L'.join('%s,%s' % (f(px - W / 2), f(-py)) for px, py in pl) for pl in glyph(ch, W, h))
        o.append('<path transform="rotate(%s) translate(0,%s)" d="%s"/>' % (f(mid - span / 2 + span * (i + .5) / n), f(-r_base), d))
    return '<g fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round">%s</g>' % (colour, f(sw), ''.join(o))
def dothalo(colour, r0=44.0, step=2.7, big=1.02, small=.16, rin=19.0):
    """halftone dots on rings round the middle: large and close at the rim, smaller ring by ring, gone before they reach her"""
    o = []; k = 0; r = r0
    while r > rin:
        t = (r - rin) / (r0 - rin); rad = small + (big - small) * t ** 1.15; n = int(round(2 * math.pi * r / step)); off = .5 if k % 2 else 0
        o += ['<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(rad)) for x, y in (polar(r, 360.0 * (i + off) / n) for i in range(n))]; k += 1; r -= step * .88
    return '<g fill="%s">%s</g>' % (colour, ''.join(o))

def blob(cx, cy, rx, ry, n=2.0, fade=.5, wob=((2, .04, 1.0), (3, .05, .6), (5, .03, 2.1)), gamma=.9):
    """weight 1 in the middle of a slightly irregular round shape, falling to 0 at its edge (rx, ry = its largest reach)"""
    amp = sum(a for _, a, _ in wob)
    def w(x, y):
        dx, dy = (x - cx) / rx, (y - cy) / ry; d = (abs(dx) ** n + abs(dy) ** n) ** (1 / n); th = math.atan2(dy, dx)
        d *= (1 + amp) + sum(a * math.sin(m * th + p) for m, a, p in wob)
        return max(0.0, min(1.0, (1 - d) / fade)) ** gamma
    return w
def halftone(pitch, weight, k=1.05, rmin=.1, colour=None, rmax=RB + 2):
    """dots on a 45-degree grid, radius by weight(x, y); with k > 1 they merge into a solid where the weight is 1. colour=None: bare circles for a mask"""
    s = pitch / math.sqrt(2); o = []; n = int(rmax / s) + 2
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            if (i + j) % 2: continue
            x, y = i * s, j * s; r = s * k * weight(x, y)
            if r >= rmin: o.append('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(r)))
    return ''.join(o) if colour is None else '<g fill="%s">%s</g>' % (colour, ''.join(o))
def bfly(n, cx, cy, w, rot=0, flip=False):
    """a butterfly of the key visual (cut-outs from the art library's 动图工程/Spine, copies in 素材/), w = width in mm"""
    from PIL import Image
    p = os.path.join(ASSET, '蝴蝶%d.png' % n); iw, ih = Image.open(p).size; h = w * ih / iw
    return '<image href="%s" x="%s" y="%s" width="%s" height="%s" transform="translate(%s,%s) rotate(%s) scale(%s,1)"/>' % (url(p), f(-w / 2), f(-h / 2), f(w), f(h), f(cx), f(cy), f(rot), -1 if flip else 1)
def picture(path, size, x, y, w, extra=''):
    """a picture file laid with its left top corner at (x, y), w mm wide"""
    return '<image href="%s" x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="none"%s/>' % (url(path), f(x), f(y), f(w), f(w * size[1] / size[0]), extra)

KV_CHAR = (os.path.join(LIB, '02插画/主视觉图原图/人物.png'), (6299, 3543), (1258, 70, 4948, 3214))      # file, size, what is drawn
KV_BG = (os.path.join(LIB, '02插画/主视觉图原图/背景（不含阴影）.png'), (6299, 3543))
KV_FULL = (os.path.join(LIB, '02插画/主视觉图原图/完整.png'), (6299, 3543))
OFF_FULL = (os.path.join(LIB, '02插画/线下活动大屏原图/线下活动.jpg'), (7680, 4320))
OFF_CHAR = (os.path.join(LIB, '02插画/线下活动大屏原图/大屏229384984.png'), (7680, 4320), (1.09921, -534.39, -346.70))   # her cut-out and where it lies in OFF_FULL: scale, shift (feature matching, 707 of 800 matches agree)
SIL = (os.path.join(ROOT, '现场与线上物料', '素材', 'sil_light.jpg'), (2400, 2400))

# ---------------------------------------------------------------- 插画 (kept from the first round, taken further)
_done = set()
def _figure_inside(path, s, x, y):
    """the cut-out figure must lie whole inside the safe line: largest distance of any drawn pixel from the middle"""
    if path in _done: return
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; a = np.array(Image.open(path).getchannel('A').reduce(4)) > 60; ys, xs = np.nonzero(a)
    r = np.hypot(x + (xs + .5) * 4 * s, y + (ys + .5) * 4 * s).max(); _done.add(path)
    print('   figure reaches %.1f mm from the middle (safe line %.1f)' % (r, RS)); assert r <= RS, r

def I1():
    """主视觉: the user's 1:1 promo picture turned into a circle. Her scenery shows through halftone dots that thin out before the edge, she stands whole
    in front of it, the wordmark on the pale path at her side, butterflies of the same painting. New: the name of the festival on an arc BEHIND her"""
    fh = 58.0; path, size, box = KV_CHAR; s = fh / (box[3] - box[1]); fx, fy = 2.6, .6                       # whole and clear of the cut: hair tip and suitcase wheel stay inside the safe line
    cxp, cyp = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    _figure_inside(path, s, fx - cxp * s, fy - cyp * s)
    bpath, bsize = KV_BG; bw = 205.0; bx, by = -bw * .455, -bw * bsize[1] / bsize[0] * .52                    # the pale path comes up behind the wordmark, the bushes stay behind her hair
    w_pic = blob(1.5, 0, 41.5, 41.5, fade=.5); w_pale = blob(0, 0, 43.0, 43.0, fade=.3, wob=((3, .03, 2.0), (4, .03, .4)), gamma=1.0)
    o = [disc(RB, '#fbfdf3'), '<mask id="i1m" maskUnits="userSpaceOnUse" x="%s" y="%s" width="%s" height="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="#000"/><g fill="#fff">%s</g></mask>' % (
            f(-RB), f(-RB), f(2 * RB), f(2 * RB), f(-RB), f(-RB), f(2 * RB), f(2 * RB), halftone(.95, w_pic)),
         halftone(.95, lambda x, y: .6 * w_pale(x, y), colour='#e2eecb'),
         picture(bpath, bsize, bx, by, bw, ' mask="url(#i1m)"'),
         arc_text(EN, 38.5, -14, size=2.9, ls=.13, fill=GREEN),                                                                           # behind her: it ends where the tip of her hair comes over the rim
         picture(path, size, fx - cxp * s, fy - cyp * s, size[0] * s)]
    o += [bfly(6, -20.5, -24.0, 8.4, -8), bfly(2, 6.0, -30.0, 5.2, -14, True), bfly(8, 32.0, 22.5, 6.0, 6), bfly(3, -35.5, 8.5, 4.6, 0, True)]
    o += [wordmark(-22.8, -8.6, 23.0, GREEN, '#ffffff', .55)]
    o += [arc_text(ARTIST, 39.6, 180, bottom=True, size=2.2, wght=600, ls=.14, fill='#a3c253')]
    return ''.join(o)

def I2():
    """仰视图: the offline key visual from edge to edge. New: a ring of lettering that runs BEHIND her (the picture, the lettering, then her cut-out laid
    exactly over herself, only out where the lettering is). The cut is a little wider than in the first round: cut close, too little of the ring showed"""
    path, size = OFF_FULL; dia = 1.0 * size[1]; cx, cy = .425 * size[0], .5 * size[1]; k = 2 * RB / dia         # the circle taken out of the picture: as large as the picture allows, so that leaves show all round her
    cpath, csize, (cs, tx, ty) = OFF_CHAR
    o = [disc(RB, '#3c5a1c'), picture(path, size, -cx * k, -cy * k, size[0] * k),
         arc_text('HAPPY BIRTHDAY NAHIDA · HAPPY BIRTHDAY NAHIDA', 38.2, 0, size=4.0, ls=0, fill=CREAM, fit=172),                                   # over the top, and the same again along the bottom the right way up:
         arc_text('HAPPY BIRTHDAY NAHIDA · HAPPY BIRTHDAY NAHIDA', 38.2, 180, bottom=True, size=4.0, ls=0, fill=CREAM, fit=172),                    # some of it reads wherever the leaves show
         seal(*polar(38.2, 270), 1.6, CREAM), seal(*polar(38.2, 90), 1.6, CREAM),
         '<filter id="i2h" color-interpolation-filters="sRGB"><feComponentTransfer><feFuncA type="linear" slope="4" intercept="-2.6"/></feComponentTransfer></filter>'   # her soft glow and the thin veils stay out: only what is solid comes in front
         '<radialGradient id="i2g" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="%s"><stop offset="%s" stop-color="#000"/><stop offset="%s" stop-color="#fff"/></radialGradient>' % (f(RB), f(32.5 / RB), f(35.6 / RB))
         + '<mask id="i2a" maskUnits="userSpaceOnUse" x="%s" y="%s" width="%s" height="%s"><circle r="%s" fill="url(#i2g)"/></mask>' % (f(-RB), f(-RB), f(2 * RB), f(2 * RB), f(RB)),
         '<g mask="url(#i2a)">%s</g>' % picture(cpath, csize, (tx - cx) * k, (ty - cy) * k, csize[0] * cs * k, ' filter="url(#i2h)"')]
    o += [arc_text(ARTIST, 34.2, 276, size=1.9, wght=600, ls=.14, fill=CREAM)]
    return ''.join(o)

def I3(two=.62):
    """剪影: the silhouette picture in the middle, and round it one unbroken line of lettering on a green rim, the way the window of the user's ticket has it"""
    path, size = SIL; w = 78.0; rb = 35.4                                                                         # third round: the tufts and the tip of her hair now stand 3 mm from the hairline (they stood under 2 and under 3)
    o = [disc(RB, CREAM), picture(path, size, -41.9, -36.4, w), ring((rb + RB) / 2, GREEN, RB - rb), band_edge(rb, GREEN, CREAM)]
    line = EN + ' · SMR → ERT · ' + DATE + ' · ADMIT ONE TRAVELER · VALID UNTIL HER NEXT BIRTHDAY ·'               # PLACEHOLDER from 'ADMIT' on
    mid = 360 * (.5 - len(EN) / 2 / len(line))
    if two: line = EN + '<tspan fill="%s">%s</tspan>' % (mix(GREEN, CREAM, two), line[len(EN):])                 # third round: the name in cream, what follows a step paler
    o += [arc_text(line, 39.7, mid, size=2.9, ls=0, fit=358.6)]                                                  # and the line in the middle of the rim (it stood 2 mm from the inner edge and 5 from the cut)
    return ''.join(o)

# ---------------------------------------------------------------- 妲猫猫, a set of four
CATSET = {   # ground (a, b of the lattice), band (a, b), lettering on the band, the ring round her, what floats beside her (symbol, side, recolour),
             # the rings of lettering behind her (tinted towards, share in the outer ring, where the dot between her ears sits), a halo round the symbol
    'a': dict(pose='闭眼挥手', cx=5.5, ground=(CREAM_D, CREAM), band=(GREEN_D, GREEN), ink=CREAM, ring='#ffffff', sym=('气泡_心', -1, {'#fbf4ea': '#ffffff', '#9db180': GREEN}), rip=(GREEN, .32, 0.0), one=(GREEN, .42), halo=None),
    'b': dict(pose='指向', cx=6.0, ground=(CREAM_D, CREAM), band=('#4c8607', DEEP), ink=CREAM, ring='#ffffff', sym=('四叶草', -1, {'#9db180': DEEP}), rip=(GREEN, .32, 4.5), one=(GREEN, .42), halo='#ffffff'),
    'c': dict(pose='思考', cx=-3.0, ground=(GREEN_D, GREEN), band=('#d8e4b8', PALE), ink=GREEN, ring='#c9e283', sym=('气泡_点', 1, {'#fbf4ea': CREAM, '#9db180': GREEN}), rip=(CREAM, .34, -10.0), one=(CREAM, .44), halo=None),
    'd': dict(pose='竖指', cx=2.0, ground=('#d8e4b8', PALE), band=(GREEN_D, GREEN), ink=CREAM, ring='#ffffff', sym=('心_绿', 1, {'#9db180': GREEN}), rip=(CREAM, 1.0, -2.0), one=(GREEN, .38), halo='#ffffff'),
}
def S3(v='a', bg='ring', band='arc'):
    """妲猫猫: she looks out from behind a band, as on the user's badges; the band carries the flight. The pose changes and the three greens change places.
    bg, what lies behind her:   'ring' one line over the top (current) | 'rip' the three rings of the third round | 'fan' tall letters fanned out |
                                'halo' halftone dots on rings | 'rim' a pale rim that carries the name | 'none'
    band, how its lettering is set:   'arc' one large line, the small line along the rim (current) | 'label' the same with the user's FLIGHT label | 'two' two straight lines (third round)"""
    c = CATSET[v]; yb = 12.5; g0 = c['ground'][1]; tw, base = c['one']; pale = mix(g0, tw, base); o = [lattice(*c['ground'])]
    if bg == 'ring': o += [arc_text(EN, 38.4, 0, size=3.6, ls=0, fill=pale, fit=196)]                                    # ends just above the band on either side
    if bg == 'rip': o += [ripple(g0, *c['rip'])]
    if bg == 'fan': o += [fan('HAPPY BIRTHDAY', mix(g0, tw, base * .8))]                                                  # PLACEHOLDER
    if bg == 'halo': o = [disc(RB, g0), dothalo(mix(g0, tw, base * .62))]                                                 # no lattice under the dots: two patterns would fight
    if bg == 'rim': o += [ring((35.6 + RB) / 2, mix(g0, tw, base * .6), RB - 35.6), arc_text(EN, 39.6, 0, size=3.0, ls=0, fill=g0, fit=186)]
    o += [ucat(c['pose'], c['cx'], -37.2, 67.0, c['ring'])]
    bites = ''.join(disc(1.3, '#000', -RB + 1.95 + i * 3.9, yb) for i in range(int(2 * RB / 3.9) + 1))                 # round bites along the upper edge of the band: what is behind shows through them
    o += ['<mask id="s3m" maskUnits="userSpaceOnUse" x="%s" y="%s" width="%s" height="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="#fff"/>%s</mask><g mask="url(#s3m)">%s</g>' % (
            f(-RB), f(-RB), f(2 * RB), f(2 * RB), f(-RB), f(yb), f(2 * RB), f(RB), bites, lattice(*c['band']))]
    name, side, rc = c['sym']; big = name.startswith('气泡')
    o += [usym(name, side * (25.5 if big else 27.0), -15.5 if big else -13.0, 13.5 if big else 8.6, 8 * side if big else 12 * side, rc=rc, halo=c['halo'])]
    ink = c['ink']
    if band == 'two': o += [K.text('NAHIDA FES', 0, 27.3, 'middle', size=7.2, wght=700, ls=.03, fill=ink), K.text(DATE + ' · ' + SUB, 0, 33.6, 'middle', size=3.0, wght=700, ls=.2, fill=ink)]
    else:                                                                                                                # fourth round: the small line runs along the rim, on the same circle as the line behind her
        o += [K.text('NAHIDA FES', 0, 28.0, 'middle', size=8.0, wght=700, ls=.03, fill=ink), arc_text(DATE + ' · ' + SUB, 38.4, 180, bottom=True, size=3.2, wght=700, ls=.22, fill=ink)]
        if band == 'label': o += [K.text('FLIGHT', -24.2, 19.6, 'start', size=2.9, wght=700, ls=.3, fill=mix(c['band'][1], ink, .55))]   # as on the user's badges: a small label over the name of the flight
    return ''.join(o)

# ---------------------------------------------------------------- new in the second round
def mono_arc(word, r_base, h, mid=0, colour=CREAM, sw=.9, op=1.0, w=.43, gap=.2):
    """a word in tall, narrow, single-line capitals (drawn here: only the letters of BIRTHDAY) standing on a circle, feet at r_base, heads at r_base + h. w and gap in units of h"""
    W = w * h; hw = W / 2; r = W * .46; ym = -.52 * h; xt = hw - .08 * W
    G = {'B': 'M%s,0 V%s H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,%s H%s M%s,%s H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,0 H%s' % (
                f(-hw), f(-h), f(xt - r), f(r), f(r), f(xt), f(-h + r), f(ym - r), f(r), f(r), f(xt - r), f(ym), f(-hw),
                f(xt - r), f(ym), f(hw - r), f(r), f(r), f(hw), f(ym + r), f(-r), f(r), f(r), f(hw - r), f(-hw)),
         'I': 'M0,0 V%s' % f(-h),
         'R': 'M%s,0 V%s H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,%s H%s M%s,%s L%s,0' % (f(-hw), f(-h), f(hw - r), f(r), f(r), f(hw), f(-h + r), f(ym - r), f(r), f(r), f(hw - r), f(ym), f(-hw), f(-hw + .42 * W), f(ym), f(hw)),
         'T': 'M%s,%s H%s M0,%s V0' % (f(-hw), f(-h), f(hw), f(-h)),
         'H': 'M%s,0 V%s M%s,0 V%s M%s,%s H%s' % (f(-hw), f(-h), f(hw), f(-h), f(-hw), f(-.5 * h), f(hw)),
         'D': 'M%s,0 V%s H%s A%s,%s 0 0 1 %s,%s V%s A%s,%s 0 0 1 %s,0 H%s' % (f(-hw), f(-h), f(hw - 1.5 * r), f(1.5 * r), f(1.5 * r), f(hw), f(-h + 1.5 * r), f(-1.5 * r), f(1.5 * r), f(1.5 * r), f(hw - 1.5 * r), f(-hw)),
         'A': 'M%s,0 L0,%s L%s,0 M%s,%s H%s' % (f(-hw), f(-h), f(hw), f(-hw * .66), f(-.3 * h), f(hw * .66)),
         'Y': 'M%s,%s L0,%s L%s,%s M0,%s V0' % (f(-hw), f(-h), f(-.46 * h), f(hw), f(-h), f(-.46 * h))}
    wid = [0.0 if ch == 'I' else W for ch in word]; pos = [0.0]
    for i in range(1, len(word)): pos.append(pos[-1] + wid[i - 1] / 2 + gap * h + wid[i] / 2)
    rm = r_base + h / 2; total = pos[-1]; EXT.append(r_base + h + sw / 2)
    return '<g fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" opacity="%s">%s</g>' % (colour, f(sw), f(op), ''.join(
        '<path transform="rotate(%s) translate(0,%s)" d="%s"/>' % (f(mid + math.degrees((x - total / 2) / rm)), f(-r_base), G[ch]) for ch, x in zip(word, pos)))

def N1():
    """BIRTHDAY: the user's roll-up bent round. The key-visual scenery from edge to edge, BIRTHDAY in tall thin letters on an arc, and she, large, in front of it:
    her headdress and her hair cover part of the word"""
    fh = 84.0; path, size, box = KV_CHAR; s = fh / (box[3] - box[1]); fx, fy = -5.5, -15.5                    # (fx, fy) = where her face sits
    px, py = box[0] + .49 * (box[2] - box[0]), box[1] + .21 * (box[3] - box[1])                              # her face in the file
    bpath, bsize = KV_BG; bw = 215.0; bx, by = -bw * .47, -bw * bsize[1] / bsize[0] * .50
    o = [disc(RB, '#6f9440'), picture(bpath, bsize, bx, by, bw), mono_arc('BIRTHDAY', 26.8, 13.4, -2, CREAM, sw=1.05, op=.9),
         picture(path, size, fx - px * s, fy - py * s, size[0] * s)]
    o += [bfly(6, -32.5, -13.5, 7.6, -8), bfly(8, 30.5, 4.5, 5.6, 6), bfly(2, 35.0, -17.0, 4.6, -14, True)]
    o += [wordmark(20.0, 21.4, 16.5, CREAM, GREEN, .5)]
    o += [arc_text(ARTIST, 39.5, 150, bottom=True, size=2.0, wght=600, ls=.12, fill=GREEN)]
    return ''.join(o)

def N2():
    """特写: her face close, in a cream rim that carries the name the other way round from I3 (green lettering on cream)"""
    path, size = KV_FULL; rb = 35.4; dia = 1330.0; cx, cy = 3250.0, 900.0; k = 2 * rb / dia                  # the circle taken out of the picture: her whole head, the leaf, the start of the ponytail
    o = [disc(RB, CREAM), '<clipPath id="n2c"><circle r="%s"/></clipPath><g clip-path="url(#n2c)">%s</g>' % (f(rb), picture(path, size, -cx * k, -cy * k, size[0] * k)),
         ring(rb + .25, GREEN, .5), ring(rb + 1.45, GREEN, .25)]
    o += [arc_text(EN, 39.0, 0, size=2.9, ls=.2, fill=GREEN), arc_text(CN + ' · ' + SUB, 38.9, 180, bottom=True, size=3.1, wght=600, ls=.16, fill=GREEN)]
    o += [seal(*polar(39.0, a), 1.4, GREEN) for a in (90, 270)]
    return ''.join(o)

_TITLE = open(os.path.join(ROOT, '标题字_纳西妲生日快乐', '纳西妲生日快乐.svg'), encoding='utf-8').read()      # the title lettering traced for the user (viewBox 1774 x 887)
_TITLE = _TITLE[_TITLE.index('>') + 1:_TITLE.rindex('</svg>')]
def title(cx, cy, w, fill, ring_c=None, ring_w=.6):
    k = w / 1774.0; g = '<g transform="translate(%s,%s) scale(%.5f)">' % (f(cx - w / 2), f(cy - w / 4), k); o = ''
    if ring_c: o += g + _TITLE.replace('<g fill="#000000">', '<g fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round">' % (ring_c, ring_c, f(2 * ring_w / k))) + '</g>'
    return o + g + _TITLE.replace('#000000', fill) + '</g>'

def N3():
    """生日快乐: the birthday face. The title lettering as the main thing, HAPPY BIRTHDAY over it, and she looks in from the lower edge"""
    pale = mix(GREEN, CREAM, .34); o = [lattice(GREEN_D, GREEN)]
    for a in (0, 90, 180, 270): o += [arc_text('HAPPY BIRTHDAY', 38.2, a, size=3.6, ls=.42, fill=pale if a else CREAM), seal(*polar(38.2, a + 45), 1.5, CREAM if a in (0, 270) else pale)]   # third round: the same words again, paler, on round the rim and behind her
    o += [title(0, -9.0, 80.0, CREAM)]
    o += [ucat('竖指', 1.5, 12.0, 62.0, '#c9e283', 1.2)]
    o += [K.text('10.27', -22.6, 20.2, 'middle', size=4.6, wght=700, ls=.06, fill=CREAM), usym('心_绿', 24.2, 18.4, 6.4, 10, rc={'#9db180': CREAM})]                                    # moved in, clear of the ring
    return ''.join(o)

# ---------------------------------------------------------------- first round, not kept (render by name)
def T1():
    """字标: the wordmark alone in the middle, the name of the festival running round a green rim"""
    rb = 34.6; o = [lattice(CREAM_D, CREAM), ring((rb + RB) / 2, GREEN, RB - rb), band_edge(rb, GREEN, CREAM)]; rt = 39.2
    o += [arc_text(EN, rt, 0, size=2.9, ls=.2), arc_text(CN + ' · ' + SUB, rt, 180, bottom=True, size=3.25, wght=600, ls=.16)]
    o += [seal(*polar(rt, a), 1.5, CREAM) for a in (90, 270)]
    o += [wordmark(0, -2.8, 44.0, GREEN), K.text(DATE, 0, 22.8, 'middle', size=3.5, wght=700, ls=.3, fill=GREEN)]
    return ''.join(o)

def T2():
    """邮戳: the coaster has been postmarked. One large cancel, a little off the middle and tilted, its wavy lines running off the edge"""
    cx, cy, r, tilt = -8.2, .6, 31.0, -9.0; g = GREEN; o = [disc(RB, CREAM)]
    p = [ring(r, g, 1.0), ring(r - 7.6, g, .5), arc_text('SUMERU POST', r - 3.8, 0, size=3.1, ls=.3, fill=g), arc_text('提瓦特 · 须弥', r - 3.8, 180, bottom=True, size=3.2, wght=600, ls=.3, fill=g)]
    p += [seal(*polar(r - 3.8, a), 1.25, g) for a in (90, 270)]
    hw = math.sqrt((r - 7.6) ** 2 - 5.2 ** 2)                                                   # the date bar: two chords of the inner ring
    p += ['<path d="M%s,-5.2 H%s M%s,5.2 H%s" stroke="%s" stroke-width=".5" fill="none"/>' % (f(-hw), f(hw), f(-hw), f(hw), g),
          K.text(DATE, 0, 2.75, 'middle', size=7.6, wght=700, ls=.02, fill=g),
          K.text('THE 4TH', 0, -9.6, 'middle', size=3.2, wght=700, ls=.34, fill=g), K.text('NAHIDA FES', 0, 12.7, 'middle', size=3.2, wght=700, ls=.3, fill=g)]
    w = []                                                                                       # six wavy lines from the cancel to beyond the edge
    for k in range(6):
        y = -10.5 + k * 4.2; x = r + 2.6; d = 'M%s,%s' % (f(x), f(y)); n = 0
        while x < 2 * RB: d += ' q2.3,%s 4.6,0' % ('-2.1' if n % 2 == 0 else '2.1'); x += 4.6; n += 1
        w.append('<path d="%s" fill="none" stroke="%s" stroke-width=".95" stroke-linecap="round"/>' % (d, g))
    o.append('<g transform="translate(%s,%s) rotate(%s)">%s%s</g>' % (f(cx), f(cy), f(tilt), ''.join(p), ''.join(w)))
    return ''.join(o)

def T3():
    """航线: SMR above, ERT below, each as large as the half it stands in; the leaf that travels sits on the line between them"""
    o = ['<clipPath id="t3u"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>' % (f(-RB), f(-RB), f(2 * RB), f(RB)),
         lattice(CREAM_D, CREAM), '<g clip-path="url(#t3u)">%s</g>' % lattice(GREEN_D, GREEN),
         '<rect x="%s" y="0" width="%s" height=".7" fill="%s"/><rect x="%s" y=".7" width="%s" height=".5" fill="%s"/>' % (f(-RB), f(2 * RB), CREAM, f(-RB), f(2 * RB), GREEN)]
    s = 23.0
    o += [K.text('SMR', 0, -7.4, 'middle', size=s, wght=700, ls=.01, fill=CREAM), K.text('ERT', 0, 8.6 + .72 * s, 'middle', size=s, wght=700, ls=.01, fill=GREEN)]
    o += [K.text('FROM　须弥 SUMERU', 0, -29.6, 'middle', size=3.0, wght=700, ls=.2, fill=CREAM), K.text('TO　地球 EARTH', 0, 32.2, 'middle', size=3.0, wght=700, ls=.2, fill=GREEN)]
    o += [disc(5.6, CREAM, 0, .6), ring(5.6, GREEN, .5, 0, .6), uleaf(0, .6, 6.6, 180, GREEN)]
    return ''.join(o)

sys.path.insert(0, os.path.join(ROOT, '现场与线上物料'))
import vis as V                          # read only: the frame, the mark and the icon of her skill, drawn there after the user's screenshots and sketch

def S1():
    """降落点: her skill's frame bent into a ring, its mark in the middle, and a line asking the cup to land here"""
    g = GREEN; rf = 31.0; L = 4.3; o = [lattice(CREAM_D, CREAM), ring(rf, g, .3)]
    for k in range(4):                                                                           # a flower at top, right, bottom and left, two petals along the ring; three beads either side, as on the square frame
        a = 90 * k; o.append(V.eflower(*polar(rf, a), L, g, rot=a))
        for d0, r in ((1.63 * L, .32 * L), (2.45 * L, .25 * L), (3.27 * L, .135 * L)):
            for sgn in (-1, 1): o.append(disc(r, g, *polar(rf, a + sgn * math.degrees(d0 / rf))))
    o += [V.ereticle(0, 0, 11.0, g, faint=.4)]
    o += [arc_text('LANDING ZONE · ERT', 39.2, 0, size=2.8, ls=.26, fill=g), arc_text('请将杯子降落在此处', 39.0, 180, bottom=True, size=3.1, wght=600, ls=.24, fill=g)]
    return ''.join(o)

def S2():
    """技能图标: the coaster is the button of her elemental skill"""
    o = [lattice(GREEN_D, GREEN), V.eicon(0, 0, 30.5, CREAM, ground=GREEN)]
    o += [arc_text('ALL SCHEMES TO KNOW', 38.6, 0, size=2.8, ls=.3), arc_text('所闻遍计', 38.6, 180, bottom=True, size=3.4, wght=600, ls=.6)]
    return ''.join(o)

FACES = {'I1': ('主视觉', I1), 'I2': ('仰视图', I2), 'I3': ('剪影', I3), 'I3_1': ('剪影_一种深浅', lambda: I3(0)),
         'S3a_rip': ('妲猫猫_挥手_三圈', lambda: S3('a', 'rip', 'two')), 'S3a_fan': ('妲猫猫_挥手_拉长字', lambda: S3('a', 'fan')), 'S3a_halo': ('妲猫猫_挥手_网点光环', lambda: S3('a', 'halo')),
         'S3a_rim': ('妲猫猫_挥手_浅色边带', lambda: S3('a', 'rim')), 'S3c_fan': ('妲猫猫_思考_拉长字', lambda: S3('c', 'fan')), 'S3c_halo': ('妲猫猫_思考_网点光环', lambda: S3('c', 'halo')),
         'S3a_two': ('妲猫猫_挥手_两行', lambda: S3('a', 'ring', 'two')), 'S3a_label': ('妲猫猫_挥手_FLIGHT', lambda: S3('a', 'ring', 'label')),
         'S3a': ('妲猫猫_挥手', lambda: S3('a')), 'S3b': ('妲猫猫_指向', lambda: S3('b')), 'S3c': ('妲猫猫_思考', lambda: S3('c')), 'S3d': ('妲猫猫_竖指', lambda: S3('d')),
         'N1': ('BIRTHDAY', N1), 'N2': ('特写', N2), 'N3': ('生日快乐', N3),
         'T1': ('字标', T1), 'T2': ('邮戳', T2), 'T3': ('航线', T3), 'S1': ('降落点', S1), 'S2': ('技能图标', S2)}      # the last five: first round, not kept
CURRENT = ('I3', 'N3', 'S3a', 'S3b', 'S3c', 'S3d')                       # the six the organisers chose
ALT = ('S3a_fan', 'S3a_halo', 'S3a_rim', 'S3c_fan', 'S3c_halo', 'S3a_two', 'S3a_label', 'S3a_rip', 'I3_1')   # other ways, for comparison in the overview only (输出/备选/, 300 dpi)

# ---------------------------------------------------------------- output
IDEA = {'I3': '和上一轮一样', 'N3': '和上一轮一样',
        'S3a': '奶白底，主绿带', 'S3b': '奶白底，深一档的带', 'S3c': '主绿底，浅绿带', 'S3d': '浅绿底，主绿带',
        'S3a_fan': '<b>拉长字</b>照易拉宝的细长字，绕着她立成一圈', 'S3c_fan': '<b>拉长字</b>主绿底上的样子', 'S3a_halo': '<b>网点光环</b>网点一圈圈往里变小', 'S3c_halo': '<b>网点光环</b>主绿底上的样子',
        'S3a_rim': '<b>浅色边带</b>活动名反白在一条浅边上', 'S3a_two': '<b>两行</b>上一轮的排法', 'S3a_label': '<b>加 FLIGHT 小标签</b>照你工作证的写法', 'S3a_rip': '上一轮的三圈', 'I3_1': '字圈只用一种深浅'}
ROWS = (('妲猫猫四款（现稿）：身后只留一圈，色带的小字改成沿边的弧线，上下合成一圈', ('S3a', 'S3b', 'S3c', 'S3d'), 660),
        ('背景的其他做法，供对照', ('S3a_fan', 'S3c_fan', 'S3a_halo', 'S3c_halo'), 660),
        ('再一种背景，和色带的另外两种排法（挥手款）', ('S3a_rim', 'S3a_two', 'S3a_label'), 660),
        ('这一轮没有动的两面', ('I3', 'N3'), 660))
def p_print(k): return os.path.join(OUT, '备选', '杯垫_%s_%s.png' % (k, FACES[k][0])) if k in ALT else os.path.join(PRINT, '杯垫_%s_%s（印刷）.png' % (k, FACES[k][0]))
def p_marked(k): return os.path.join(OUT, '刀线示意', '杯垫_%s_%s（刀线示意）.png' % (k, FACES[k][0]))

def face_svg(key, dpi=DPI, marks=False):
    del EXT[:]; _uid[0] = 0
    body = '<clipPath id="bleed"><circle r="%s"/></clipPath><g clip-path="url(#bleed)">%s</g>' % (f(RB), FACES[key][1]())
    assert not EXT or max(EXT) <= RS, (key, 'lettering on an arc reaches %.2f mm, safe line %.1f' % (max(EXT), RS))
    if marks: body += ring(R, '#ff0000', .25) + ring(RS, '#ff0000', .15, extra=' stroke-dasharray="1.2 1"')
    return K.svg_doc(body, -RB - 1, -RB - 1, 2 * RB + 2, 2 * RB + 2, dpi=dpi)

def render(keys):
    from PIL import Image
    os.makedirs(PRINT, exist_ok=True); os.makedirs(os.path.join(OUT, '刀线示意'), exist_ok=True); os.makedirs(os.path.join(OUT, '备选'), exist_ok=True)
    for k in keys:
        dpi = 300 if k in ALT else DPI; svg, pw, ph = face_svg(k, dpi=dpi); p = p_print(k); K.render_svg(svg, p, pw, ph, os.path.dirname(p))
        im = Image.open(p).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); bg.convert('RGB').save(p, dpi=(dpi, dpi))
        if k not in ALT: svg, pw, ph = face_svg(k, dpi=300, marks=True); K.render_svg(svg, p_marked(k), pw, ph, OUT)
        print(k, FACES[k][0])
    svg, pw, ph = K.svg_doc(ring(R, '#ff0000', .25), -RB - 1, -RB - 1, 2 * RB + 2, 2 * RB + 2, dpi=DPI)
    K.render_svg(svg, os.path.join(PRINT, '杯垫（刀线）.png'), pw, ph, PRINT); open(os.path.join(PRINT, '杯垫（刀线）.svg'), 'w', encoding='utf-8').write(svg)

def overview():
    side = 2 * RB + 2; rows = []; hh = 0
    def one(c, Dp, cap, cup=False):
        k = Dp / D; lid = '<div class="cup" style="width:%.0fpx;height:%.0fpx;left:%.0fpx;top:%.0fpx"></div>' % (2 * CUP * k, 2 * CUP * k, (R - CUP) * k, (R - CUP) * k) if cup else ''
        return ('<div class="one" style="width:%dpx"><div class="disc" style="width:%dpx;height:%dpx"><img src="%s" style="width:%.1fpx;left:%.1fpx;top:%.1fpx">%s</div>%s</div>'
                % (Dp, Dp, Dp, p_print(c), side * k, -(side - D) / 2 * k, -(side - D) / 2 * k, lid, cap))
    for title_, keys, Dp in ROWS:
        def cap(c):
            if c in ALT: return '<div class="cap">%s</div>' % IDEA[c]
            return '<div class="cap"><b>%s　%s</b>%s</div>' % (c, FACES[c][0].replace('_', ' · '), IDEA[c])
        cells = ''.join(one(c, Dp, cap(c)) for c in keys if os.path.exists(p_print(c)))
        rows.append('<div class="h">%s</div><div class="row%s">%s</div>' % (title_, ' two' if len(keys) < 4 else '', cells)); hh += 84 + Dp + 26 + 125 + 70
    cups = ''.join(one(c, 400, '<div class="cap s">%s</div>' % c, cup=True) for c in CURRENT if os.path.exists(p_print(c)))
    rows.append('<div class="h">放上杯子以后（杯底按 60 mm）</div><div class="row">%s</div>' % cups); hh += 84 + 400 + 80 + 70
    body = '<div class="col">%s<div class="note">直径 %d mm，四周各 %d mm 出血；沿边排的字离裁切边不少于 %d mm（妲猫猫和她身后的字是有意被色带、下缘挡住的）。每面各自独立，可以任意两面配成正反。<br>尺寸是我按常见纸杯垫假设的；妲猫猫四款现稿上的字都是你已经在用的写法；拉长字的 HAPPY BIRTHDAY、N3 的 10.27 是占位，拉长字的字母是我用单线画的，不是字体。</div></div>' % (''.join(rows), D, BLEED, SAFE)
    css = '''.col{position:absolute;left:300px;top:610px;width:3000px}.h{font-size:54px;font-variation-settings:'wght' 700,'BEVL' 100;margin:0 0 30px}
.row{display:flex;justify-content:space-between;margin-bottom:70px}.row.two{justify-content:center;gap:210px}.disc{position:relative;border-radius:50%;overflow:hidden;box-shadow:0 14px 30px rgba(60,80,10,.22),0 0 0 2px rgba(74,99,1,.16)}
.disc img{position:absolute;display:block}.cap{font-size:38px;color:#4a6301;margin-top:26px;text-align:center;line-height:1.45}.cap b{display:block;color:#84b403;font-size:44px;font-variation-settings:'wght' 700,'BEVL' 100}
.cap.s{font-size:34px;margin-top:14px}.cup{position:absolute;border-radius:50%;background:rgba(255,255,255,.8);box-shadow:0 0 0 2px rgba(74,99,1,.35)}
.note{font-size:40px;line-height:1.6;color:#4a6301}'''
    K.preview_sheet('线下庆典物料 · 圆形杯垫（第四轮 · 选中的六面）', body, os.path.join(OUT, '杯垫_总览.png'), OUT, w=3600, h=610 + hh + 150 + 230, css=css,
                    note='第四轮 · 未定稿 · 尺寸为假设，文案为占位')

if __name__ == '__main__':
    keys = [a for a in sys.argv[1:] if a in FACES] or list(CURRENT) + list(ALT)
    if '--sheet' not in sys.argv: render(keys)
    overview(); print('ok')
