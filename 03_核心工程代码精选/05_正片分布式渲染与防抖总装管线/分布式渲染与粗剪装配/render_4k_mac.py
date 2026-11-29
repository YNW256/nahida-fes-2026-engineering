#!/usr/bin/env python3
"""4K 包装段在 Mac 上补渲（10-27 凌晨，用户：「所有东西都在Mac上渲染」「在完成了所有标准版清晰度的作业之后，再去渲染4K60FPS的版本」）。

哪些要渲：片序里的包装段，加上片序外、某个版本要用的合成（EXTRA，比如通用版的投稿版结尾），
  4K 那份（out/v3x/full4k/pkg/<合成>.mp4）没有、或者比 1080 那份旧（1080 今晚重渲过），就重渲。
怎么渲：和 1080 同一个包（out/v3x/full1080/bundle/<入口>），--scale=2 出 3840×2160；包装段 --gl=angle；一次一段、3 个标签页（4K 吃内存，16 GB 的 Mac 上并行两段会爆）。
  python3 scripts/assemble/render_4k_mac.py            列出要渲的再渲
  python3 scripts/assemble/render_4k_mac.py --list     只列，不渲
"""
import json, os, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
PLAN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), '旅叶知微_正片', '01_片序.json')
B, P1, P4 = f'{ROOT}/out/v3x/full1080/bundle', f'{ROOT}/out/v3x/full1080/pkg', f'{ROOT}/out/v3x/full4k/pkg'
EXTRA = [('ending', 'E1-Ending-Upload')]    # 通用版的结尾（片序里第 60 段是保守版）
CLI = ['nice', '-n', '10', 'node', f'{ROOT}/node_modules/@remotion/cli/remotion-cli.js']

def frames(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p],
                       capture_output=True, text=True)
    return int((r.stdout.strip().strip(',') or 0))

def todo():
    plan = json.load(open(PLAN, encoding='utf-8'))
    comps = [(s['入口'], 'A1-Switch7' if s['合成'] == 'A1-Switch' else s['合成']) for s in plan['段'] if s['类型'] == '包装'] + EXTRA
    out = []
    for e, c in dict.fromkeys(comps):
        hd, uhd = f'{P1}/{c}.mp4', f'{P4}/{c}.mp4'
        if not os.path.exists(hd):
            print(f'  ！{c}：1080 那份还没有，先渲 1080'); continue
        if not os.path.exists(uhd) or os.path.getmtime(uhd) < os.path.getmtime(hd) or frames(uhd) != frames(hd):
            out.append((e, c, frames(hd)))
    return sorted(out, key=lambda j: -j[2])

# 10-27 凌晨：轮播会话渲直播后轮播的正式版时放这个标记（渲完删掉）。两个 Remotion 一起渲 4K 会把 16 GB 内存撑爆，所以等它渲完再开；最多等 3 小时
FLAG = os.path.join(os.path.dirname(ROOT), '06_总装', '直播版', '轮播_渲染中.flag')

if __name__ == '__main__':
    t0 = time.time()
    while '--list' not in sys.argv and os.path.exists(FLAG) and time.time() - t0 < 3 * 3600:
        if int(time.time() - t0) % 600 < 30:
            print(f'  轮播在渲（{FLAG} 还在），4K 先等着  {time.strftime("%H:%M")}', flush=True)
        time.sleep(30)
    js = todo()
    print(f'4K 要渲 {len(js)} 段，共 {sum(j[2] for j in js)} 帧：' + '、'.join(c for _, c, _ in js), flush=True)
    if '--list' in sys.argv:
        sys.exit()
    os.makedirs(P4, exist_ok=True)
    for e, c, n in js:
        t = time.time(); tmp = f'{P4}/_{c}.mp4'
        cmd = CLI + ['render', f'{B}/{e}', c, tmp, '--scale=2', '--concurrency=3', '--muted', '--crf=18', '--log=error'] + ([] if c.startswith('P-Preshow') else ['--gl=angle'])
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        got = frames(tmp) if os.path.exists(tmp) else 0
        if r.returncode or got != n:
            print(f'  ✗ {c}：{got}/{n} 帧  {r.stderr[-600:]}', flush=True); continue
        os.replace(tmp, f'{P4}/{c}.mp4')
        dt = time.time() - t
        print(f'  ✓ {c}  {n} 帧  {dt / 60:.1f} 分钟  {n / dt:.1f} 帧/秒  {time.strftime("%H:%M")}', flush=True)
