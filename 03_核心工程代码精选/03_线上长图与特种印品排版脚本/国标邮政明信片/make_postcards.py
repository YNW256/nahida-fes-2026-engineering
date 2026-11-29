#!/usr/bin/env python3
"""Flat postcards, 148 x 100 mm with 3 mm bleed: no illustration, only the user's 妲猫猫 and the flat material of the set.
Two families of picture sides, several tries each (user, 2026-10-08):
  C  妲猫猫 on her own
  T  travel papers: boarding pass, baggage tag, a page of entry stamps, an arrival card
and one address side for all of them, laid out after YZ/T 0190-2023 明信片, figure A.1 (user, 2026-10-09: "按照标准重排").
In that standard the address side is called 正面. The first draft (A6, 148 x 105, free back) is in 归档_A6版_20261009/.

The look follows the user's own finished pieces (工作证, 集章卡, 门票): three greens and cream, colour bands with the "gap + hairline"
or a row of round bites, the lattice tone on tone, few and large elements, labels as 中文 + SPACED CAPITALS, one cat cut by a band or frame.
Copy: route, flight, gate and the lines taken from the user's ticket are theirs; everything else is a PLACEHOLDER (marked # PLACEHOLDER).

    python3 make_postcards.py              every card: 输出/单张/*.png (12 px per mm, no bleed), 输出/明信片_平面_总览.png
    python3 make_postcards.py T1 C2        only these, into 输出/试/        (add --safe for the trim and safe lines)
    python3 make_postcards.py --print      also 印刷稿/*_print.png (600 dpi, with bleed) and .svg
"""
import math, os, sys
from pc import *
import pc
HB = H + 3                                           # the lower end of everything that bleeds off the bottom

# ================================================================ T1 登机牌
def t1():
    """the whole card is the pass: a main part and a stub in the third tone, parted by a dotted line. The route is the large thing"""
    XS, YT, YB = 108.0, 22.0, 73.5; o = []
    o += [panel(-3, -3, 151, YT, G, cx=74), panel(-3, YT, XS, YB, CREAM, cx=74), panel(XS, YT, 151, YB, PALE, cx=74), panel(-3, YB, 151, HB, G, cx=74)]
    o += [hedge(YT, -3, XS, G, CREAM), hedge(YT, XS, 151, G, PALE), scallop(YB, -3, XS, CREAM), scallop(YB, XS, 151, PALE)]
    o += [dots(XS, YT + 4.2, XS, YB - 3.6, G, .5, 1.6), circle(XS, YT + .7, 1.75, CREAM), circle(XS, YB, 1.75, CREAM)]
    # band: what it is, and whose
    o += [T('BOARDING PASS', 9, 13.8, 7.2, CREAM, wght=700, ls=.06), T('登机牌', 9 + tw('BOARDING PASS', 7.2, 700, .06) + 3.4, 13.8, 4.7, CREAM, wght=700, ls=.08)]
    o.append(wordmark((XS + W) / 2, YT / 2 + .2, 16.0, CREAM))
    # the route
    s = 17.2; yb = 48.2; x0, x1 = 8.3, 102.2; a = x0 + tw('SMR', s, 700, .01); b = x1 - tw('ERT', s, 700, .01); ym = yb - .36 * s
    o += [label('出发', 'FROM', 9, 30.4, G), label('到达', 'TO', 102, 30.4, G, 'end')]
    o += [T('SMR', x0, yb, s, G, wght=700, ls=.01), T('ERT', x1, yb, s, G, 'end', 700, .01)]
    o += [plane((a + b) / 2 + 2.2, ym, 10.5, G), dots(a + 2.6, ym, (a + b) / 2 - 4.4, ym, G, .62, 1.75)]
    o += [T('须弥', 9, 54.5, 3.2, G, wght=600, ls=.08), T('SUMERU', 9 + tw('须弥', 3.2, 600, .08) + 1.9, 54.5, 3.0, G, wght=700, ls=.16),
          T('EARTH', 102, 54.5, 3.0, G, 'end', 700, .16), T('地球', 102 - tw('EARTH', 3.0, 700, .16) - 1.9, 54.5, 3.2, G, 'end', 600, .08)]
    for x, cn, en, v in ((9, '旅客', 'PASSENGER', '旅行者'), (40.5, '航班', 'FLIGHT', 'NAHIDA FES'), (77, '座位', 'SEAT', '她的身边')):      # PLACEHOLDER wording of 旅客; seat after the user's ticket (SEAT NEXT TO NAHIDA)
        o += [label(cn, en, x, 62.2, G), T(v, x, 68.0, 4.3, G, wght=700, ls=.03)]
    # stub
    xs = XS + 6.2
    o += [label('登机口', 'GATE', xs, 30.4, G), T('04', xs - .5, yb, s, G, wght=700, ls=.01), T('BOARDING ALL DAY', xs, 54.5, 2.35, G, wght=700, ls=.1)]
    o += [label('日期', 'DATE', xs, 62.2, G), T('2026.10.27', xs, 68.0, 4.3, G, wght=700, ls=.03)]
    # lower band
    o += [barcode(9, 81.0, 52, 10.4, CREAM), T('2026第四届纳西妲生日会', 102, 85.4, 3.05, CREAM, 'end', 600, .04), T('THE 4TH · 2026', 102, 90.9, 2.4, CREAM, 'end', 700, .2)]
    o += [T('ADMIT ONE', (XS + W) / 2 + .4, 85.6, 3.3, CREAM, 'middle', 700, .2), xrow((XS + W) / 2 - 6.4, 90.2, CREAM)]
    return ''.join(o)

