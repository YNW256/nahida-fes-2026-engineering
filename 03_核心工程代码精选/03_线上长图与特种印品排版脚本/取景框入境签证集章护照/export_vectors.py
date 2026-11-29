#!/usr/bin/env python3
"""Stand-alone vector files of the two viewfinder elements on the visa card: the skill's icon and the frame.
Same drawings, sizes and colours as on the card (vis.eicon / vis.eframe / vis.ereticle, used read-only); no ground, real size in millimetres.
Run: python3 export_vectors.py"""
import os, sys
MINE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(MINE)
sys.path.insert(0, os.path.join(ROOT, '现场与线上物料'))
import vis as V
from make_visa import FS, CLEAN, HINT

OUT = os.path.join(MINE, '矢量素材')
ICON_R = 7.0                       # radius of the icon on the card

def doc(body, w, h):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" viewBox="0 0 %s %s">\n%s\n</svg>\n' % (V.f(w), V.f(h), V.f(w), V.f(h), body))

def icon():
    """the icon as on the front of the card: ring with its pale ground, the small frame inside, the four petals"""
    m = 1.0; w = 2 * (ICON_R + m)
    return doc('<g id="技能图标">%s</g>' % V.eicon(w / 2, w / 2, ICON_R, V.G, CLEAN), w, w), w

def frame():
    """the frame as on the front of the card (28 mm between flower centres); the faint mark in its middle is a group of its own"""
    s = FS; u = s / 11.1 / 3.6; m = 4.0; w = s + 2 * m; c = w / 2
    body = '<g id="中心印记">%s</g>\n<g id="选中框">%s</g>' % (V.ereticle(c, c, .163 * s, HINT, .05), V.eframe(m, m, s, s, u, V.G, hair=.18))
    return doc(body, w, w), w

def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (svg, w) in (('技能图标', icon()), ('选中框', frame())):
        open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8').write(svg); print(name, '%.1f mm' % w)

if __name__ == '__main__': main()
