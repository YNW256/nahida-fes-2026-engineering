#!/usr/bin/env python3
"""试听合集（10-26 用户：「准备一些备用音效/BGM片段供我接下来选择」）：
  · BGM：现有 8 首配乐各挑三段（开头 / 渐强进主段的地方 / 最响的那一段），每段 20 秒、两头淡入淡出；
  · 音效：第二批每个用途的几条候选（每条最长 6 秒），一条接一条。
每条配一张字卡（编号、用途、文件名、时长），拼成一条视频，听到喜欢的记下编号就行。
输出：06_总装/试听/BGM片段试听.mp4、音效备选试听.mp4 和 试听清单.md；BGM 片段的 WAV 也单独存一份（06_总装/试听/BGM片段/）。
用法：python3 tools/make_audition.py
"""
import json, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = '<正片工程>'
BGM = f'{ROOT}/02_资料/原始素材/BGM'
SFX = f'{ROOT}/05_动效工程/public/v3x/sfx'
OUT = f'{ROOT}/06_总装/试听'
FONT = f'{ROOT}/05_动效工程/public/fonts/FangYuan-VF.ttf'
W, H, SR = 1280, 720, 48000
BG, INK, SUB, ACC = (74, 99, 1), (247, 252, 232), (201, 222, 147), (242, 209, 107)

# 每首用在哪（片序里的垫底），给字卡上写
USE = {
    '盛会启幕的前韵': '开场（夙愿前后）', '遐风碧絮': '启程 / 站名卡 / 换站', '幼叶绽生的曲调': '报幕卡 / 收卡', '斯露莎的歌': '来信卡',
    '净善的遐歌': '大合唱导入与选座', '净善变奏曲': '结尾引导·花车', '生辰的圆舞曲': '片尾名单 / 结束卡', '夙愿': '开场曲（节目本身）',
}


def font(sz: int):
    f = ImageFont.truetype(FONT, sz)
    try:
        f.set_variation_by_axes([700, 100])
    except Exception:
        pass
    return f


def card(path: str, no: str, l1: str, l2: str, l3: str):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((90, 150), no, font=font(120), fill=ACC)
    d.text((90, 330), l1, font=font(52), fill=INK)
    d.text((90, 420), l2, font=font(36), fill=SUB)
    d.text((90, 480), l3, font=font(30), fill=SUB)
    im.save(path)


def pcm(path: str) -> np.ndarray:
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def picks(path: str, dur: float, clip: float = 20):
    """开头、渐强进主段的地方（能量往上跳最多的那一刻）、最响的那 20 秒"""
    x = pcm(path)
    win = 8000
    e = np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(0, len(x) - win, win)])     # 每秒一个 RMS
    sm = np.convolve(e, np.ones(4) / 4, mode='same')
    dif, lo, hi = np.diff(sm), 8, max(9, len(sm) - int(clip))
    rise = lo + int(np.argmax(dif[lo:hi])) if hi - lo > 1 else 0
    loud = int(np.argmax(np.convolve(e, np.ones(int(clip)), mode='valid')))
    out = [('开头', 0.0)]
    if rise > 0:
        out.append(('渐强进主段', max(0.0, rise - 2.0)))
    out.append(('最响的一段', float(loud)))
    # 去掉挨得太近的
    res = []
    for k, t in out:
        t = min(t, max(0.0, dur - clip))
        if all(abs(t - u) > 8 for _, u in res):
            res.append((k, t))
    return res


def seg(i: int, png: str, wav: str, dur: float) -> str:
    out = f'{OUT}/_tmp/s{i:03d}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '30', '-i', png, '-i', wav, '-t', f'{dur:.3f}',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'stillimage', '-pix_fmt', 'yuv420p', '-r', '30',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', str(SR), '-ac', '2', out], check=True)
    return out


def concat(parts, out):
    lst = f'{OUT}/_tmp/list.txt'
    with open(lst, 'w') as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)