# ================================================================ T2 行李牌
def sticker(cx, cy, r, rot, words, fill=PALE, ink=G, rim=WHITE):
    """a round sticker: white rim, flat fill, lettering round the edge, a four-leaf seal in the middle"""
    u = uid(); rr = r - 2.55
    return ('<g transform="translate(%s,%s) rotate(%s)">' % (f(cx), f(cy), f(rot)) + circle(0, 0, r + .9, rim) + circle(0, 0, r, fill) + circle(0, 0, r - 4.1, 'none', ink, .3)
            + '<path id="%s" d="M0,%s A%s,%s 0 1 1 0.01,%s" fill="none"/>' % (u, f(rr), f(rr), f(rr), f(rr))            # from the lowest point, clockwise: the middle of the lettering is at the top
            + '<text style="%s" text-anchor="middle"><textPath href="#%s" startOffset="50%%">%s</textPath></text>' % (K.style(2.35, 700, ls=.17, fill=ink), u, words)
            + seal(0, 0, r * .4, ink, rot=-rot) + '</g>')

def t2():
    """a baggage tag: the strip runs across, a band with its barcode at each end, and the destination as large as it will go"""
    XL, XR = 19.0, 129.0; o = []
    o += [panel(-3, -3, XL, HB, G, cx=8), panel(XL, -3, XR, HB, CREAM, cx=74), panel(XR, -3, 151, HB, G, cx=140)]
    o += [vedge(XL, -3, HB, G, CREAM), vedge(XR, -3, HB, G, CREAM, False)]
    o.append(barcode(5.2, 11.5, 8.6, 77.0, CREAM, vertical=True))
    o.append('<g transform="translate(140.6,50) rotate(90)">%s</g>' % T('THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 0, 0, 2.4, CREAM, 'middle', 700, .2))
    o += [seal(139.7, 11.0, 2.5, CREAM), seal(139.7, 89.0, 2.5, CREAM)]
    xl, xr = 26.0, 122.0
    o += [label('行李牌', 'BAGGAGE TAG', xl, 13.0, G, size=2.6)]
    s = 50.0; o.append(T('ERT', xl - 3.3, 60.0, s, G, wght=700))
    o += [T('地球', xl, 70.4, 6.0, G, wght=700, ls=.06), T('EARTH', xl + tw('地球', 6.0, 700, .06) + 2.6, 70.4, 5.6, G, wght=700, ls=.14), label('目的地', 'DESTINATION', xr, 70.0, G, 'end')]
    o.append(line(xl, 75.6, xr, 75.6, G, .3, cap='butt'))
    for x, cn, en, v in ((xl, '始发', 'FROM', 'SMR 须弥'), (57.5, '航班', 'FLIGHT', 'NAHIDA FES'), (96.5, '日期', 'DATE', '2026.10.27')):
        o += [label(cn, en, x, 81.8, G), T(v, x, 87.8, 4.3, G, wght=700, ls=.03)]
    o.append(sticker(121.0, 19.3, 13.0, 12, 'HAPPY BIRTHDAY · NAHIDA · 10.27 ·'))                 # PLACEHOLDER wording
    return ''.join(o)

# ================================================================ T3 入境章
def arc_text(cx, cy, r, s, size, colour, top=True, wght=700, ls=.14):
    """lettering on a circle, centred at its highest (top) or lowest point, upright either way; r = radius of the baseline"""
    u = uid(); d = 'M%s,%s A%s,%s 0 0 %d %s,%s' % (f(cx - r), f(cy), f(r), f(r), 1 if top else 0, f(cx + r), f(cy))
    return '<path id="%s" d="%s" fill="none"/><text style="%s" text-anchor="middle"><textPath href="#%s" startOffset="50%%">%s</textPath></text>' % (u, d, K.style(size, wght, ls=ls, fill=colour), u, s)
def ink(cx, cy, rot, body):
    """a stamp: one flat ink, printed over whatever is there"""
    return '<g transform="translate(%s,%s) rotate(%s)" style="mix-blend-mode:multiply">%s</g>' % (f(cx), f(cy), f(rot), body)

_M57 = {'N': '10001 11001 10101 10011 10001 10001 10001', 'H': '10001 10001 10001 11111 10001 10001 10001', 'D': '11110 10001 10001 10001 10001 10001 11110',
        '1': '00100 01100 00100 00100 00100 00100 01110', '0': '01110 10001 10011 10101 11001 10001 01110', '2': '01110 10001 00001 00010 00100 01000 11111',
        '7': '11111 00001 00010 00100 01000 01000 01000', '6': '00110 01000 10000 11110 10001 10001 01110'}
def punched(s, x, y, pitch, r, colour):
    """a number as passports carry it: punched through the page in a 5 x 7 grid of holes. x, y = top-left"""
    o = []
    for k, ch in enumerate(s):
        for j, row in enumerate(_M57[ch].split()):
            o += ['<circle cx="%s" cy="%s" r="%s"/>' % (f(x + (k * 6.4 + i) * pitch), f(y + j * pitch), f(r)) for i, b in enumerate(row) if b == '1']
    return '<g fill="%s">%s</g>' % (colour, ''.join(o))

LIGHT = '#a9cd41'                # a third ink for the stamps, lighter than the green
def t3():
    """a page of the passport that the stamp card leaves empty, filled: four stamps in three inks, overlapping"""
    YT = 15.0; o = [panel(-3, -3, 151, YT, G, cx=74), panel(-3, YT, 151, HB, CREAM, cx=74), hedge(YT, -3, 151, G, CREAM)]
    o += [T('VISAS', 9, 10.3, 5.0, CREAM, wght=700, ls=.16), T('签证页', 9 + tw('VISAS', 5.0, 700, .16) + 3.0, 10.3, 3.5, CREAM, wght=700, ls=.1),
          T('NAHIDA FES 2026', 139, 10.0, 2.6, CREAM, 'end', 700, .2)]
    o.append(seal(96, 59.5, 44, None, stroke='#eaf2d3', sw=1.3))                                  # watermark, tone on tone
    o.append(punched('NHD1027', 9.6, 86.8, .82, .27, '#cfdda6'))
    o.append(T('04', 139, 92.6, 4.2, G, 'end', 700, .06))                                         # page number: the fourth
    # 1  round, the large one: leaving Sumeru                                                    (the wording of all four stamps is a PLACEHOLDER)
    b = [circle(0, 0, 24.0, 'none', G, .8), circle(0, 0, 22.3, 'none', G, .3), circle(0, 0, 14.8, 'none', G, .3),
         arc_text(0, 0, 17.0, 'SUMERU IMMIGRATION', 3.1, G), arc_text(0, 0, 20.1, '须弥 · 出境', 3.2, G, top=False, wght=700, ls=.3),
         seal(-18.6, 0, 1.6, G), seal(18.6, 0, 1.6, G),
         plane(0, -7.2, 7.4, G), T('27 OCT', 0, 1.9, 5.4, G, 'middle', 700, .04), T('2026', 0, 7.2, 3.5, G, 'middle', 700, .22), T('DEPARTED', 0, 10.9, 1.9, G, 'middle', 700, .2)]
    o.append(ink(45.0, 55.2, -9, ''.join(b)))
    # 2  rectangle, the darker ink: let in on Earth
    w, h = 50.0, 27.0
    b = ['<rect x="%s" y="%s" width="%s" height="%s" rx="2.4" fill="none" stroke="%s" stroke-width=".75"/>' % (f(-w / 2), f(-h / 2), f(w), f(h), DEEP),
         '<rect x="%s" y="%s" width="%s" height="%s" rx="1.3" fill="none" stroke="%s" stroke-width=".3"/>' % (f(-w / 2 + 1.5), f(-h / 2 + 1.5), f(w - 3), f(h - 3), DEEP),
         T('ADMITTED', 0, -3.3, 6.6, DEEP, 'middle', 700, .12), T('准予入境', -22, 2.6, 2.9, DEEP, 'start', 700, .2), T('EARTH · ERT', 22, 2.6, 2.6, DEEP, 'end', 700, .2),
         line(-22, 4.9, 22, 4.9, DEEP, .3, cap='butt'), T('VALID UNTIL HER NEXT BIRTHDAY', 0, 9.3, 2.0, DEEP, 'middle', 700, .14)]
    o.append(ink(94.0, 37.8, 6, ''.join(b)))
    # 3  oval, the lighter ink: the flight
    b = ['<ellipse rx="21" ry="12.6" fill="none" stroke="%s" stroke-width=".75"/><ellipse rx="19.3" ry="10.9" fill="none" stroke="%s" stroke-width=".3" stroke-dasharray=".9 .9"/>' % (LIGHT, LIGHT),
         T('THE 4TH', 0, -4.6, 2.2, LIGHT, 'middle', 700, .24), T('NAHIDA FES', 0, 1.7, 4.9, LIGHT, 'middle', 700, .05), T('2026', 0, 6.6, 2.4, LIGHT, 'middle', 700, .3)]
    o.append(ink(112.0, 65.4, -7, ''.join(b)))
    # 4  small round: the gate
    b = [circle(0, 0, 9.4, 'none', G, .6), circle(0, 0, 8.2, 'none', G, .25), arc_text(0, 0, 5.5, 'GATE', 2.1, G, ls=.3), T('04', 0, 3.4, 6.4, G, 'middle', 700, .02)]
    o.append(ink(76.5, 81.8, 11, ''.join(b)))
    return ''.join(o)

# ================================================================ T4 入境卡
def comb(x, y, n, letters, cell=7.0, h=8.0, colour=G, size=5.2, mark=()):
    """a row of boxes, one letter in each, as forms ask for them; mark = indexes after which the line is heavier"""
    o = ['<rect x="%s" y="%s" width="%s" height="%s" rx="1.1" fill="%s" stroke="%s" stroke-width=".35"/>' % (f(x), f(y), f(n * cell), f(h), WHITE, colour)]
    o += [line(x + i * cell, y + (0 if i in mark else h * .55), x + i * cell, y + h, colour, .35 if i in mark else .25, cap='butt') for i in range(1, n)]
    o += [T(ch, x + (i + .5) * cell, y + h * .5 + size * .355, size, colour, 'middle', 700) for i, ch in enumerate(letters) if ch != ' ']
    return ''.join(o)
def tick(x, y, s, colour, on=False):
    """a box to tick; on = ticked by hand (the stroke runs out of the box)"""
    o = '<rect x="%s" y="%s" width="%s" height="%s" rx=".9" fill="%s" stroke="%s" stroke-width=".35"/>' % (f(x), f(y), f(s), f(s), WHITE, colour)
    if on: o += '<path d="M%s,%s L%s,%s L%s,%s" fill="none" stroke="%s" stroke-width="1.05" stroke-linecap="round" stroke-linejoin="round"/>' % (
        f(x + s * .16), f(y + s * .5), f(x + s * .42), f(y + s * .8), f(x + s * 1.22), f(y - s * .22), DEEP)
    return o

def t4():
    """the card one fills in on arrival, filled in by her: boxes for letters, three reasons to choose from, a signature that will not stay on its line"""
    YT, YB = 21.5, 80.0; o = [panel(-3, -3, 151, YT, G, cx=74), panel(-3, YT, 151, YB, CREAM, cx=74), panel(-3, YB, 151, HB, PALE, cx=74)]
    o += [hedge(YT, -3, 151, G, CREAM), hedge(YB, -3, 151, G, CREAM, dark_above=False)]
    o += [T('ARRIVAL CARD', 9, 13.6, 7.2, CREAM, wght=700, ls=.06), T('入境卡', 9 + tw('ARRIVAL CARD', 7.2, 700, .06) + 3.4, 13.6, 4.7, CREAM, wght=700, ls=.08)]
    o.append(wordmark(130.5, YT / 2 + .2, 16.0, CREAM))
    xl = 9.0; c = 7.0; y1 = 31.4
    o += [label('姓名', 'NAME', xl, y1 - 2.0, G), comb(xl, y1, 12, 'NAHIDA')]
    o += [label('航班', 'FLIGHT', xl + 12 * c + 6, y1 - 2.0, G), comb(xl + 12 * c + 6, y1, 6, 'NHDFES', mark=(3,))]                     # the flight as the stamp card writes it: NHDFES 2026
    y2 = 47.6
    o += [label('来自', 'FROM', xl, y2 - 2.0, G), comb(xl, y2, 3, 'SMR'), label('前往', 'TO', xl + 3 * c + 6, y2 - 2.0, G), comb(xl + 3 * c + 6, y2, 3, 'ERT')]
    xd = xl + 6 * c + 12; o += [label('入境日期', 'DATE OF ARRIVAL', xd, y2 - 2.0, G), comb(xd, y2, 8, '20261027', mark=(4, 6))]
    xg = xd + 8 * c + 6; o += [label('登机口', 'GATE', xg, y2 - 2.0, G), comb(xg, y2, 2, '04')]
    y3 = 63.8; o.append(label('入境事由', 'PURPOSE OF VISIT', xl, y3 - 2.4, G))
    x = xl
    for cn, en, on in (('观光', 'SIGHTSEEING', False), ('公务', 'BUSINESS', False), ('过生日', 'BIRTHDAY', True)):                              # PLACEHOLDER wording of the three reasons
        o += [tick(x, y3, 5.2, G, on), T(cn, x + 7.0, y3 + 4.1, 3.5, G, wght=700, ls=.06), T(en, x + 7.0 + tw(cn, 3.5, 700, .06) + 1.5, y3 + 4.0, 2.2, G, wght=700, ls=.18)]
        x += 7.0 + tw(cn, 3.5, 700, .06) + 1.5 + tw(en, 2.2, 700, .18) + 6.0
    # lower band: her signature, larger than its line allows, and the office's corner
    o += [label('签名', 'SIGNATURE', xl, 86.4, G), line(xl, 93.4, 80, 93.4, G, .3, cap='butt'), signature(52.0, 83.4, 31.0, DEEP, -4)]
    o += [label('官方填写', 'OFFICIAL USE ONLY', 139, 86.4, G, 'end'), barcode(94.0, 88.8, 45.0, 5.2, G)]
    return ''.join(o)

# ================================================================ C1 生日快乐
def c1():
    """one cat, very large, on the green: very large thin lettering behind her head, the birthday lettering in front, and a cream band that cuts her"""
    YB = 81.0; o = [panel(-3, -3, 151, HB, G, cx=74)]
    s = 142.0 / tw('BIRTHDAY', 1.0, 300, .03); o.append(T('BIRTHDAY', 74, 40.6, s, TONE, 'middle', 300, .03))
    o += [T('NAHIDA FES', 9, 12.0, 2.8, CREAM, wght=700, ls=.2), xrow(139, 11.1, CREAM, anchor='end')]
    o.append(clip(rect(-3, -3, 154, YB + 3, '#000'), ucat('闭眼挥手', 104.5, 9.0, 122.0, RING, 1.5)))
    o.append(title(36.6, 58.2, 55.0, CREAM))                       # stays on the green: over her pale hair it would not read
    o += [panel(-3, YB, 151, HB, CREAM, cx=74), hedge(YB, -3, 151, G, CREAM)]
    o += [T('2026.10.27', 8.6, 93.8, 7.2, G, wght=700, ls=.03), wordmark(131.5, 90.3, 12.5, G)]
    return ''.join(o)

# ================================================================ C2 邮票
def postmark(cx, cy, r, rot, colour, lines=5, pitch=None, dy=0.0, n=4):
    """round date mark with its wavy lines to the left, one ink. dy moves the waves down against the round mark, n = how many waves long"""
    w = []; pitch = pitch or r * .31
    for j in range(lines):
        y = dy + (j - (lines - 1) / 2) * pitch; x0 = -r - 2.0; L = 7.2
        w.append('<path d="M%s,%s %s" fill="none" stroke="%s" stroke-width=".42" stroke-linecap="round"/>' % (f(x0), f(y), ' '.join(
            'q%s,%s %s,0' % (f(-L / 2), f(1.9 if k % 2 else -1.9), f(-L)) for k in range(n)), colour))
    b = [circle(0, 0, r, 'none', colour, .6), circle(0, 0, r - 1.15, 'none', colour, .25), arc_text(0, 0, r - 3.3, '提瓦特 · 须弥', 1.75, colour, ls=.08),
         T('10.27', 0, 2.1, 3.3, colour, 'middle', 700, .02), T('2026', 0, 5.3, 1.6, colour, 'middle', 700, .3)]
    return ink(cx, cy, rot, ''.join(w) + ''.join(b))

def c2():
    """a sheet of six stamps, one cat on each: the tones change places from stamp to stamp, and the last one is already postmarked"""
    o = [panel(-3, -3, 151, HB, PALE, cx=74)]
    X0, Y0, CW, CH = 14.0, 10.0, 40.0, 36.5; SX0, SY0, SX1, SY1 = 9.0, 5.5, 139.0, 94.5
    o.append(rect(SX0 + 1.1, SY0 + 1.3, SX1 - SX0, SY1 - SY0, '#cfdcae') + rect(SX0, SY0, SX1 - SX0, SY1 - SY0, CREAM))            # the sheet, with a flat offset under it
    poses = ['指向', '思考', '竖指', '手机', '挥手', '闭眼挥手']; vals = ['10', '27', '10', '27', '10', '27']
    for n in range(6):
        i, j = n % 3, n // 3; x, y = X0 + i * CW, Y0 + j * CH; dark = (i + j) % 2 == 0; g, on = (G, CREAM) if dark else (PALE, G)
        px0, py0, px1, py1 = x + 2.7, y + 2.7, x + CW - 2.7, y + CH - 2.7; yb = py1 - 6.4; cxp = (px0 + px1) / 2
        shape = rect(px0, py0, px1 - px0, py1 - py0, '#000', 1.2)
        o.append(panel(px0, py0, px1, py1, g, cx=cxp, w=5.6, rx=1.2))
        o.append(clip(rect(px0, py0, px1 - px0, yb - py0, '#000'), clip(shape, ucat(poses[n], cxp + (2.7 if poses[n] != '闭眼挥手' else 4.4), py0 + 1.6, 52.0, RING if dark else WHITE, .7))))
        o.append(clip(shape, rect(px0, yb, px1 - px0, py1 - yb, CREAM if dark else G) + rect(px0, yb, px1 - px0, .3, G if dark else CREAM)))
        o.append(T('须弥邮局', cxp + .2, py1 - 2.05, 2.6, G if dark else CREAM, 'middle', 700, .3))
        o.append(T(vals[n], px0 + 1.5, py0 + 4.6, 3.6, on, wght=700))
    for k in range(4): o.append(dots(X0 + k * CW, Y0, X0 + k * CW, Y0 + 2 * CH, PALE, 1.15, 1.95))
    for k in range(3): o.append(dots(X0, Y0 + k * CH, X0 + 3 * CW, Y0 + k * CH, PALE, 1.15, 1.95))
    o.append(T('NAHIDA FES 2026', X0 + .4, 90.4, 2.3, G, wght=700, ls=.22))
    o.append(postmark(129.5, Y0 + 2 * CH - 1.0, 8.6, -5, DEEP, lines=4, pitch=2.4, dy=3.0, n=3))      # on the corner of the last stamp; the waves run in the margin, clear of faces and captions
    return ''.join(o)

# ================================================================ C3 格子布
def c3():
    """the soft palette of her own sticker sheet, a sister of envelope 四: a gingham cloth that comes in through halftone dots, she whole in front of it, her signature"""
    box = (-3, -3, 151, HB); o = [rect(-3, -3, 154, H + 6, PAPER)]
    cx, cy = 116.0, 47.5; wob = lambda x, y: 1 + .045 * math.sin(3 * math.atan2(y - cy, x - cx) + .7) + .03 * math.sin(5 * math.atan2(y - cy, x - cx) + 2.0)
    d = lambda x, y: math.hypot(x - cx, (y - cy) * .92) / wob(x, y)                      # the cloth is a large round patch about her; it thins out towards the left
    w_pic = lambda x, y: max(0.0, min(1.0, (84.0 - d(x, y)) / 30.0)) ** .9
    w_pale = lambda x, y: .58 * max(0.0, min(1.0, (98.0 - d(x, y)) / 24.0))
    o.append(halftone(box, 1.35, w_pale, rmin=.13, colour=DOT))
    o.append(through_dots(box, 1.35, w_pic, rect(-3, -3, 154, H + 6, PANEL) + gingham(-3, -3, 151, HB, 9.0, SAGE2, .30)))
    o.append(ucat('指向', 101.0, 8.5, 82.0, WHITE, 1.5))
    o.append(sym('气泡_心', 64.5, 20.5, w=18.0, rot=-6, rc={'#fbf4ea': WHITE, '#9db180': ROSE}))
    o.append(signature(33.5, 59.0, 46.0, SAGE, -7))
    o.append(T('2026.10.27', 11.0, 89.4, 3.0, SAGE, wght=700, ls=.22))
    return ''.join(o)

# ================================================================ C4 出框
def c4():
    """after the user's promo device (a tilted cream instant photo she comes out of): the cat leans out of the photo, the date is the large thing beside it"""
    o = [panel(-3, -3, 151, HB, PALE, cx=74)]
    o += [label('她的生日', 'HER BIRTHDAY', 9.4, 30.4, G), T('10.27', 7.8, 57.4, 26.5, G, wght=700, ls=-.01),                                  # PLACEHOLDER label
          line(9.4, 64.6, 71.5, 64.6, G, .3, cap='butt'), T('HAPPY BIRTHDAY', 9.4, 71.8, 4.0, G, wght=700, ls=.2), xrow(9.9, 78.6, G)]
    fw, fh = 58.0, 72.0; m, mb = 4.6, 15.2; wy1 = fh / 2 - mb                                             # the photo: frame, margins, where the window ends
    win = rect(-fw / 2 + m, -fh / 2 + m, fw - 2 * m, fh - m - mb, '#000', 1.0)
    b = [rect(-fw / 2 + 1.3, -fh / 2 + 1.5, fw, fh, '#cbd9a8', 2.2), rect(-fw / 2, -fh / 2, fw, fh, CREAM, 2.2),
         '<rect x="%s" y="%s" width="%s" height="%s" rx="1.4" fill="none" stroke="%s" stroke-width=".28"/>' % (f(-fw / 2 + 1.5), f(-fh / 2 + 1.5), f(fw - 3), f(fh - 3), G),
         clip(win, panel(-fw / 2 + m, -fh / 2 + m, fw / 2 - m, wy1, G, cx=0, w=5.6)),
         clip(rect(-80, -120, 160, 120 + wy1, '#000'), ucat('挥手', -.5, -fh / 2 - 7.5, 84.0, WHITE, 1.3)),
         signature(-3.0, fh / 2 - mb / 2 + .3, 24.0, G, -5), seal(fw / 2 - 6.4, fh / 2 - 6.2, 2.0, G)]
    o.append('<g transform="translate(108.5,53.6) rotate(5.5)">%s</g>' % ''.join(b))
    return ''.join(o)

# ================================================================ the address side, after YZ/T 0190-2023 figure A.1 (国内普通明信片正面)
RED = '#d22630'                                   # the postcode boxes: PANTONE 1795 C as near as the screen gets; a spot colour in print (GB/T 1416-2021, 5.3.1.1)
GREY30 = '#b3b3b3'                                # 30 % black, what the standard recommends for the maker's lines
SCAN = (80.0, 26.0)                               # top-left: nothing but the postcode boxes
BOX0, BOXP, BOXW, BOXH = (12.0, 9.0), 9.9, 8.4, 9.4      # first box (outer edge) and pitch: inside 7 x 8, line .7, 1.5 apart
STAMP = (W - 28.0, 8.0, 20.0, 20.0)               # 20 x 20, 8 from the top and from the right
LINES_Y, LINE_X = (54.0, 65.0, 76.0), (84.0, W - 10.0)   # at most three, 10-12 apart, the lowest 20 or more above the lower edge, ending 10 from the right
BARZ = (51.0, H - 20.0, 40.0, 20.0)               # 条码区 40 x 20 on the lower edge, left of 邮政编码
POSTCODE_X = W - 50.0                             # 邮政编码 stands 30-50 from the right, about 5 above the lower edge
MAKER = (0.0, H - 20.0, 40.0, 15.0)               # 印制单位区: less than 40 wide and 15 high, 5 above the lower edge
PRINTER = ('印制单位：（待填）', '出厂日期：（待填）')          # PLACEHOLDER: the printer's name and the month of printing. Set PRINTER = () to leave the lines out
EVENT = '「旅叶知微」2026第四届纳西妲生日会'

def check_back():
    assert BOX0[0] + 5 * BOXP + BOXW <= SCAN[0] and BOX0[1] + BOXH <= SCAN[1]
    assert len(LINES_Y) <= 3 and all(10 <= b - a <= 12 for a, b in zip(LINES_Y, LINES_Y[1:])) and H - LINES_Y[-1] >= 20 and abs(W - LINE_X[1] - 10) < 1e-6
    assert LINES_Y[-1] < BARZ[1] and LINE_X[0] > SCAN[0] and LINES_Y[0] > STAMP[1] + STAMP[3]
    assert BARZ[0] >= MAKER[2] and BARZ[0] + BARZ[2] <= POSTCODE_X
    assert all(6.0 + len(t) * 9 * PT <= MAKER[2] for t in PRINTER)
    return True

def back(soft=False, deco=None):
    """the address side, one for all cards. Everything the standard asks for sits where its figure puts it; the only thing of ours is the
    name of the event, set upright between two dotted lines where picture postcards carry their publisher's line: it parts message from address"""
    g, ground = (SAGE, PAPER) if soft else (G, CREAM); o = [rect(-3, -3, 154, H + 6, ground)]
    o.append(''.join('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".7"/>' % (f(BOX0[0] + k * BOXP + .35), f(BOX0[1] + .35), f(BOXW - .7), f(BOXH - .7), RED) for k in range(6)))
    sx, sy, sw_, sh_ = STAMP
    o += ['<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".25"/>' % (f(sx), f(sy), f(sw_), f(sh_), g),
          song('贴 邮', sx + sw_ / 2, sy + 8.9, 12, g, 'middle'), song('票 处', sx + sw_ / 2, sy + 14.6, 12, g, 'middle')]
    for y in LINES_Y: o.append(line(LINE_X[0], y, LINE_X[1], y, g, .25, cap='butt'))
    o.append(song('邮政编码', POSTCODE_X, H - 5.6, 12, g))
    bx, by, bw, bh = BARZ
    o += ['<path d="M%s,%s V%s H%s V%s" fill="none" stroke="%s" stroke-width=".25"/>' % (f(bx), f(HB), f(by), f(bx + bw), f(HB), g), song('条码区', bx + bw / 2, by + bh / 2 + 1.5, 12, g, 'middle')]
    for k, t in enumerate(PRINTER): o.append(song(t, 6.0, H - 6.8 - 4.8 * (len(PRINTER) - 1 - k), 9, GREY30))
    size = 34.0 / tw(EVENT, 1.0, 600, .12); L = tw(EVENT, size, 600, .12); xm, ym = 74.0, 53.5
    o.append('<g transform="translate(%s,%s) rotate(-90)">%s</g>' % (f(xm + size * .36), f(ym), T(EVENT, 0, 0, size, g, 'middle', 600, .12)))
    o += [dots(xm, ym - L / 2 - 2.2 - 4.5, xm, ym - L / 2 - 2.2, g, .45, 1.5), dots(xm, ym + L / 2 + 2.2, xm, ym + L / 2 + 2.2 + 4.5, g, .45, 1.5)]      # four dots each way: 29.8 .. 77.2, between the scanning zone and the barcode zone
    if deco: o.append(DECO[deco](soft))
    return ''.join(o)

# ---- a small design of ours on the address side (user, 2026-10-09). It stands in the lower-left corner of the message area, the largest
# free piece of this side, and has to keep out of every zone: BLOCK is where it may be
BLOCK = (SAFE, SCAN[1] + 1.0, LINE_X[0] - 4.0, MAKER[1] - 1.0)             # x0, y0, x1, y1
RING_WORDS = 'SMR → ERT · NAHIDA FES · 2026.10.27'                          # route and flight as on the user's ticket
def _inside(box): assert box[0] >= BLOCK[0] and box[1] >= BLOCK[1] and box[2] <= BLOCK[2] and box[3] <= BLOCK[3], (box, BLOCK)
def deco_cat(soft):
    """the plain one: one cat, whole, in her own colours with the white outline"""
    h = 36.0; top = 41.0; cx = 20.5; w = h * 784.8 / 1203.96; _inside((cx - w / 2 - 1, top - 1, cx + w / 2 + 1, top + h + 1))
    return ucat('闭眼挥手', cx, top, h, WHITE, 1.0)
def deco_ring(soft, light=False):
    """a round frame edged by a ring of lettering; she stands in it and comes out of it. The lettering runs round the lower two thirds and reads
    upright at the foot; the top of the ring is hers: head, ears and ponytail come out over it. Below the chin she is cut by the round"""
    g = SAGE if soft else G; cx, cy, R = 23.5, 59.5, 13.0; size = 2.1; rb = R + 1.3 + .72 * size; hc = 44.0; top = cy + 3.5 - .56 * hc; ycut = top + .56 * hc      # her chin 3.5 below the middle: the round cuts her at the hem of the skirt
    a0, a1 = math.radians(-118), math.radians(80)                # the lettering runs from beside her hand to just under her ponytail (angles from the foot of the round)
    arc = (a1 - a0) * rb; ls = (arc - tw(RING_WORDS, size, 700, 0)) / ((len(RING_WORDS) - 1) * size); u = uid(); assert .04 <= ls <= .3, ls
    _inside((cx - rb - .3, top - 1.0, cx + rb + .3, cy + rb + .3))
    disc = '<circle cx="%s" cy="%s" r="%s"/>' % (f(cx), f(cy), f(R))
    fill, lat = ((PANEL, None) if soft else (PALE, LAT[PALE])) if light else ((SAGE, None) if soft else (G, LAT[G]))
    o = [clip(disc, panel(cx - R, cy - R, cx + R, cy + R, fill, lat=lat, w=5.6, cx=cx))]
    o.append('<path id="%s" d="M%s,%s A%s,%s 0 1 0 %s,%s" fill="none"/><text style="%s" text-anchor="middle"><textPath href="#%s" startOffset="50%%">%s</textPath></text>' % (
        u, f(cx + rb * math.sin(a0)), f(cy + rb * math.cos(a0)), f(rb), f(rb), f(cx + rb * math.sin(a1)), f(cy + rb * math.cos(a1)), K.style(size, 700, ls=ls, fill=g), u, RING_WORDS))
    o.append(clip(disc + rect(-10, 0, 120, ycut, '#000'), ucat('挥手', cx + 1.3, top, hc, WHITE, 1.0)))       # 1.3 to the right: her head is left of the middle of her drawing
    return ''.join(o)
DECO = {'cat': deco_cat, 'ring': deco_ring, 'ring_light': lambda soft: deco_ring(soft, True)}

def zones():
    """the zones of the standard over the address side, with their sizes: for the overview, not for print"""
    mg, gr, br = '#c2185b', '#5b6b7c', '#8a6d00'; z = []
    def box(x, y, w, h, c, tint=0.0, dash=True):
        return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="%s" stroke="%s" stroke-width=".3"%s/>' % (f(x), f(y), f(w), f(h), c, f(tint), c, ' stroke-dasharray="1.4 1"' if dash else '')
    z += [box(0, 0, SCAN[0], SCAN[1], RED, .12), T('扫描区 80 × 26：只有邮编框', 3, SCAN[1] + 4.0, 2.6, RED, wght=600)]
    sx, sy, sw_, sh_ = STAMP; z += [box(sx, sy, sw_, sh_, mg, 0, False), T('20 × 20，距上、距右各 8', sx + sw_, sy + sh_ + 4.0, 2.6, mg, 'end', 600)]
    bx, by, bw, bh = BARZ; z += [box(bx, by, bw, bh, gr, .12), T('40 × 20', bx + bw / 2, by + 4.2, 2.6, gr, 'middle', 600)]
    mx, my, mw, mh = MAKER; z += [box(mx, my, mw, mh, br, .08), T('宽 < 40，高 < 15，距底 5', 3, my - 1.6, 2.6, br, wght=600)]
    z += [box(POSTCODE_X, H - 10.6, 20, 5.6, mg, .08), T('距右 30–50', W - 28.5, H - 6.6, 2.6, mg, wght=600)]
    z.append(T('最多 3 条：右端距右 10，行距 11，最下一条距底 24', LINE_X[1], LINES_Y[0] - 3.0, 2.6, mg, 'end', 600))
    return ''.join(z)

WRITE = (LINE_X[0], LINES_Y[0] - 8.0, LINE_X[1] - LINE_X[0], LINES_Y[-1] - LINES_Y[0] + 9.0)      # the writing lines with the room one writes in above each
def reserved():
    """what the standard keeps clear on the address side, as (name, x, y, w, h)"""
    return [('扫描区', 0.0, 0.0, SCAN[0], SCAN[1]), ('贴邮票处',) + STAMP, ('书写线',) + WRITE, ('条码区',) + BARZ, ('印制单位区', MAKER[0], MAKER[1], MAKER[2], MAKER[3]),
            ('邮政编码', POSTCODE_X, H - 10.6, 20.0, 5.6)]
def free_share():
    import numpy as np
    k = 10; a = np.zeros((int(H * k), int(W * k)), bool)
    for _, x, y, w, h in reserved(): a[int(y * k):int((y + h) * k), int(x * k):int((x + w) * k)] = True
    return 1 - a.mean(), {n: w * h for n, x, y, w, h in reserved()}
def free_map():
    """where art may stand on the address side: everything outside the zones (the standard sets no limit on its area). For the overview, not for print"""
    cut = ''.join('M%s,%s h%s v%s h%s Z' % (f(x), f(y), f(w), f(h), f(-w)) for _, x, y, w, h in reserved())
    o = ['<path d="M0,0 H%s V%s H0 Z %s" fill="%s" fill-opacity=".22" fill-rule="evenodd"/>' % (f(W), f(H), cut, G)]
    o += ['<rect x="%s" y="%s" width="%s" height="%s" fill="#ffffff" fill-opacity=".55" stroke="#8b8f86" stroke-width=".25" stroke-dasharray="1.4 1"/>' % (f(x), f(y), f(w), f(h)) for _, x, y, w, h in reserved()]
    dk = '#4a6301'
    def note(x, y, lines_, anchor='middle', size=3.0): return ''.join(T(t, x, y + i * size * 1.45, size if i == 0 else size * .82, dk, anchor, 700 if i == 0 else 600) for i, t in enumerate(lines_))
    o.append('<rect x="1" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".45"/>' % (f(SCAN[1] + 1), f(LINE_X[0] - 3), f(MAKER[1] - SCAN[1] - 2), dk))
    o.append(note(38, 58, ['左半边：约 82 × 54 mm', '最大的一块，也是写留言的地方']))
    o.append(note(100, 12.5, ['40 × 28', '邮戳常盖到这里'], size=2.8))
    o.append(note(116, 37.5, ['64 × 18'], size=2.8))
    o.append(note(133, 88.0, ['30 × 20', '寄件人邮编写在这里'], size=2.6))
    return ''.join(o)

# ================================================================ registry and output
CARDS = [('C1', '生日快乐', c1, '一只很大的猫站在绿底上：头后面是细体大字，前面是生日标题字，下面的奶白色带裁掉她'),
         ('C2', '邮票', c2, '六枚邮票一版，一枚一个表情；深浅两种底交替，右下角盖了一枚邮戳'),
         ('C3', '格子布', c3, '妲猫猫贴纸那套柔和配色，和信封四号是一家：格子布从网点里露出来，她整只站在前面'),
         ('C4', '出框', c4, '照你宣发图的"出框拍立得"：她从照片里探出来，旁边的大字是日期'),
         ('T1', '登机牌', t1, '整张就是登机牌：主联和副联，航线最大'),
         ('T2', '行李牌', t2, '横着的行李条：两端色带和条码，目的地三字码顶满'),
         ('T3', '入境章', t3, '集章卡留空的那页签证，盖满了：四枚章、三种墨色'),
         ('T4', '入境卡', t4, '入境时填的那张卡，她填好了：一格一字，入境事由勾的是过生日'),
         ('B1', '地址面', back, '地址面，八张共用，按 YZ/T 0190-2023 图 A.1：邮编框、贴邮票处、书写线、条码区、"邮政编码"、印制单位'),
         ('B2', '地址面_柔和', lambda: back(True), '格子布那张用的地址面：同一版式，线和字换成柔和的绿'),
         ('B3', '地址面_妲猫猫', lambda: back(deco='cat'), '保守的做法：留言区左下角站一只妲猫猫'),
         ('B4', '地址面_圆环', lambda: back(deco='ring'), '绿色的圆，下面大半圈是字当边框；她站在里面，头、耳朵和马尾出框，下巴以下被圆裁掉'),
         ('B5', '地址面_圆环浅', lambda: back(deco='ring_light'), '同一个圆环，圆换成浅绿，分量轻一些')]

def safe_lines():
    return ('<rect x="0" y="0" width="%s" height="%s" fill="none" stroke="#e23b2e" stroke-width=".25"/><rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#c2185b" stroke-width=".25" stroke-dasharray="1.6 1.2"/>'
            % (f(W), f(H), f(SAFE), f(SAFE), f(W - 2 * SAFE), f(H - 2 * SAFE)))

def overview(pngs, zone_png, free_png, zoom_png):
    def fig(src, head, note): return '<figure><img src="%s"><figcaption><b>%s</b>%s</figcaption></figure>' % (src, head, note)
    def row(t, cs, more=''): return '<div class="h">%s</div><div class="row">%s%s</div>' % (t, ''.join(fig(pngs[k], '%s　%s' % (k, n.replace('_', ' · ')), note) for k, n, fn, note in cs), more)
    body = '<div class="col">%s%s%s</div>' % (row('妲猫猫', [c for c in CARDS if c[0][0] == 'C']), row('旅行证件', [c for c in CARDS if c[0][0] == 'T']),
        row('地址面（标准里叫"正面"）', [c for c in CARDS if c[0] in ('B1', 'B2')], fig(zone_png, '分区核对', '红：扫描区　灰：条码区　棕：印制单位区　紫：贴邮票处、"邮政编码"和书写线的位置')
            + fig(free_png, '可以放图案的范围', '绿色是空白区，约占六成；成块的只有左半边'))
        + row('地址面上的小设计', [c for c in CARDS if c[0] in ('B3', 'B4', 'B5')], fig(zoom_png, 'B4 放大', '圈上的字：SMR → ERT · NAHIDA FES · 2026.10.27')))
    css = """.col{position:absolute;left:140px;top:590px;width:3320px}.h{font-size:54px;font-variation-settings:'wght' 700,'BEVL' 100;margin:0 0 22px}
.row{display:flex;gap:40px;margin-bottom:54px}figure{margin:0;width:800px}figure img{display:block;width:800px;border-radius:6px;box-shadow:0 0 0 2px rgba(74,99,1,.2)}
figcaption{font-size:31px;line-height:1.42;color:#4a6301;margin-top:14px;text-align:left}figcaption b{display:block;font-size:40px;color:#84b403;font-variation-settings:'wght' 700,'BEVL' 100;margin-bottom:2px}"""
    K.preview_sheet('明信片 · 平面版（148 × 100，地址面按 YZ/T 0190-2023）', body, os.path.join(ME, '输出', '明信片_平面_总览.png'), os.path.join(ME, '输出'), w=3600, h=590 + 4 * 840 + 200, css=css,
                    note='第二稿 · 未定稿 · 不含出血 · 标了占位的文案待定')

def main():
    args = sys.argv[1:]; want = [a for a in args if not a.startswith('--')]; check_back()
    if want:
        for key, name, fn, note in CARDS:
            if key in want:
                body = fn(); d = os.path.join(ME, '输出', '试')
                print(shoot(body + (safe_lines() if '--safe' in args else ''), os.path.join(d, '%s_%s.png' % (key, name)), 13.0, bleed=0 if '--safe' not in args else BLEED))
        if 'Z' in want: print(shoot(back() + zones(), os.path.join(ME, '输出', '试', 'Z_分区核对.png'), 13.0, bleed=0))
        if 'F' in want: print(shoot(back() + free_map(), os.path.join(ME, '输出', '单张', '明信片_地址面_可设计区域.png'), 12.0, bleed=0), 'free %.1f%%' % (100 * free_share()[0]), free_share()[1])
        return
    pngs = {}
    for key, name, fn, note in CARDS:
        body = fn(); pngs[key] = shoot(body, os.path.join(ME, '输出', '单张', '明信片_%s_%s.png' % (key, name)), 12.0, bleed=0)
        if '--print' in args:
            svg, pw, ph = doc(body); p = os.path.join(ME, '印刷稿', '明信片_%s_%s_print.png' % (key, name)); os.makedirs(os.path.dirname(p), exist_ok=True)
            K.render_svg(svg, p, pw, ph, ME); open(p[:-4] + '.svg', 'w', encoding='utf-8').write(svg)
        print(key, name)
    one = lambda body, name, **k: shoot(body, os.path.join(ME, '输出', '单张', name), 12.0, bleed=0, **k)
    overview(pngs, one(back() + zones(), '明信片_地址面_分区核对.png'), one(back() + free_map(), '明信片_地址面_可设计区域.png'),
             shoot(back(deco='ring'), os.path.join(ME, '输出', '单张', '明信片_B4_圆环_放大.png'), 28.0, box=(2.0, 30.0, 74.0, 50.0))); print('ok')

if __name__ == '__main__': main()
