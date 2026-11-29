"""Pull raw vector shapes out of an Affinity .af file through the app's scripting interface.

  python3 af_extract.py <source.af> [--name 输出名] [--hidden] [--max 20000] [--depth 1]

Works on a copy placed in ../_af副本 (the original is never opened), refuses to run while another
program is connected to Affinity, and writes to ../素材_矢量/<name>/ :
  整页[_n].svg     every visible vector shape in page coordinates, grouped per top-level layer
  层_*.svg          one file per top-level layer (or per sub-layer with --depth 2)
  _结构.txt         layer tree with names, sizes, and where text and placed images sit
  _原始数据.txt     the raw dump
"""
import argparse, json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shapes_to_svg as S

def busy():
    return subprocess.run("lsof -nP -iTCP:6767 2>/dev/null | grep ESTABLISHED", shell=True, capture_output=True, text=True).stdout.strip()

def run_script(js):
    import affinity_rpc as rpc
    pre = {'method': 'tools/call', 'params': {'name': 'read_sdk_documentation_topic', 'arguments': {'filename': 'preamble'}}}
    res = rpc.run([pre, {'method': 'tools/call', 'params': {'name': 'execute_script', 'arguments': {'script': js}}}])[-1]
    if 'error' in res: raise SystemExit('Affinity error: ' + json.dumps(res['error'], ensure_ascii=False))
    return '\n'.join(c.get('text', '') for c in res['result'].get('content', []) if c.get('type') == 'text')

def safe(s):
    return ''.join(ch if ch not in '/\\:*?"<>|\n\r\t' else '_' for ch in s).strip()[:28] or '未命名'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--name'); ap.add_argument('--hidden', action='store_true')
    ap.add_argument('--keep-copy', action='store_true'); ap.add_argument('--max', type=int, default=20000); ap.add_argument('--depth', type=int, default=1)
    a = ap.parse_args()
    b = busy()
    if b: raise SystemExit('另一个程序正连着 Affinity，已中止：\n' + b)
    title = os.path.splitext(os.path.basename(a.src))[0]; name = a.name or title
    copy = os.path.join(ROOT, '_af副本', os.path.basename(a.src)); os.makedirs(os.path.dirname(copy), exist_ok=True)
    if os.path.abspath(a.src) != os.path.abspath(copy): shutil.copy2(a.src, copy)
    js = open(os.path.join(HERE, 'af_extract.js'), encoding='utf-8').read()
    js = js.replace('__DOC__', json.dumps(copy, ensure_ascii=False)).replace('__TITLE__', json.dumps(title, ensure_ascii=False)).replace('__MAX__', str(a.max)).replace('__HIDDEN__', 'true' if a.hidden else 'false')
    try:
        out = run_script(js)
    finally:
        if not a.keep_copy and os.path.abspath(a.src) != os.path.abspath(copy) and os.path.getsize(copy) > 20 * 1024 * 1024: os.remove(copy)
    out_dir = os.path.join(ROOT, '素材_矢量', name); os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.endswith('.svg'): os.remove(os.path.join(out_dir, f))
    open(os.path.join(out_dir, '_原始数据.txt'), 'w', encoding='utf-8').write(out)
    spreads, leaves, done = {}, {}, None
    for line in out.splitlines():
        if line.startswith('LEAVES '): j = json.loads(line[7:]); leaves.setdefault(j['si'], []).extend(j['items'])
        elif line.startswith('SPREAD '): j = json.loads(line[7:]); spreads[j['si']] = j
        elif line.startswith('DONE '): done = json.loads(line[5:])
    if done is None: raise SystemExit('脚本没有正常结束：\n' + out[-1500:])
    report = ['源文件: ' + a.src, '结果: ' + json.dumps(done, ensure_ascii=False), '']
    for si, sp in sorted(spreads.items()):
        items = leaves.get(si, []); names = {t[0]: t for t in sp['tree']}
        report.append('== 页 %d  尺寸 %s  顶层图层 %d 个' % (si, sp['box'], sp['layers']))
        groups = {}
        for it in items:
            key = '/'.join(it['path'].split('/')[:a.depth]); groups.setdefault(key, []).append(it)
        suffix = '' if len(spreads) == 1 else '_%d' % si
        # whole page
        bx = sp['box'] or [0, 0, 1000, 1000]; body = []
        for key in sorted(groups, key=lambda k: [int(x) for x in k.split('/')]):
            svg, st = S.build({'name': key, 'op': 1, 'items': groups[key]}, origin=(bx[0], bx[1]), fragment=True, uid='p' + key.replace('/', '_'))
            if svg: body.append('  <g id="L%s" data-name="%s">\n%s\n  </g>' % (key.replace('/', '_'), S.esc(names.get(key, ['', '', ''])[2]), svg))
        open(os.path.join(out_dir, '整页%s.svg' % suffix), 'w', encoding='utf-8').write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s">\n%s\n</svg>\n' % (S.fnum(bx[2]), S.fnum(bx[3]), S.fnum(bx[2]), S.fnum(bx[3]), '\n'.join(body)))
        for t in sp['tree']:
            path, tag, nm, vis, tb, nk = t
            depth = path.count('/')
            line = '%s%-10s %-22s %s %s 子项%d  %s' % ('  ' * depth, path, tag, '显示' if vis else '隐藏', tb, nk, nm)
            if depth < a.depth and path in groups or (depth == a.depth - 1 and path in groups):
                svg, st = S.build({'name': path, 'op': 1, 'items': groups[path]})
                if svg:
                    fn = '层%s_%s_%s.svg' % (suffix, '-'.join('%02d' % int(x) for x in path.split('/')), safe(nm or tag))
                    open(os.path.join(out_dir, fn), 'w', encoding='utf-8').write(svg); line += '   → %s  (%d 个路径)' % (fn, st['paths'])
            report.append(line)
        report.append('')
        txt = [it for it in items if 'text' in it]; img = [it for it in items if 'img' in it]
        if txt: report += ['-- 文字 %d 处' % len(txt)] + ['   %s %s %s' % (it['path'], it['box'], it['text'].replace('\n', '⏎')[:90]) for it in txt] + ['']
        if img: report += ['-- 位图 %d 处' % len(img)] + ['   %s %s %s' % (it['path'], it['box'], it['img']) for it in img] + ['']
    open(os.path.join(out_dir, '_结构.txt'), 'w', encoding='utf-8').write('\n'.join(report))
    print(name, json.dumps(done, ensure_ascii=False), '→', out_dir)

if __name__ == '__main__':
    main()
