"""Reference sheet of the seven 妲猫猫 with a grid in their own units (688.82 x 1203.96), plain and with the thick outline,
so that crops and placements on the postcards can be chosen by looking. Scratch tool of this folder; reads 信封信纸/素材/图形.json only.

    python3 cats_sheet.py   -> 输出/_参考_妲猫猫.png
"""
import json, os, re, sys
ME = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ME); sys.path.insert(0, os.path.join(ROOT, '工具'))
import kit as K
SYM = json.load(open(os.path.join(ROOT, '信封信纸', '素材', '图形.json'), encoding='utf-8'))
NAMES = ['指向', '思考', '竖指', '抱胸', '手机', '挥手', '闭眼挥手']

def main():
    cells = []
    for n in NAMES:
        c = SYM['猫_' + n]; w, h = float(c['w']), float(c['h'])
        grid = ''.join('<path d="M0,%d H%d" stroke="#f09" stroke-width="%s"/><text x="4" y="%d" font-size="26" fill="#f09">%d</text>' % (y, w, 2 if y % 500 == 0 else .7, y - 4, y) for y in range(0, 1300, 100))
        grid += ''.join('<path d="M%d,0 V%d" stroke="#09f" stroke-width=".7"/><text x="%d" y="1195" font-size="26" fill="#09f">%d</text>' % (x, h, x + 3, x) for x in range(0, int(w), 100))
        under = re.sub(r'fill:[^;"]+', 'fill:#fff;stroke:#fff;stroke-width:44;stroke-linejoin:round', c['svg'])
        for body, bg in ((c['svg'] + grid, '#cfd8c0'), (under + c['svg'], '#84b403')):
            cells.append('<div><svg width="%d" height="%d" viewBox="-60 -60 %d %d" style="background:%s;display:block">%s</svg><p>%s</p></div>' % ((w + 120) * .42, (h + 120) * .42, w + 120, h + 120, bg, body, n))
    html = '<!doctype html><meta charset="utf-8"><body style="margin:0;background:#333;color:#fff;font:22px sans-serif"><div style="display:flex;flex-wrap:wrap;gap:8px;padding:8px">%s</div></body>' % ''.join(cells)
    K.shoot(html, os.path.join(ME, '输出', '_参考_妲猫猫.png'), 2560, 1260, ME)

if __name__ == '__main__': main()
