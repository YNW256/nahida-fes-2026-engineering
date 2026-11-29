# 读 jscan 的 npz，按块统计抖动：残差 = 位移 - 9 帧滑动平均；反向 = 相邻两帧位移方向相反（都 > .12 px）
import sys, numpy as np
z = np.load(sys.argv[1]); D, R, M, F = z['D'], z['R'], z['M'], z['F']
f0 = int(sys.argv[2]) if len(sys.argv) > 2 else F[0]; f1 = int(sys.argv[3]) if len(sys.argv) > 3 else F[-1]
sel = (F >= f0) & (F <= f1); D, R, M, F = D[sel], R[sel], M[sel], F[sel]
GY, GX = D.shape[1:3]
def sm(v, n=9):
    k = np.ones(n) / n; p = np.pad(v, n // 2, mode='edge'); return np.convolve(p, k, 'valid')
print(f'帧 {F[0]}–{F[-1]}')
for c, name in ((0, 'dx'), (1, 'dy')):
    print(f'--- {name}：每块 残差sd / 反向比例 / 平均位移（px，960 宽）')
    for j in range(GY):
        row = []
        for i in range(GX):
            v = D[:, j, i, c]; ok = R[:, j, i] > .2
            if ok.sum() < 10: row.append('    --       '); continue
            res = (v - sm(v))[ok]
            s = np.sign(np.where(np.abs(v) > .12, v, 0)); rev = np.mean((s[1:] * s[:-1]) < 0)
            row.append(f'{res.std():.2f}/{rev:.2f}/{v[ok].mean():+.2f}')
        print('  '.join(row))
