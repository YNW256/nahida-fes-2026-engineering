"""Dump an Affinity document for cutting out reusable elements (lettering converted to curves on the unsaved copy).

  python3 af_elements.py <source.af> [--name 名字] [--no-text] [--depth 5]

Works on a copy in ../_af副本 (the original is never opened), refuses to run while another program is connected to
Affinity. Writes ../素材_矢量/元素_<name>/ : _dump.json (tree, shapes, the text that was there), _结构.txt, 整页.svg.
cut_elements.py then builds the single element files from the dump without touching Affinity again.
"""
import argparse, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shapes_to_svg as S
from af_extract import busy, run_script

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--name'); ap.add_argument('--no-text', action='store_true')
    ap.add_argument('--max', type=int, default=30000); ap.add_argument('--depth', type=int, default=5)
    a = ap.parse_args(); b = busy()
    if b: raise SystemExit('另一个程序正连着 Affinity，已中止：\n' + b)
    title = os.path.splitext(os.path.basename(a.src))[0]; name = a.name or title
    copy = os.path.join(ROOT, '_af副本', os.path.basename(a.src)); os.makedirs(os.path.dirname(copy), exist_ok=True)
    shutil.copy2(a.src, copy)
    js = open(os.path.join(HERE, 'af_elements.js'), encoding='utf-8').read()
    for k, v in (('__DOC__', json.dumps(copy, ensure_ascii=False)), ('__TITLE__', json.dumps(title, ensure_ascii=False)), ('__MAX__', str(a.max)), ('__DEPTH__', str(a.depth)), ('__TEXT__', 'false' if a.no_text else 'true')): js = js.replace(k, v)
    try: out = run_script(js)
    finally: os.remove(copy)
    spreads, leaves, done, texts = {}, {}, None, None
    for line in out.splitlines():
        if line.startswith('LEAVES '): j = json.loads(line[7:]); leaves.setdefault(j['si'], []).extend(j['items'])
        elif line.startswith('SPREAD '): j = json.loads(line[7:]); spreads[j['si']] = j
        elif line.startswith('TEXTS '): texts = json.loads(line[6:])
        elif line.startswith('DONE '): done = json.loads(line[5:])
    if done is None: raise SystemExit('脚本没有正常结束：\n' + out[-2000:])
    out_dir = os.path.join(ROOT, '素材_矢量', '元素_' + name); os.makedirs(out_dir, exist_ok=True)
    json.dump({'source': a.src, 'done': done, 'texts': texts, 'spreads': {str(k): v for k, v in spreads.items()}, 'leaves': {str(k): v for k, v in leaves.items()}},
              open(os.path.join(out_dir, '_dump.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    rep = ['源文件: ' + a.src, '结果: ' + json.dumps(done, ensure_ascii=False), '文字: 找到 %d 处，转成曲线 %d 处，失败 %d 处 %s' % (texts['found'], texts['converted'], texts['failed'], texts.get('firstErr', '')), '']
    for si, sp in sorted(spreads.items()):
        items = leaves.get(si, []); n_under = {}
        for it in items:
            if it.get('curves'):
                parts = it['path'].split('/')
                for k in range(1, len(parts) + 1): n_under['/'.join(parts[:k])] = n_under.get('/'.join(parts[:k]), 0) + 1
        rep.append('== 页 %d  尺寸 %s  顶层图层 %d 个' % (si, sp['box'], sp['layers']))
        for path, tag, nm, vis, tb, nk in sp['tree']:
            rep.append('%s%-12s %-14s %s %s 子项%d 路径%d  %s' % ('  ' * path.count('/'), path, tag.replace('Node', ''), '显示' if vis else '隐藏', tb, nk, n_under.get(path, 0), nm))
        bx = sp['box'] or [0, 0, 1000, 1000]
        svg, st = S.build({'name': 'all', 'op': 1, 'items': items}, origin=(bx[0], bx[1]), fragment=True, uid='p')
        open(os.path.join(out_dir, '整页%s.svg' % ('' if len(spreads) == 1 else '_%d' % si)), 'w', encoding='utf-8').write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s">\n%s\n</svg>\n' % (S.fnum(bx[2]), S.fnum(bx[3]), S.fnum(bx[2]), S.fnum(bx[3]), svg or ''))
        rep.append('')
    rep += ['-- 原来的文字'] + ['   %s %s %s' % (p, b, t.replace('\n', '⏎')[:90]) for p, b, t in texts['list']]
    open(os.path.join(out_dir, '_结构.txt'), 'w', encoding='utf-8').write('\n'.join(rep))
    print(name, json.dumps(done, ensure_ascii=False), '文字 %d/%d' % (texts['converted'], texts['found']), '→', out_dir)

if __name__ == '__main__': main()
