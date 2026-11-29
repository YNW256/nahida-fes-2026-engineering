#!/usr/bin/env python3
"""终版成片检查（10-26 最终渲染会话）：总装出片以后跑，结果写在成片旁边的 <成片名>_检查/ 里。

  1. 规格：编码、宽高、帧率、总帧数、画面和声音的时长（音画对齐）；总帧数和时间码表逐段加起来要一致
  2. 接缝总览：时间码表里每个段落交界处，前一段最后一帧 + 后一段第一帧，缩小拼成几张总览图
  3. 整片完整解码一遍（VideoToolbox 硬解）：-c copy 拼接处要是编码头不一致会在这里报错；顺带测黑场（超过 1.5 秒的列出来）
  4. 整片响度（EBU R128 积分响度、最大真峰值）
用法：python3 scripts/assemble/qa_final.py <成片.mp4> [--skip-decode]
"""
import csv, json, os, re, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
FONT = f'{ROOT}/public/fonts/FangYuan-VF.ttf'


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors='replace')


def tc2s(tc, fps=60):
    h, m, rest = tc.split(':')
    s, f = rest.split('.')
    return int(h) * 3600 + int(m) * 60 + int(s) + int(f) / fps


def main():
    film = os.path.abspath(sys.argv[1])
    out = os.path.splitext(film)[0] + '_检查'
    os.makedirs(out, exist_ok=True)
    rep = [f'# 成片检查：{os.path.basename(film)}', '', f'检查时间 {time.strftime("%m-%d %H:%M")}', '']

    # 1. 规格
    j = json.loads(sh(['ffprobe', '-v', 'error', '-count_packets', '-show_entries',
                       'stream=codec_type,codec_name,profile,width,height,r_frame_rate,nb_read_packets,duration,sample_rate,channels:format=duration,size,bit_rate',
                       '-of', 'json', film]).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    n = int(v['nb_read_packets'])
    vd, ad = float(v.get('duration', 0)), float(a.get('duration', 0)) if a else 0
    rep += ['## 规格', '',
            f'- 画面：{v["codec_name"]} {v.get("profile", "")}，{v["width"]}×{v["height"]}，{v["r_frame_rate"]}，{n} 帧，{vd:.3f} 秒（{vd / 60:.1f} 分钟）',
            f'- 声音：' + (f'{a["codec_name"]} {a.get("sample_rate")} Hz {a.get("channels")} 声道，{ad:.3f} 秒；音画时长差 {abs(vd - ad) * 1000:.0f} 毫秒' if a else '**没有声音轨**'),
            f'- 文件：{int(j["format"]["size"]) / 2**30:.2f} GiB，平均 {int(j["format"]["bit_rate"]) / 1e6:.1f} Mbps', '']

    # 时间码表
    folder = os.path.dirname(film)
    tcs = next((p for p in [os.path.join(folder, '时间码表_' + os.path.basename(film).split('_终版_')[-1][:9] + '.csv')] + [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.startswith('时间码表_' + os.path.basename(film).split('_终版_')[-1][5:9])] + [os.path.join(folder, '时间码表.csv')] if os.path.exists(p)), '')
    segs = list(csv.DictReader(open(tcs, encoding='utf-8-sig'))) if os.path.exists(tcs) else []
    if segs:
        total = sum(round(float(s['时长(秒)']) * 60) for s in segs)
        rep += [f'- 时间码表 {len(segs)} 段，逐段加起来 {total} 帧（成片 {n} 帧）{"，一致" if abs(total - n) <= len(segs) else "，**对不上**"}', '']

    # 2. 接缝总览
    if segs:
        tiles = []
        fnt = ImageFont.truetype(FONT, 18)
        fnt.set_variation_by_axes([700, 100])
        for k in range(len(segs) - 1):
            t = tc2s(segs[k + 1]['开始'])
            pair = []
            for ts in (max(0, t - 1 / 60), t):
                p = f'{out}/_t.png'
                sh(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ts:.4f}', '-i', film, '-frames:v', '1', '-vf', 'scale=384:216', p])
                pair.append(Image.open(p).convert('RGB') if os.path.exists(p) else Image.new('RGB', (384, 216), (255, 0, 0)))
            tile = Image.new('RGB', (780, 250), (24, 24, 24))
            tile.paste(pair[0], (4, 30)); tile.paste(pair[1], (392, 30))
            d = ImageDraw.Draw(tile)
            d.text((6, 4), f'{segs[k]["段"]} {segs[k]["内容"][:16]}  →  {segs[k + 1]["段"]} {segs[k + 1]["内容"][:16]}   {segs[k + 1]["开始"]}', fill=(240, 240, 220), font=fnt)
            tiles.append(tile)
        if os.path.exists(f'{out}/_t.png'):
            os.remove(f'{out}/_t.png')
        per = 12
        for i in range(0, len(tiles), per):
            g = tiles[i:i + per]
            rows = (len(g) + 1) // 2
            sheet = Image.new('RGB', (1560, 250 * rows), (24, 24, 24))
            for m, t in enumerate(g):
                sheet.paste(t, ((m % 2) * 780, (m // 2) * 250))
            sheet.save(f'{out}/接缝总览_{i // per + 1:02d}.jpg', quality=85)
        rep += [f'## 接缝总览', '', f'{len(tiles)} 处接缝（每处：左 = 前一段最后一帧，右 = 后一段第一帧），见 `接缝总览_*.jpg`。', '']

    # 3. 完整解码 + 黑场
    if '--skip-decode' not in sys.argv:
        t0 = time.time()
        bl = sh(['ffmpeg', '-hide_banner', '-nostats', '-v', 'info', '-hwaccel', 'videotoolbox', '-i', film, '-vf', 'blackdetect=d=1.5:pix_th=0.06',
                 '-an', '-f', 'null', '-']).stderr
        errs = [l for l in bl.splitlines() if re.search(r'error|invalid|corrupt|concealing|missing|non-existing|decode_slice', l, re.I)]
        rep += ['## 完整解码', '', f'用时 {(time.time() - t0) / 60:.1f} 分钟；' + ('**没有解码报错**' if not errs else f'**{len(errs)} 行报错**：'), '']
        rep += [f'    {e}' for e in errs[:30]]
        blacks = re.findall(r'black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)', bl)
        rep += ['', '黑场（超过 1.5 秒）：' + ('无' if not blacks else ''), '']
        for s, e, dur in blacks:
            where = next((f'{x["段"]} {x["内容"]}' for x in segs if tc2s(x['开始']) <= float(s) < tc2s(x['结束'])), '?')
            m, sec = divmod(float(s), 60)
            rep.append(f'- {int(m)}:{sec:05.2f} 起 {float(dur):.1f} 秒（{where}）')
        rep.append('')

    # 4. 响度
    lr = sh(['ffmpeg', '-hide_banner', '-nostats', '-i', film, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', lr)
    P = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', lr)
    rep += ['## 响度', '', f'整片积分响度 {I[-1] if I else "?"} LUFS，最大真峰值 {P[-1] if P else "?"} dBFS', '']
    open(f'{out}/检查报告.md', 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))
    print('→', out)


if __name__ == '__main__':
    main()