def main():
    os.makedirs(f'{OUT}/_tmp', exist_ok=True)
    os.makedirs(f'{OUT}/BGM片段', exist_ok=True)
    md = ['# 试听清单（10-26）', '', '听到喜欢的记下编号告诉我就行。BGM 片段 = 现有配乐里挑的段落；音效 = 第二批 Freesound CC0 候选（第一批 58 条见 02_资料/原始素材/音效/00_下载清单.md）。', '']
    # ── BGM ──
    parts, n = [], 0
    md += ['## BGM 片段', '', '| 编号 | 曲子 | 现在用在 | 段落 | 起点 | 文件 |', '|---|---|---|---|---|---|']
    for fn in sorted(os.listdir(BGM)):
        p = f'{BGM}/{fn}'
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)
        name = next((k for k in USE if k in fn), fn)
        for kind, t in picks(p, dur):
            n += 1
            no = f'B{n:02d}'
            wav = f'{OUT}/BGM片段/{no}_{name}_{kind}_{int(t // 60)}m{int(t % 60):02d}s.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-t', '20', '-i', p, '-af', 'afade=t=in:d=1,afade=t=out:st=18.5:d=1.5',
                            '-ar', str(SR), '-ac', '2', wav], check=True)
            png = f'{OUT}/_tmp/{no}.png'
            card(png, no, f'{name}　·　{kind}', f'从 {int(t // 60)}:{int(t % 60):02d} 起 20 秒', f'现在用在：{USE.get(name, "—")}')
            parts.append(seg(len(parts), png, wav, 20))
            md.append(f'| {no} | {name} | {USE.get(name, "—")} | {kind} | {int(t // 60)}:{int(t % 60):02d} | `BGM片段/{os.path.basename(wav)}` |')
    concat(parts, f'{OUT}/BGM片段试听.mp4')
    # ── 音效 ──
    got = json.load(open(f'{SFX}/_第二批.json'))
    import importlib.util
    spec = importlib.util.spec_from_file_location('fs', f'{ROOT}/tools/fs_cc0_fetch.py'); fs = importlib.util.module_from_spec(spec); spec.loader.exec_module(fs)
    cn = {c[0]: c[1] for c in fs.CUES}
    parts2, k = [], 0
    md += ['', '## 音效候选（第二批）', '', '| 编号 | 用途 | 文件 | 时长 |', '|---|---|---|---|']
    order = [c[0] for c in fs.CUES]
    for cid, files in sorted(got.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else 99):
        for j, f in enumerate(files, 1):
            k += 1
            no = f'S{k:02d}'
            src = f'{SFX}/{f}'
            d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
            dd = min(6.0, d) + .6
            wav = f'{OUT}/_tmp/{no}.wav'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-t', f'{min(6.0, d):.2f}', '-i', src, '-af', f'afade=t=out:st={max(0, min(6.0, d) - .4):.2f}:d=0.4,apad=pad_dur=0.6',
                            '-ar', str(SR), '-ac', '2', wav], check=True)
            png = f'{OUT}/_tmp/{no}.png'
            card(png, no, cn.get(cid, cid), f, f'{d:.1f} 秒' + ('（试听只放前 6 秒）' if d > 6 else ''))
            parts2.append(seg(1000 + len(parts2), png, wav, dd))
            md.append(f'| {no} | {cn.get(cid, cid)} | `05_动效工程/public/v3x/sfx/{f}` | {d:.1f} 秒 |')
    concat(parts2, f'{OUT}/音效备选试听.mp4')
    open(f'{OUT}/试听清单.md', 'w').write('\n'.join(md) + '\n')
    print('ok', n, k)


def station():
    """第三批（10-26 用户：「现在有那种机场或者车站的白噪声吗？开场预热要用」）：车站 / 机场的长环境声，每条从 30% 处取 20 秒，
    统一响度到 -26 LUFS（比的是质感不是音量）；字卡写平稳度（短时响度 LRA，小 = 一直很匀，适合垫 10 分钟）。旧的两条机场声也放进来比"""
    os.makedirs(f'{OUT}/_tmp', exist_ok=True)
    got = json.load(open(f'{SFX}/_第三批.json'))
    import importlib.util
    spec = importlib.util.spec_from_file_location('fs', f'{ROOT}/tools/fs_cc0_fetch.py'); fs = importlib.util.module_from_spec(spec); spec.loader.exec_module(fs)
    cn = {c[0]: c[1] for c in fs.CUES_STATION}
    files = [(cid, f) for cid, fl in got.items() for f in fl] + [('airport_amb', 'airport_amb_01.wav'), ('airport_amb', 'airport_amb_02.wav')]
    cn['airport_amb'] = '（第二批）47 值机大厅（底）'
    parts, md = [], ['', '## 车站 / 机场白噪声（第三批，开场预热用）', '', '统一到 -26 LUFS 试听，每条 20 秒。平稳度 = 短时响度的起伏（LU），越小越匀；10 以上说明有广播、列车进站这类突然变响的地方。', '',
                     '| 编号 | 用途 | 文件 | 原标题 | 全长 | 平稳度 |', '|---|---|---|---|---|---|']
    titles = {}
    for line in open(fs.LIST, encoding='utf-8'):
        m = re.match(r'\| [^|]+ \| ([^|]+) \| https://freesound\.org/[^|]+ \|.*`([a-z_]+_\d+\.wav)`', line)
        if m:
            titles[m.group(2)] = m.group(1).strip()
    for k, (cid, f) in enumerate(files, 1):
        no, src = f'W{k:02d}', f'{SFX}/{f}'
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
        r = subprocess.run(['ffmpeg', '-nostats', '-i', src, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
        lufs, lra = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]), float(re.findall(r'LRA:\s+([\d.]+) LU', r)[-1])
        t0 = max(0.0, min(d * .3, d - 20))
        wav = f'{OUT}/_tmp/{no}.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.2f}', '-t', '20', '-i', src, '-af', f'volume={-26 - lufs:.1f}dB,alimiter=limit=0.89,afade=t=in:d=1,afade=t=out:st=18.5:d=1.5',
                        '-ar', str(SR), '-ac', '2', wav], check=True)
        png = f'{OUT}/_tmp/{no}.png'
        t = titles.get(f, f)
        card(png, no, cn.get(cid, cid), t[:46], f'全长 {int(d // 60)}:{int(d % 60):02d}·平稳度 {lra:.1f}·{f}')
        parts.append(seg(2000 + k, png, wav, 20))
        md.append(f'| {no} | {cn.get(cid, cid)} | `05_动效工程/public/v3x/sfx/{f}` | {t} | {int(d // 60)}:{int(d % 60):02d} | {lra:.1f} |')
    concat(parts, f'{OUT}/车站机场白噪声试听.mp4')
    open(f'{OUT}/试听清单.md', 'a').write('\n'.join(md) + '\n')
    print('ok', len(parts))


if __name__ == '__main__':
    import sys
    station() if 'station' in sys.argv else main()
