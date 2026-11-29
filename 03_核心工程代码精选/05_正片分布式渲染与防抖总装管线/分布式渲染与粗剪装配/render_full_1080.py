#!/usr/bin/env python3
"""1080p60 全片测试渲染（10-26 用户：「尝试渲染一下1080P60FPS完整视频（缺的没事，有啥用啥，开场10分钟也要）。这是为了测试全片渲染的时长。可以思考优化方案」）。

三步，每步计时，记到 out/v3x/full1080/timing.jsonl，最后写 06_总装/全片_1080p60_测试/渲染耗时.md：
  ① Remotion 渲：片序里所有包装段（02 用验收的 A1-Switch7）+ 开场前 10 段（P-Preshow-1…10），全分辨率 60 fps。
     两个进程并行、各 4 个标签页（测出来比一个进程 6 个标签页快约四成）；
     包装段用 --gl=angle（走 GPU：带模糊 / 滤镜的段快 1.5–6 倍，片尾名单 1.7 → 15 帧/秒），
     开场前翻牌墙用默认渲染器（它在 GPU 上反而慢两成）。
     已经渲好、帧数对的跳过（中断了重跑接着来）。
  ② 开场前 10 段直接拼（同一套编码参数，不重编码），配第六轮带音效 B 的声音。
  ③ build_rough.py --v2 --hd：节目转 1080p60、包装段统一编码、配垫底音乐、拼整片。

10-26 起开场前（叶幕降临）整块归开场前会话：①里不再渲 P-Preshow、也不做②。
开场前会话把带最终声音的 1080p60 成片放在 PRESHOW（out/v3x/full1080/preshow_1080p60.mp4），这里只检查它在不在、多长；
总装按它的实际长度接开场曲（第七轮 605.5 秒，开场曲比第六轮提前 4.5 秒，自动的）。

打包先做好：out/v3x/full1080/bundle/<入口>（各入口 npx remotion bundle 一次，root = src/index.ts）。
用法：python3 scripts/assemble/render_full_1080.py [--refresh-comps] [--only-render] [--skip-render] [--only=合成1,合成2] [--final]
  （--final：终渲那次加，总装出终版文件名）
  （重新打包过就加 --refresh-comps，先把各合成的帧数更新好）

局部替换（10-26 用户：「中间部分也要考虑局部快速替换」）：
  · 包装卡改了：先重新打包那个入口，再 --only=那张卡的合成名（比如 --only=V5-pend-senlin）。只重渲这几张，
    同一入口的其他卡照旧用缓存（不加 --only 时，包比渲染结果新就算过期，会把整个入口都重渲）。
  · 节目换新版：只改片序里的「源」，加 --skip-render 直接总装；总装按内容认中间文件，只重转这一个节目。
  · 最后拼片是 -c copy、不重新压缩，配乐整条重混，换一段约 3–5 分钟（加上那张卡自己的渲染时间）。

10-26 起终渲分到 Mac + Windows 台式机两台：包装段用 dist_render.py（plan → 台式机 render → collect 收进 pkg），
Mac 同时 build_rough.py --v2 --hd --prep 先转节目，收齐以后用本脚本 --skip-render 总装。说明在 06_总装/最终渲染_交接/。
"""
import json, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
PROJ = os.path.dirname(ROOT)
F = f'{ROOT}/out/v3x/full1080'
B, PKG = f'{F}/bundle', f'{F}/pkg'
# 10-26 跨平台：片序按相对位置找（<工作区目录>/旅叶知微_正片/01_片序.json），环境变量 NAHIDA_PLAN 可以改
PLAN = os.environ.get('NAHIDA_PLAN') or os.path.join(os.path.dirname(PROJ), '旅叶知微_正片', '01_片序.json')
PRESHOW = f'{F}/preshow_1080p60.mp4'      # 开场前会话交的成片（带声音），总装 build_rough.py --hd 读的也是它
OUT = f'{PROJ}/06_总装/全片_1080p60_测试'
WORKERS, CONC = 2, 4
LOG = f'{F}/timing.jsonl'
_lock = threading.Lock()
# 10-26 跨平台：Remotion 直接用 node 跑工程里的 CLI（Windows 上 npx 要过 cmd.exe），没有系统 ffprobe 就用 Remotion 自带的；
# 降优先级 Mac 用 nice，Windows 用「低于正常」启动
REMOTION = [shutil.which('node') or 'node', f'{ROOT}/node_modules/@remotion/cli/remotion-cli.js']
FFPROBE = [shutil.which('ffprobe')] if shutil.which('ffprobe') else REMOTION + ['ffprobe']
WIN = os.name == 'nt'
NICE = [] if WIN else ['nice', '-n', '10']
LOW = dict(creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS) if WIN else {}
TXT = dict(capture_output=True, text=True, encoding='utf-8', errors='replace')


