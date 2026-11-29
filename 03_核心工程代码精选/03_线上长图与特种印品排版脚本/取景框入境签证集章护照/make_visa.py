#!/usr/bin/env python3
"""集章卡 · 签证页版（固化稿 v1，2026-10-06）: the version the organisers picked, with the stamp places turned into the viewfinder of Nahida's elemental skill.

The idea: this is her entry visa (须弥 → 地球). At each of the three stations she "frames" the place with 所闻遍计 and it is stamped: a stamp is the mark she leaves.
  front   a green header band; her photo straddles the band and the page; the data of the visa; three viewfinder frames to be stamped; the machine-readable strip
  back    the cover, bright green instead of the earlier deep green: one large viewfinder with the mark in its middle; how to collect, in a light strip
The viewfinder, its beads and the mark are the ones measured from the user's clean screenshot and sketch (vis.eframe / vis.ereticle); they are placed, not redrawn.
Fixed: the layout, the elements, the colours. Still open (see the two blocks below the imports): the size of the card and of the stamps, and three pieces of wording.
Outputs: 印刷稿/ (front and back, 600 dpi, 3 mm bleed, PNG and SVG), 输出/集章卡_签证页_总览.png, 输出/集章卡_签证页_规格标注.png.

  python3 make_visa.py          print files (600 dpi, 3 mm bleed) and the overview
  python3 make_visa.py --fast   overview only
"""
import math, os, sys
MINE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(MINE)                # not called HERE: `from vis import *` brings its own HERE
sys.path.insert(0, os.path.join(ROOT, '现场与线上物料'))
from vis import *                                                     # shared kit: read only (line A owns it)
import vis as V
import subprocess, time
def _retry(fn):
    """several sessions render at the same time and headless Chrome now and then exits with an error although nothing is wrong: try again"""
    def run(*a, **k):
        for _ in range(3):
            try: return fn(*a, **k)
            except subprocess.CalledProcessError: time.sleep(2)
        return fn(*a, **k)
    return run
shoot, sheet = _retry(V.shoot), _retry(V.sheet)
OUT = os.path.join(MINE, '输出'); PR = os.path.join(MINE, '印刷稿')
VERSION = 'v1 · 2026-10-06'                                          # the design is fixed at this state; what is still open is listed below and changes nothing in the layout

# ---------------------------------------------------------------- size (assumed until the printer and the stamps are known): change here, everything follows
W, H, B, CORNER = 148.0, 100.0, 3.0, 3.0                             # trimmed card, bleed, corner radius (mm)
FS = 28.0                                                            # side of a viewfinder frame
STAMP_MAX = FS - 2.0                                                 # the largest stamp face that stays clear of the frame's beads
SAFE = 4.0                                                           # nothing that must survive lies closer than this to the trim
X0, X1, YC = 32.0, 138.0, 55.2                                       # the wide column; the height of the frames' centres
FRAMES = [(X0 + FS / 2 + k * (X1 - X0 - FS) / 2, YC) for k in range(3)]    # centres of the three frames (the stamp job reads these)

# ---------------------------------------------------------------- wording: PLACEHOLDER = mine, to be replaced by the organisers'; the rest is the fiction of the card
STOPS = [('01', '第一站'), ('02', '第二站'), ('03', '第三站')]            # PLACEHOLDER: names of the three stations
REMARK = ('集齐三枚入境章', '兑换纪念奖励')                               # PLACEHOLDER: two short lines
HOWTO = [('在三个集章点', '各盖一枚入境章'), ('集齐三枚', '前往兑奖处'), ('兑换纪念奖励', '每卡限兑一次')]   # PLACEHOLDER
DATE, FLIGHT, GATE = '2026.10.24', 'NHD 1027', '4'                   # the date of the offline day; flight and gate are the running joke of the travel set
HOLDER, VISA_TYPE, COMPANION = '纳西妲 NAHIDA', '所闻遍计', '同行旅行者 ACCOMPANIED BY'
EVENT = '2026 第四届纳西妲生日会'
CREDIT = '插画  @主视觉画师'                                        # the photo is cut from the offline key visual
FINE = '本活动为非营利性玩家同人企划，与「原神」官方无关，不代表官方立场'

PAGE, CLEAN, STRIP, HINT = CR, '#fcfdf5', '#eef5d6', '#e2ecc8'

def lab(s, x, y, c=INK2, anchor='start'): return text(s, x, y, 1.6, c, anchor, 600, .16)
def val(s, x, y, c=G, size=2.7, anchor='start'): return text(s, x, y, size, c, anchor, 600, .04)
def field(label, value, x, y): return lab(label, x, y) + val(value, x, y + 3.75)

