"""Render every SVG in a folder into one labelled contact sheet PNG (headless Chrome).
usage: svg_sheet.py <svg_dir> <out.png> [cols] [cell_px] [background]"""
import os, sys, subprocess, html, tempfile
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
def main(svg_dir, out_png, cols=6, cell=300, bg='#6f7a63'):
    files = sorted(f for f in os.listdir(svg_dir) if f.endswith('.svg'))
    rows = (len(files) + cols - 1) // cols
    W, H = cols * (cell + 16) + 16, rows * (cell + 46) + 16
    cells = ''.join('<div class="c"><div class="b"><img src="file://%s"></div><p>%s</p></div>' % (html.escape(os.path.join(os.path.abspath(svg_dir), f)), html.escape(f[:-4])) for f in files)
    page = '''<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:16px 0 0 16px;background:#2b2b2b;font:15px "PingFang SC",sans-serif;color:#eee;width:%dpx}
.c{float:left;width:%dpx;margin:0 16px 0 0;height:%dpx}.b{width:%dpx;height:%dpx;background:%s;display:flex;align-items:center;justify-content:center}
img{max-width:%dpx;max-height:%dpx}p{margin:4px 0 0;white-space:nowrap;overflow:hidden}</style>%s''' % (W - 16, cell, cell + 46, cell, cell, bg, cell - 16, cell - 16, cells)
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8', dir=os.path.dirname(os.path.abspath(out_png))) as f:
        f.write(page); tmp = f.name
    try:
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--screenshot=' + os.path.abspath(out_png),
                        '--window-size=%d,%d' % (W, H), 'file://' + tmp], check=True, capture_output=True, timeout=120)
    finally:
        os.unlink(tmp)
    return W, H, len(files)
if __name__ == '__main__':
    a = sys.argv
    print(main(a[1], a[2], int(a[3]) if len(a) > 3 else 6, int(a[4]) if len(a) > 4 else 300, a[5] if len(a) > 5 else '#6f7a63'))