def frames_of(path):
    r = subprocess.run([*FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets',
                        '-of', 'csv=p=0', path], **TXT)
    try:
        return int(r.stdout.strip().split(',')[0])
    except ValueError:
        return 0


def refresh_comps():
    """--refresh-comps：重新打包以后，用 npx remotion compositions 把各入口合成的帧数重写进 comps_all.txt（片尾这种会变长短的段，帧数要跟着包走）"""
    import re
    rows = []
    for e in sorted(os.listdir(B)):
        r = subprocess.run([*REMOTION, 'compositions', f'{B}/{e}'], cwd=ROOT, **TXT)
        for line in r.stdout.splitlines():
            m = re.match(r'^(\S+)\s+\d+\s+\d+x\d+\s+(\d+)\s+\(', line)
            if m: rows.append(f'{e} {m.group(1)} {m.group(2)}')
    open(f'{F}/comps_all.txt', 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print(len(rows), '个合成的帧数写进 comps_all.txt')


def durations():
    """各入口里合成的帧数（npx remotion compositions 的输出缓存在 comps_all.txt）"""
    d = {}
    for line in open(f'{F}/comps_all.txt', encoding='utf-8'):
        e, c, n = line.split()
        d[(e, c)] = int(n)
    return d


def jobs():
    plan = json.load(open(PLAN, encoding='utf-8'))
    out = []
    for s in plan['段']:
        if s['类型'] != '包装':
            continue
        c = 'A1-Switch7' if s['合成'] == 'A1-Switch' else s['合成']
        out.append((s['入口'], c, 'angle'))
    d = durations()
    miss = [f'{e}/{c}' for e, c, _ in out if (e, c) not in d]
    if miss:   # 新加的段（10-26 起有 V5-pend-senlin）：先重新打包，再用 npx remotion compositions 把帧数补进 comps_all.txt
        sys.exit('comps_all.txt 里没有这些合成，先重新打包并更新：' + '、'.join(miss))
    out = [(e, c, gl, d[(e, c)]) for e, c, gl in out]
    return sorted(out, key=lambda j: -j[3])   # 长的先渲，两个进程最后一起收尾


def log(rec):
    with _lock:
        open(LOG, 'a', encoding='utf-8').write(json.dumps(rec, ensure_ascii=False) + '\n')
        print(json.dumps(rec, ensure_ascii=False), flush=True)


_newest = {}


def newest(entry):
    """打包目录里最新的文件时间：代码改了要重新打包、素材改了要同步进包，包一变，这个入口的合成都该重渲"""
    with _lock:
        if entry not in _newest:
            _newest[entry] = max((os.path.getmtime(os.path.join(d, f)) for d, _, fs in os.walk(f'{B}/{entry}') for f in fs), default=0)
        return _newest[entry]


ONLY = next((a.split('=', 1)[1].split(',') for a in sys.argv if a.startswith('--only=')), None)


def render(job):
    e, c, gl, n = job
    out = f'{PKG}/{c}.mp4'
    # 10-26：原来只看帧数，长度没变的段改了也会沿用旧渲染；现在还要比包新。给了 --only 就只重渲点名的，其余有就用
    fresh = os.path.exists(out) and frames_of(out) == n and (os.path.getmtime(out) > newest(e) if ONLY is None else c not in ONLY)
    if fresh:
        log(dict(stage='render', comp=c, frames=n, secs=0, skipped=True))
        return
    cmd = [*NICE, *REMOTION, 'render', f'{B}/{e}', c, out, f'--concurrency={CONC}', '--muted', '--crf=18', '--log=error']
    if gl:
        cmd.append(f'--gl={gl}')
    t = time.time()
    r = subprocess.run(cmd, cwd=ROOT, **TXT, **LOW)
    dt = time.time() - t
    got = frames_of(out) if r.returncode == 0 else 0
    log(dict(stage='render', entry=e, comp=c, gl=gl or 'default', frames=n, got=got, secs=round(dt, 1), fps=round(n / dt, 2),
             ok=r.returncode == 0 and got == n, err=r.stderr[-400:] if r.returncode else ''))


def preshow():
    """开场前会话交的成片：只检查，不改（10-26 前这里自己拼 P-Preshow 再配声音，会盖掉开场前会话出的高清）"""
    if not os.path.exists(PRESHOW):
        sys.exit(f'没有开场前成片：{PRESHOW}（等开场前会话出 1080 高清）')
    r = subprocess.run([*FFPROBE, '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration', '-of', 'json', PRESHOW],
                       **TXT)
    j = json.loads(r.stdout)
    kinds = [s['codec_type'] for s in j['streams']]
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    log(dict(stage='preshow_check', secs=0, dur=round(float(j['format']['duration']), 2), size=f"{v['width']}x{v['height']}", fps=v['r_frame_rate'], audio='audio' in kinds))


def assemble():
    t = time.time()
    # --final（10-26 主会话加的）：终版出到 06_总装/终版_1080p60/旅叶知微_正片_终版_<月日_时分>_1080p60.mp4，不覆盖上一版
    r = subprocess.run([sys.executable, 'scripts/assemble/build_rough.py', '--v2', '--hd', *(['--final'] if '--final' in sys.argv else [])], cwd=ROOT, **TXT)
    open(f'{F}/assemble.log', 'w', encoding='utf-8').write(r.stdout + r.stderr)
    log(dict(stage='assemble', secs=round(time.time() - t, 1), ok=r.returncode == 0, tail=(r.stdout + r.stderr)[-300:]))


def report(t0):
    recs = [json.loads(l) for l in open(LOG, encoding='utf-8')]
    run = [r for r in recs if r.get('t0') == t0 or r.get('run') == t0]
    rend = [r for r in run if r['stage'] == 'render' and not r.get('skipped')]
    lines = [f'# 1080p60 全片测试渲染耗时（{time.strftime("%m-%d %H:%M", time.localtime(t0))} 开跑）', '']
    tot = next((r['secs'] for r in run if r['stage'] == 'total'), None)
    if tot:
        lines += [f'总耗时 **{tot / 60:.1f} 分钟**（M1 Pro 10 核 16 GB，渲染期间电脑照常在用，全部 nice 10）。', '']
    st = {}
    for r in run:
        st[r['stage']] = st.get(r['stage'], 0) + r.get('secs', 0)
    lines += ['| 阶段 | 用时 |', '|---|---|']
    for k, name in [('render_wall', '① Remotion 渲包装段 + 开场前（两个进程并行，墙钟）'), ('preshow_concat', '② 开场前拼接配声'), ('assemble', '③ 节目转码 + 统一编码 + 配乐 + 拼整片')]:
        if k in st:
            lines.append(f'| {name} | {st[k] / 60:.1f} 分钟 |')
    lines += ['', '## 每段 Remotion 渲染', '', '| 合成 | 渲染器 | 帧数 | 用时（秒） | 帧/秒 |', '|---|---|---|---|---|']
    for r in sorted(rend, key=lambda r: -r['secs']):
        lines.append(f'| {r["comp"]} | {r["gl"]} | {r["frames"]} | {r["secs"]} | {r["fps"]} |')
    os.makedirs(OUT, exist_ok=True)
    open(f'{OUT}/渲染耗时.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')


def main():
    os.makedirs(PKG, exist_ok=True)
    t0 = round(time.time())
    global log
    base = log
    log = lambda rec: base({**rec, 'run': t0})
    if '--refresh-comps' in sys.argv:
        refresh_comps()
    if '--skip-render' not in sys.argv:
        t = time.time()
        js = jobs()
        print(f'{len(js)} 个合成，共 {sum(j[3] for j in js)} 帧', flush=True)
        with ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(render, js))
        log(dict(stage='render_wall', secs=round(time.time() - t, 1)))
        if '--only-render' in sys.argv:
            return
    preshow()
    assemble()
    log(dict(stage='total', secs=round(time.time() - t0, 1)))
    report(t0)
    print('done', flush=True)


if __name__ == '__main__':
    main()