def frame(cx, cy, s=FS, colour=G, hint=True, fill=CLEAN):
    """one viewfinder to be stamped: a clean square to stamp on, the frame, and the faint mark of the target in its middle"""
    u = s / 11.1 / 3.6; o = rect(cx - s / 2, cy - s / 2, s, s, fill) if fill else ''
    if hint: o += ereticle(cx, cy, .163 * s, HINT, .05)
    return o + eframe(cx - s / 2, cy - s / 2, s, s, u, colour, hair=.18)

def mock_stamp(cx, cy, k):
    """only for the overview: what a frame looks like once stamped. The real stamps are a separate job; this one is a stand-in (the mark her skill leaves, with the number of the station)"""
    ink = '#4f7a00'; rot = (-9, 7, -4)[k]
    return tilt('<g opacity=".86">%s%s%s</g>' % (quatre(cx, cy, 11.2, ink, 1.15), circle(cx, cy, 5.6, 'none', ink, .3), text('%02d' % (k + 1), cx, cy + 2.0, 5.4, ink, 'middle', 700)), rot, cx, cy)

def photo_id(x, y, w, h):
    """her photo: the offline key visual, cropped like a photo for a document; a round seal across its corner"""
    r = 1.5; shape = '<rect x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (f(x), f(y), f(w), f(h), f(r))
    o = rr(x - .9, y - .9, w + 1.8, h + 1.8, r + .9, CLEAN, ' stroke="%s" stroke-width=".2"' % G) + pic('off_full', x, y, w, h, .458, .335, 1.95, 'vph', shape)
    sx, sy = x + w - 2.4, y + h - 2.8
    return o + tilt(circle(sx, sy, 4.0, CLEAN, G, .3) + circle(sx, sy, 3.25, 'none', G, .14) + seal(sx, sy, 2.15, G), -14, sx, sy)

def front(stamped=()):
    """two columns, as on a document: a narrow one (her photo, the remark, the type of visa) and a wide one starting at X0 (the data, the three frames)"""
    band = 16.0; ytop = 21.4; yc = YC; s = FS; lx = 19.2
    o = [lattice(-B, -B, W + B, H + B, W / 2, CRD, CR, 7.0, 'vf'),
         rect(-B, -B, W + 2 * B, band + B, G), rect(-B, band, W + 2 * B, .65, CR), rect(-B, band + .65, W + 2 * B, .65, G),
         text('VISA', X0, 11.3, 6.6, CR, 'start', 700, .06), text('入境签证', X0 + 20.8, 11.1, 4.3, CR, 'start', 600, .1), text('SUMERU  →  EARTH', X0 + 43.5, 10.7, 1.95, CR, 'start', 600, .16),
         wordmark(X1 - 5.6, 7.2, 12.5, G, CR, ring_w=.34),
         photo_id(10.4, 8.2, 17.6, 22.4),
         field('持证人 HOLDER', HOLDER, X0, ytop), field('日期 DATE', DATE, X0 + 37, ytop), field('航班 FLIGHT', FLIGHT, X0 + 66, ytop), field('登机口 GATE', GATE, X0 + 92, ytop),
         lab(COMPANION, X0, ytop + 8.6), line(X0, ytop + 13.0, X0 + 58, ytop + 13.0, G, .2), field('入境次数 ENTRIES', '%02d' % len(STOPS), X0 + 66, ytop + 8.6),
         # the narrow column, under the photo
         lab('备注 REMARKS', 10.4, 41.0), text(REMARK[0], 10.4, 45.0, 2.1, G, 'start', 600, .02), text(REMARK[1], 10.4, 48.5, 2.1, G, 'start', 600, .02),
         eicon(lx, 62.4, 7.0, G, CLEAN), lab('类型 TYPE', lx, yc + s / 2 + 6.9, INK2, 'middle'), text(VISA_TYPE, lx, yc + s / 2 + 10.8, 2.6, G, 'middle', 600, .1)]          # its caption sits on the same lines as the captions of the frames
    for k, (n, zh) in enumerate(STOPS):
        cx = FRAMES[k][0]
        o += [frame(cx, yc, s), mock_stamp(cx, yc, k) if k in stamped else '', text('ENTRY ' + n, cx, yc + s / 2 + 6.9, 1.9, G, 'middle', 600, .16), text(zh, cx, yc + s / 2 + 10.8, 2.6, G, 'middle', 600, .1)]
    ys = 84.2
    o += [rect(-B, ys, W + 2 * B, H + B - ys, STRIP), rect(-B, ys, W + 2 * B, .2, SP)]
    mrz = "font-family:Menlo,'Courier New',monospace;font-size:3.0px;letter-spacing:.72px;fill:%s" % INK2
    l1 = ('V<SMRKUSANALI<<NAHIDA' + '<' * 44)[:44]; l2 = ('NHD1027<<4SMR2610248ETH' + '<' * 44)[:42] + '%02d' % len(STOPS)
    for y_, s_ in ((89.5, l1), (94.0, l2)): o.append('<text x="%s" y="%s" text-anchor="middle" style="%s">%s</text>' % (f(W / 2), f(y_), mrz, s_.replace('<', '&lt;')))
    return ''.join(o)

