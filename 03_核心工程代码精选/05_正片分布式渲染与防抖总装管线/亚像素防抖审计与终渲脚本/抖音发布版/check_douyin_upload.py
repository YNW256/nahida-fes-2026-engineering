# 抖音发布版核对：帧数、音画长度、每 60 秒一帧的角标、角标以外和底片的差、声音和底片对齐、尾段原样
#   python3 check_douyin_upload.py <抖音发布版.mp4>
import subprocess, sys, json
import numpy as np
from PIL import Image

OUT = sys.argv[1]
BASE = '<正片主目录>/30_交付/发布用/旅叶知微_正片_通用版_1080p60（1027_0045）.mp4'
TAIL = '<正片工程>/06_总装/抖音发布版/_尾段_带角标_标bt709.mp4'
BADGE = '<正片工程>/06_总装/抖音合作版/角标方案/角标层_上沿_官方原样.png'
NB, NT = 304553, 1322

def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_type,nb_read_packets,duration', '-of', 'json', p], capture_output=True, text=True)
    return {s['codec_type']: s for s in json.loads(r.stdout)['streams']}

def frame(p, t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.4f}', '-i', p, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).astype(float)

def pcm(p, t, d=4):
    # 从头解码再在输出端截（-ss 放在 -i 前面对 AAC 不是逐采样准的，量出来会差几百采样）
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vn', '-ss', f'{t}', '-t', f'{d}', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)

ok = True
s = probe(OUT)
v, a = s['video'], s['audio']
print('帧数', v['nb_read_packets'], '应为', NB + NT, '｜画面', v['duration'], '秒，声音', a['duration'], '秒')
ok &= int(v['nb_read_packets']) == NB + NT and abs(float(v['duration']) - float(a['duration'])) < .03

bd = np.asarray(Image.open(BADGE)).astype(float)
al = bd[..., 3:] / 255
worst_b, worst_o = 0, 0
for t in range(30, 5076, 60):
    # 通用版是拼出来的，帧时间戳在拼接处会差几个刻度（约 0.3 毫秒），整秒 seek 会落到下一帧；往前挪四分之一帧再取，两边取到的是同一帧
    o, b = frame(OUT, t - 1 / 240), frame(BASE, t - 1 / 240)
    exp = b * (1 - al) + bd[..., :3] * al
    db = np.abs(o[:146] - exp[:146]).mean()           # 角标那一条：和「底片叠角标」应有的样子比
    dn = np.abs(o[:146] - b[:146]).mean()             # 同一条和不叠角标的底片比（应明显更大，说明角标在）
    do = np.abs(o[146:] - b[146:]).mean()             # 角标以外：重编压缩误差
    worst_b, worst_o = max(worst_b, db), max(worst_o, do)
    if db > 9 or dn < db * 2 or do > 4:
        ok = False; print(f'  ！{t} 秒：角标条差 {db:.1f}（不叠时 {dn:.1f}），其余差 {do:.1f}')
print(f'角标 85 帧：角标条和应有画面最大差 {worst_b:.1f}，其余画面和底片最大差 {worst_o:.1f}')

for t in (1000, 3000, 5000):
    x, y = pcm(OUT, t), pcm(BASE, t)
    n = min(len(x), len(y)); x, y = x[:n], y[:n]
    c = np.correlate(x[4800:-4800], y, 'valid')
    lag = int(np.argmax(c)) - 4800
    print(f'声音 {t} 秒：偏移 {lag} 采样')
    ok &= lag == 0

# 尾段：解出来的每一帧和尾段文件逐帧比 md5
def fmd5(p, ss=None):
    cmd = ['ffmpeg', '-v', 'error'] + (['-ss', ss] if ss else []) + ['-i', p, '-map', '0:v', '-f', 'framemd5', '-']
    return [l.split(',')[-1].strip() for l in subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines() if not l.startswith('#')]
tail_out = fmd5(OUT, f'{NB / 60 - 2:.4f}')[-NT:]
tail_ref = fmd5(TAIL)
same = sum(1 for p, q in zip(tail_out, tail_ref) if p == q)
print(f'尾段逐帧一致 {same}/{NT}')
ok &= same == NT
print('全部通过' if ok else '有问题，看上面')
