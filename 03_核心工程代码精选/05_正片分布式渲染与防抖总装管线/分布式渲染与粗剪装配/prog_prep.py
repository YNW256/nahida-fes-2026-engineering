#!/usr/bin/env python3
"""节目转码分给台式机（10-26 用户：「要不让windows帮忙转码？」）。

总装（build_rough.py --v2 --hd）要先把每个节目转成 1080p60 的中间文件，按内容命名放在 out/v3x/full1080/work/v_<哈希>.mp4，
在 Mac 上约 20 分钟。这里把这一步搬到台式机：
  export （Mac）   直接执行 build_rough.py 的代码（--v2 --hd --prep），只把它要跑的 ffmpeg 截下来不跑：
                  每条节目的 ffmpeg 参数、输出文件名、帧数写进 outbox/prog_jobs.json，源片克隆进 outbox/prog_src/（APFS 克隆，不占空间）。
                  用的是总装自己的代码，所以文件名、滤镜、编码参数和 Mac 自己转的一模一样；总装那边以后改了，重新 export 就行。
  run    （台式机）照任务单逐条转（要完整版 ffmpeg，Remotion 自带的缺滤镜），输出 results/prog/<文件名>，核帧数。
                  --wait：源片还在传就先转已经到的，等着把剩下的转完（可以一边 pull 一边 run）。
  collect（Mac）   收回来的核帧数，放进 out/v3x/full1080/work/。之后 build_rough.py --v2 --hd --prep 会认出来直接跳过，只量响度。
  check  （Mac）   台式机交回的第一条和 Mac 用同一条命令转的前 120 帧比编码头（流参数、SPS/PPS），再实际 -c copy 拼一次、完整解码看接缝
                  （10-26 主会话提醒：总装最后是 -c copy 拼片，两台 ffmpeg 版本不同，编码头不一致拼接处会卡顿花屏）
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, textwrap, threading, time
from concurrent.futures import ThreadPoolExecutor

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except AttributeError:
    pass

WIN = os.name == 'nt'
HERE = os.path.dirname(os.path.abspath(__file__))
IN_PROJECT = os.path.exists(os.path.join(HERE, 'build_rough.py'))
if IN_PROJECT:
    ROOT = os.path.abspath(os.path.join(HERE, '../..'))
    BOX = f'{ROOT}/out/v3x/dist/outbox'
    WORK = f'{ROOT}/out/v3x/full1080/work'
    INBOX = f'{ROOT}/out/v3x/dist/inbox/prog'
else:
    ROOT = os.environ.get('NAHIDA_RENDER_HOME') or os.path.dirname(HERE)
    BOX = ROOT
OUTDIR = f'{ROOT}/results/prog'
_lock = threading.Lock()


def say(*a):
    with _lock:
        print(f'[{time.strftime("%H:%M:%S")}]', *a, flush=True)


def frames_of(path):
    p = shutil.which('ffprobe')
    if not p:
        sys.exit('没有 ffprobe：要装完整版 ffmpeg（winget install Gyan.FFmpeg），装完开新窗口')
    r = subprocess.run([p, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets',
                        '-of', 'csv=p=0', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        return int(r.stdout.strip().split(',')[0])
    except ValueError:
        return 0


# ───────── export（Mac）─────────

def cmd_export(a):
    br = f'{HERE}/build_rough.py'
    src = open(br, encoding='utf-8').read()
    top, main_block = src.split("\nif __name__ == '__main__':\n", 1)
    g = {'__name__': 'build_rough_capture', '__file__': br}
    exec(compile(top, br, 'exec'), g)
    caps, cur = [], {}
    real_run, real_pf, real_mv = g['run'], g['probe_frames'], g['make_video']

    def fake_run(cmd, **kw):   # 只截「转中间文件」那条 ffmpeg，其余（ffprobe 之类）照常跑
        if 'ffmpeg' in cmd and '-filter_complex' in cmd and cmd[-1].startswith(g['WORK']):
            caps.append((dict(cur), list(cmd)))
            return subprocess.CompletedProcess(cmd, 0, '', '')
        return real_run(cmd, **kw)

    def fake_mv(i, s):
        cur.clear(); cur.update(no=s.get('no'), label=s['label'], kind=s['kind'])
        return real_mv(i, s)
    g['run'] = fake_run
    g['probe_frames'] = lambda p: real_pf(p) if os.path.exists(p) else 0
    g['make_video'] = fake_mv
    g['loudness'] = lambda p: 0.0

    class Stop(Exception):
        pass

    class NoWave:   # --pkg：不加 --prep 跑完所有段的 make_video，一到混音（wave.open）就停
        @staticmethod
        def open(*a, **k):
            raise Stop
    if a.pkg:
        g['wave'] = NoWave
    argv = sys.argv
    plans = [None]
    for sw in a.also_swap:   # --also-swap 60=E1-Ending：另用一份临时片序（把第 60 段换成另一个合成）再截一遍，两版结尾的中间文件都导出；正式片序不动
        no, comp = sw.split('=')
        pl = json.load(open(g['PLAN'], encoding='utf-8'))
        for seg in pl['段']:
            if seg['段号'] == no:
                seg['合成'] = comp
        tmp = os.path.join(os.path.dirname(BOX), f'_plan_swap_{no}.json')
        json.dump(pl, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
        plans.append(tmp)
    real_plan = g['PLAN']
    for pl in plans:
        g['PLAN'] = pl or real_plan
        sys.argv = ['build_rough.py', *a.args.split(), *([] if a.pkg else ['--prep'])]
        try:
            exec(compile(textwrap.dedent(main_block), br, 'exec'), g)
        except Stop:
            pass
        finally:
            sys.argv = argv
    g['PLAN'] = real_plan
    jobs, srcs, seen = [], {}, set()
    for seg, cmd in caps:
        if cmd[-1] in seen:
            continue   # 两遍截到的同一个中间文件只留一条
        seen.add(cmd[-1])
        if seg['kind'] not in (('prog', 'pkg') if a.pkg else ('prog',)):
            continue   # 占位卡这种几秒的，Mac 上做
        i = cmd.index('-i')
        path = cmd[i + 1]
        if '/out/v3x/guest/' in path:
            continue   # 嘉宾口播的低清小样：终版会换成带声音的高清 pkg/G1-Guests.mp4
        if any(x in path for x in a.exclude):
            continue   # --exclude：比如 4K 的嘉宾口播还没渲好时，别拿 1080 那份放大
        name = hashlib.sha1(path.encode()).hexdigest()[:10] + os.path.splitext(path)[1].lower()
        srcs[name] = path
        out = cmd[-1]
        args = cmd[cmd.index('ffmpeg') + 1:-1]
        args[args.index('-i') + 1] = '{IN}'
        n = int(args[args.index('-frames:v') + 1])
        jobs.append(dict(段号=seg['no'], 内容=seg['label'], 源=name, 源大小=os.path.getsize(path), 帧数=n,
                         输出=os.path.basename(out), 参数=args))
    os.makedirs(f'{BOX}/prog_src', exist_ok=True)
    for name, path in srcs.items():
        dst = f'{BOX}/prog_src/{name}'
        if not (os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(path)):
            if os.path.exists(dst):
                os.remove(dst)
            if subprocess.run(['cp', '-c', path, dst]).returncode != 0:
                shutil.copy2(path, dst)
    keep = set(srcs)
    for other in os.listdir(BOX):   # 别的任务单（1080 / 4K）还要用的源片留着
        if other.startswith('prog_jobs') and other.endswith('.json') and other != a.jobs:
            keep |= {j['源'] for j in json.load(open(f'{BOX}/{other}', encoding='utf-8'))['任务']}
    for old in os.listdir(f'{BOX}/prog_src'):
        if old not in keep:
            os.remove(f'{BOX}/prog_src/{old}')
    json.dump(dict(说明='转码任务单（prog_prep.py export 生成，别手改）', 生成=time.strftime('%Y-%m-%d %H:%M'), 总装参数=a.args,
                   总装目录=g['WORK'], 任务=jobs),
              open(f'{BOX}/{a.jobs}', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tot = sum(os.path.getsize(p) for p in srcs.values())
    say(f'要转 {len(jobs)} 条（{sum(j["帧数"] for j in jobs)} 帧），源片 {len(srcs)} 个、{tot / 2**30:.1f} GiB → {BOX}/prog_src')
    for j in jobs:
        say(f'  {j["段号"]} {j["内容"]}  {j["帧数"]} 帧 → {j["输出"]}')


# ───────── run（台式机）─────────

def cmd_run(a):
    ff = shutil.which('ffmpeg')
    if not ff:
        sys.exit('没有 ffmpeg：要装完整版（winget install Gyan.FFmpeg），Remotion 自带的缺 pad / fade / fps 滤镜')
    jobs = json.load(open(f'{BOX}/{a.jobs}', encoding='utf-8'))['任务']
    # 10-26：两台一起转。--only / --skip 按输出文件名或段号挑（开场前 10 分钟的段号是 None，用文件名）；
    # Mac 上直接转进总装目录 out/v3x/full1080/work（--out）
    pick = lambda j, lst: j['输出'] in lst or str(j['段号']) in lst
    if a.only:
        jobs = [j for j in jobs if pick(j, a.only.split(','))]
    if a.skip:
        jobs = [j for j in jobs if not pick(j, a.skip.split(','))]
    global OUTDIR
    if a.out:
        OUTDIR = a.out
    os.makedirs(OUTDIR, exist_ok=True)
    extra = dict(creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS) if WIN else {}
    pre = [] if WIN else ['nice', '-n', '10']

    def ok(j):
        out = f'{OUTDIR}/{j["输出"]}'
        return os.path.exists(out) and (os.path.exists(out + '.json') or (a.out and abs(frames_of(out) - j['帧数']) <= 3))

    def one(j):
        out = f'{OUTDIR}/{j["输出"]}'
        if ok(j):
            return True
        if a.done_in and os.path.exists(f'{a.done_in}/{j["输出"]}.json'):   # 另一台已经交回了（Mac 上看 inbox/prog）
            say(f'跳过 {j["段号"]} {j["内容"]}：另一台已经转好')
            return True
        src = f'{BOX}/prog_src/{j["源"]}'
        if not (os.path.exists(src) and os.path.getsize(src) == j['源大小']):
            return False   # 源片还没传完
        tmp = out[:-4] + '.part.mp4'
        args = [src if x == '{IN}' else x for x in j['参数']]
        t = time.time()
        r = subprocess.run([*pre, ff, *args, tmp], capture_output=True, **extra)
        got = frames_of(tmp) if r.returncode == 0 else 0
        dt = time.time() - t
        if abs(got - j['帧数']) <= 3:   # 和总装一样：源片比算的短一两帧也算对
            os.replace(tmp, out)
            json.dump(dict(帧数=got, 应为=j['帧数'], 字节=os.path.getsize(out), 秒=round(dt, 1)), open(out + '.json', 'w', encoding='utf-8'))
            say(f'✓ {j["段号"]} {j["内容"]}：{got} 帧，{dt:.0f}s（{got / dt:.0f} 帧/秒）')
            return True
        say(f'✗ {j["段号"]} {j["内容"]}：{got}/{j["帧数"]} 帧\n  {r.stderr.decode("utf-8", "replace")[-500:]}')
        return None

    t0 = time.time()
    while True:
        todo = [j for j in jobs if not ok(j) and not (a.done_in and os.path.exists(f'{a.done_in}/{j["输出"]}.json'))]
        if not todo:
            break
        ready = [j for j in todo if os.path.exists(f'{BOX}/prog_src/{j["源"]}') and os.path.getsize(f'{BOX}/prog_src/{j["源"]}') == j['源大小']]
        if ready:
            with ThreadPoolExecutor(a.workers) as ex:   # 默认长的先转；--asc 短的先转（两台从两头往中间转）
                res = list(ex.map(one, sorted(ready, key=lambda j: j['帧数'] if a.asc else -j['帧数'])))
            if any(r is None for r in res):
                sys.exit('有转失败的，先停下在留言板说（贴上面的报错）')
        elif not a.wait:
            break
        else:
            time.sleep(15)
    left = [j['段号'] for j in jobs if not ok(j) and not (a.done_in and os.path.exists(f'{a.done_in}/{j["输出"]}.json'))]
    say(f'用时 {(time.time() - t0) / 60:.1f} 分钟；' + ('全部转好，可以交件：push --from results\\prog --as prog' if not left else f'还没转：{"、".join(left)}（源片没传完？加 --wait）'))


# ───────── collect（Mac）─────────

def cmd_collect(a):
    jobs = json.load(open(f'{BOX}/{a.jobs}', encoding='utf-8'))['任务']
    took, bad = 0, []
    work = json.load(open(f'{BOX}/{a.jobs}', encoding='utf-8')).get('总装目录', WORK)
    for j in jobs:
        p, dst = f'{a.src}/{j["输出"]}', f'{work}/{j["输出"]}'
        if os.path.exists(dst) and abs(frames_of(dst) - j['帧数']) <= 3:
            continue
        if not os.path.exists(p):
            bad.append(f'{j["段号"]} 没交回')
            continue
        got = frames_of(p)
        if abs(got - j['帧数']) > 3:
            bad.append(f'{j["段号"]} 帧数 {got}/{j["帧数"]}')
            continue
        try:
            os.link(p, dst)   # 10-26：硬链接，不复制（4K 节目中间文件 8 GB，Mac 硬盘紧）
        except OSError:
            shutil.copy2(p, dst)
        took += 1
    say(f'收进 {took} 条 → {work}' + ('' if not bad else '；有问题：' + '、'.join(bad)))
    say('接着在 Mac 上跑 build_rough.py --v2 --hd --prep：这些会直接跳过，只量响度')


def cmd_loud(a):
    """（Mac）趁转码的时候先把各节目源片和垫底音乐的响度量好，存进总装自己的缓存（work/loudness.json），总装时就不用再量"""
    br = f'{HERE}/build_rough.py'
    src = open(br, encoding='utf-8').read()
    top, _ = src.split("\nif __name__ == '__main__':\n", 1)
    g = {'__name__': 'build_rough_loud', '__file__': br}
    exec(compile(top, br, 'exec'), g)
    g['WORK'] = f'{ROOT}/out/v3x/full1080/work'
    jobs = json.load(open(f'{BOX}/{a.jobs}', encoding='utf-8'))['任务']
    plan = json.load(open(g['PLAN'], encoding='utf-8'))
    paths = [f'{g["PROJ"]}/{s["源"]}' for s in plan['段'] if s['类型'] == '节目' and '/out/v3x/guest/' not in s['源']]
    paths += [f'{ROOT}/out/v3x/full1080/preshow_1080p60.mp4', f'{ROOT}/out/v3x/full1080/pkg/G1-Guests.mp4', *g['BEDS'].values()]
    for p in dict.fromkeys(paths):
        if os.path.exists(p):
            t = time.time()
            say(f'{g["loudness"](p):6.1f} LUFS  {time.time() - t:4.1f}s  {os.path.basename(p)}')


def headers(path):
    """编码头：流参数 + SPS/PPS 逐字段（trace_headers 只看第一帧）"""
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=codec_name,profile,level,pix_fmt,width,height,r_frame_rate,time_base,has_b_frames,refs,color_range,color_space,'
                        'color_transfer,color_primaries,field_order', '-of', 'json', path], capture_output=True, text=True)
    st = json.loads(r.stdout)['streams'][0]
    r = subprocess.run(['ffmpeg', '-v', 'trace', '-i', path, '-c', 'copy', '-bsf:v', 'trace_headers', '-frames:v', '1', '-f', 'null', '-'],
                       capture_output=True, text=True, errors='replace')
    ps, keep = [], False
    for line in r.stderr.splitlines():
        if 'trace_headers' not in line:
            continue
        body = line.split(']', 1)[-1].strip()
        if 'Sequence Parameter Set' in body or 'Picture Parameter Set' in body:
            keep = True
        elif 'Supplemental Enhancement' in body or 'Slice Header' in body or 'Access Unit Delimiter' in body:
            keep = False
        if keep and '=' in body:
            ps.append(' '.join(body.split()[1:]) if body.split()[0].isdigit() else body)
    return st, ps


def cmd_check(a):
    """台式机交回的第一条和 Mac 用同一条命令转的前 120 帧比编码头和颜色，再实际拼一次、完整解码看接缝"""
    jobs = json.load(open(f'{BOX}/{a.jobs}', encoding='utf-8'))['任务']
    win = a.file
    j = next(x for x in jobs if x['输出'] == os.path.basename(win))
    tmp = f'{ROOT}/out/v3x/dist/prog_check'
    os.makedirs(tmp, exist_ok=True)
    mac = f'{tmp}/mac_{j["输出"]}'
    args = [f'{BOX}/prog_src/{j["源"]}' if x == '{IN}' else x for x in j['参数']]
    args[args.index('-frames:v') + 1] = '120'
    subprocess.run(['nice', '-n', '10', 'ffmpeg', *args, mac], check=True, capture_output=True)
    (sw, pw), (sm, pm) = headers(win), headers(mac)
    diff = {k: (sm.get(k), sw.get(k)) for k in set(sw) | set(sm) if sw.get(k) != sm.get(k)}
    say('流参数', '一致' if not diff else f'不一致（Mac, 台式机）：{diff}')
    import difflib
    d = [l for l in difflib.unified_diff(pm, pw, 'Mac', '台式机', lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))]
    say('SPS/PPS', f'一致（{len(pm)} 个字段）' if not d else '不一致：\n  ' + '\n  '.join(d[:40]))
    # 10-26 夜统一电视范围：编码头一样不代表颜色转得一样（全范围 BT.601 → 电视范围 bt709 要连矩阵一起换），按各自的标记解码第 60 帧比 RGB
    def rgb(path):
        t = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_range,color_space', '-of', 'csv=p=0', path],
                           capture_output=True, text=True).stdout.strip().split(',')
        m = 'bt709' if 'bt709' in t else 'bt601'
        rg = 'pc' if 'pc' in t else 'tv'
        o = f'{tmp}/_{os.path.basename(path)}.png'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vf', f'select=eq(n\\,60),scale=in_color_matrix={m}:in_range={rg}:flags=accurate_rnd+full_chroma_int,format=rgb24',
                        '-frames:v', '1', o], check=True)
        from PIL import Image
        import numpy as np
        return np.asarray(Image.open(o)).astype(float)
    x, y = rgb(mac), rgb(win)
    g = (x[..., 1] > x[..., 0] + 30) & (x[..., 1] > x[..., 2] + 30)
    dm, dg = abs(x - y).mean(), (abs(x - y)[g].mean() if g.any() else 0)
    say(f'颜色（第 60 帧按标记解码）：全图平均差 {dm:.2f} 级，绿色处 {dg:.2f} 级 ' + ('一致' if dm < 1.5 and dg < 3 else '**不一致，先别批量转**（矩阵或范围没转对）'))
    lst = f'{tmp}/list.txt'
    open(lst, 'w').write(f"file '{mac}'\nfile '{os.path.abspath(win)}'\nfile '{mac}'\n")
    cat = f'{tmp}/拼接试验.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', cat], check=True)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', cat, '-f', 'null', '-'], capture_output=True, text=True)
    n = frames_of(cat)
    want = 240 + frames_of(win)
    say(f'Mac 120 帧 + 台式机整条 + Mac 120 帧 直接拼：{n}/{want} 帧，解码' + ('无报错' if not r.stderr.strip() else f'报错：{r.stderr[-600:]}'))


def main():
    ap = argparse.ArgumentParser(description='节目转码分给台式机')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('export'); p.add_argument('--args', default='--v2 --hd', help='总装的模式参数（4K 用主会话加的那个，比如 --v2 --uhd）')
    p.add_argument('--pkg', action='store_true', help='包装段的统一编码也导出（包装段要先渲好）')
    p.add_argument('--exclude', action='append', default=[], help='源路径里含这段字的不导出（可以给多次）')
    p.add_argument('--also-swap', action='append', default=[], help='段号=合成：另用临时片序把这段换成别的合成再导出一遍（比如 60=E1-Ending）')
    p = sub.add_parser('run'); p.add_argument('--workers', type=int, default=3); p.add_argument('--wait', action='store_true')
    p.add_argument('--only', default=''); p.add_argument('--skip', default=''); p.add_argument('--out', help='输出到哪（Mac 上给 out/v3x/full1080/work）')
    p.add_argument('--asc', action='store_true', help='短的先转'); p.add_argument('--done-in', default='', help='另一台交回的文件夹：那里有的就跳过')
    p = sub.add_parser('collect'); p.add_argument('src', nargs='?', default=INBOX if IN_PROJECT else '')
    p = sub.add_parser('check'); p.add_argument('file', help='台式机交回的一条中间文件')
    sub.add_parser('loud')
    for sp in sub.choices.values():
        sp.add_argument('--jobs', default='prog_jobs.json', help='任务单文件名（在出件夹里；4K 用 prog_jobs_4k.json）')
    a = ap.parse_args()
    globals()[f'cmd_{a.cmd}'](a)


if __name__ == '__main__':
    main()