def chip(x, y, c): return '<g transform="translate(%s,%s)" fill="none" stroke="%s" stroke-width=".3"><rect x="-4" y="-2.5" width="8" height="5" rx="1"/><circle r="1.25"/><path d="M-4,0 H-1.25 M1.25,0 H4"/></g>' % (f(x), f(y), c)
def back():
    ys = 73.4; ex, ey, es = 40.0, 36.0, 37.0; tx = 104.0
    o = [rect(-B, -B, W + 2 * B, H + 2 * B, GD), '<clipPath id="vbk"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath><path d="%s" fill="%s" clip-path="url(#vbk)"/>' % (f(-B), f(-B), f(W + 2 * B), f(ys + B), K.pattern(-B - 4, -B - 4, W + B + 4, ys + 4, 7.0, cx=W / 2), G),
         # the emblem: the viewfinder, with the mark of the target in its middle
         eframe(ex - es / 2, ey - es / 2, es, es, es / 11.1 / 3.6, CR, hair=.26), ereticle(ex, ey, .163 * es, CR, .045, faint=.5),
         wordmark(tx, 22.6, 30, G, CR, ring_w=.5), text('PASSPORT', tx + 1.0, 44.6, 4.3, CR, 'middle', 600, .34), line(tx - 21, 48.0, tx + 21, 48.0, CR, .22),
         text('集章护照', tx + .9, 54.4, 3.4, CR, 'middle', 600, .34), text('SUMERU  →  EARTH', tx + .2, 60.4, 1.85, CR, 'middle', 600, .22),
         text(FLIGHT, 10, 68.2, 1.85, CR, 'start', 600, .2), text(EVENT, W / 2, 68.3, 2.3, CR, 'middle', 500, .14), chip(W - 14, 67.4, CR),
         rect(-B, ys - 1.3, W + 2 * B, .65, CR), rect(-B, ys, W + 2 * B, H + B - ys, CR),
         text('HOW TO', 10, ys + 6.2, 1.9, G, 'start', 600, .16), text('集章方式', 23.4, ys + 6.3, 2.7, G, 'start', 700, .12), line(38.6, ys + 5.5, W - 10, ys + 5.5, G, .2)]
    for i, (a, b_) in enumerate(HOWTO):
        x = 10 + i * 44.5
        o += [text('%02d' % (i + 1), x, ys + 15.6, 6.4, SP, 'start', 700), text(a, x + 10.4, ys + 12.4, 2.5, G, 'start', 600, .04), text(b_, x + 10.4, ys + 16.2, 2.5, G, 'start', 600, .04)]
    o += [text(FINE, 10, ys + 22.6, 1.6, INK2, 'start', 500, .04), text(CREDIT, W - 10, ys + 22.6, 1.5, INK2, 'end', 500, .1)]
    return ''.join(o)

