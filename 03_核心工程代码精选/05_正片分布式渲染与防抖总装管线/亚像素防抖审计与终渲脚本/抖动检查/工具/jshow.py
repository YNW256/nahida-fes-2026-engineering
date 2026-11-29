# 打印某段某几块在一段时间里的逐帧位移（? = 相位相关不可信）
# 用法：python3 jshow.py npz 起秒 止秒 j,i [j,i ...] [--y]
import sys, numpy as np
a = [x for x in sys.argv[1:] if not x.startswith('--')]; c = 1 if '--y' in sys.argv else 0
z = np.load(a[0]); D, R = z['D'], z['R']; fps = float(z['fps'])
f0, f1 = int(float(a[1]) * fps), int(float(a[2]) * fps)
for t in a[3:]:
    j, i = map(int, t.split(','))
    print(f'({j},{i}) {"xy"[c]} 帧{f0+1}起:', ' '.join(f'{x:+.1f}' if r > .2 else ' ?  ' for x, r in zip(D[f0:f1, j, i, c], R[f0:f1, j, i])))