def spec():
    """the sheet that goes with the files: sizes, where the stamps go and how large they may be, colours, type, and which words are still placeholders"""
    ox, oy = 20.0, 26.0; SW, SH = 262.0, 150.0; red, blue, ink = '#e02020', '#1583d8', '#4a6402'; t = lambda s_, x, y, size=2.6, c=ink, a='start', w=500: text(s_, x, y, size, c, a, w, .02)
    card = '<g transform="translate(%s,%s)">' % (f(ox), f(oy)) + '<clipPath id="spc"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath><g clip-path="url(#spc)">%s</g>' % (f(-B), f(-B), f(W + 2 * B), f(H + 2 * B), front())
    card += ('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".2" stroke-dasharray="1.2 1"/>' % (f(-B), f(-B), f(W + 2 * B), f(H + 2 * B), '#888')
             + '<rect x="0" y="0" width="%s" height="%s" rx="%s" fill="none" stroke="%s" stroke-width=".3"/>' % (f(W), f(H), f(CORNER), red)
             + '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="none" stroke="%s" stroke-width=".2" stroke-dasharray=".4 1"/>' % (f(SAFE), f(SAFE), f(W - 2 * SAFE), f(H - 2 * SAFE), f(max(0, CORNER - 1)), blue))
    (c0, yc), (c1, _), (c2, _) = FRAMES; orange = '#e08a00'
    card += circle(c1, yc, STAMP_MAX / 2, 'none', orange, .3, ' stroke-dasharray="1.4 1"') + t('章面 ≤ %g' % STAMP_MAX, c1, yc + 1, 2.6, orange, 'middle', 700)
    card += dim(c2 - FS / 2, yc - FS / 2 - 4.6, c2 + FS / 2, yc - FS / 2 - 4.6, '%g' % FS, orange, 2.4) + dim(c1, yc + FS / 2 + 15, c2, yc + FS / 2 + 15, '中心距 %g' % (c2 - c1), orange, 2.4)
    card += dim(0, H + B + 6, W, H + B + 6, '成品 %g mm' % W, red, 2.8) + dim(-B - 6, 0, -B - 6, H, '成品 %g mm' % H, red, 2.8) + dim(W + B + 5, 0, W + B + 5, yc, '框中心 %g' % yc, orange, 2.4) + '</g>'
    x = 186.0; y = 26.0; o = [rect(0, 0, SW, SH, '#fbfbf6'), t('集章卡 · 签证页版 · 规格标注', 20, 13, 5.2, ink, 'start', 700), t(VERSION + ' · 尺寸为暂定，改脚本开头的数字即可整体跟随', 20, 19, 2.5, INK2), card]
    def block(title, rows, y):
        o.append(t(title, x, y, 3.1, ink, 'start', 700)); y += 5.2
        for r_ in rows: o.append(t(r_, x, y, 2.45, ink)); y += 4.1
        return y + 3.2
    y = block('尺寸', ['成品 %g × %g mm，圆角 %g mm' % (W, H, CORNER), '四边出血 %g mm（灰色虚线）' % B, '重要内容离裁切线不少于 %g mm（蓝色点线）' % SAFE, '取景框 %g × %g mm，共 %d 个' % (FS, FS, len(FRAMES)), '印章章面不大于 %g mm，圆章方章都可' % STAMP_MAX], y)
    o.append(t('颜色（RGB，印前需转 CMYK 校色）', x, y, 3.1, ink, 'start', 700)); y += 4.4
    for i, (nm, c_) in enumerate((('亮绿', G), ('亮绿暗纹', GD), ('米白', CR), ('菱格浅色', CRD), ('章位底色', CLEAN), ('机读码条', STRIP), ('小字绿', INK2), ('编号浅绿', SP))):
        cx_ = x + (i % 2) * 36; cy_ = y + (i // 2) * 6.4; o.append(rr(cx_, cy_, 7, 4.6, .8, c_, ' stroke="#00000022" stroke-width=".15"') + t('%s %s' % (nm, c_), cx_ + 8.6, cy_ + 3.5, 2.2, ink))
    y += 4 * 6.4 + 4.0
    y = block('字体', ['阿里妈妈方圆体 VF（字重 500–700）', '机读码两行：Menlo'], y)
    y = block('仍是占位、等主办方给的文字', ['三站的名字（现为第一站、第二站、第三站）', '备注两行（集齐三枚入境章 / 兑换纪念奖励）', '背面集章方式三步'], y)
    block('不属于占位（卡片的设定）', ['持证人、类型、同行旅行者、航班 NHD 1027、登机口 4', '日期 2026.10.24（线下当天）'], y)
    return ''.join(o), SW, SH

def main():
    fast = '--fast' in sys.argv; figs = []
    for name, fn in (('正面', front), ('背面', back)):
        body = fn(); mask = '<mask id="trim"><rect x="0" y="0" width="%s" height="%s" rx="%s" fill="#fff"/></mask>' % (f(W), f(H), f(CORNER))
        if not fast:
            V.FULL = True; shoot(os.path.join(PR, '集章卡_签证页_%s_print.png' % name), body, -B, -B, W + 2 * B, H + 2 * B, int((W + 2 * B) / 25.4 * 600)); V.FULL = False
        figs.append((shoot(os.path.join(OUT, '_v_%s.png' % name), '<g mask="url(#trim)">%s</g>' % body, 0, 0, W, H, 1650, mask), name))
    figs.append((shoot(os.path.join(OUT, '_v_示意.png'), '<g mask="url(#trim)">%s</g>' % front(stamped=(0, 1)), 0, 0, W, H, 1650, mask), '盖章后示意（图里的章只是占位，印章另做）'))
    sheet('集章卡 · 签证页版 · 章位是「所闻遍计」的取景框', [(1040, figs[:2]), (1040, figs[2:])], os.path.join(OUT, '集章卡_签证页_总览.png'), note='固化稿 %s · 暂按 %g × %g mm，取景框边长 %g mm（章面不大于 %g mm）· 站名、备注、集章方式是占位' % (VERSION, W, H, FS, STAMP_MAX))
    body, sw, sh = spec(); shoot(os.path.join(OUT, '集章卡_签证页_规格标注.png'), body, 0, 0, sw, sh, 3144)
    for fn_ in os.listdir(OUT):
        if fn_.startswith('_v_'): os.unlink(os.path.join(OUT, fn_))
    print('ok')

if __name__ == '__main__':
    main()
