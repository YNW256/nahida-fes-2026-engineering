// 全片统一的江面（第九轮，用户 25：「开头的这个波浪可以再明显一点，不太建议使用细线作为波浪。你可以大胆的使用比较明显的那种层级关系以及相对紧凑的波峰间距……
// 更有波浪感一些，你可以让它稍微在动的更加明显一些」；「整个全片的波浪就用同一种，不要用太多种，乱七八糟的波浪」）。
// 原来在 transit/Yangtze.tsx 里（只给 25 用），现在 25 开头的重庆江、25 结尾和 26 上海站名卡的黄浦江都用这一个：
//   真透视：镜头高 1，俯角 th（0 = 平视，π/2 = 垂直往下）；一条条「离镜头 z 远」的地面线投到屏幕上，每条线以下一块色带；
//   色带两色相间（层级明显），波峰间距比原来紧一半多；浪峰是一道有厚度的亮色实带（不是细线），越近越厚；
//   浪形是两道正弦叠加、往一个方向走，每层还轻轻起伏。xc = 镜头横移了多少（地面单位），近处的浪自然比远处走得多（真视差）
import React from 'react';
import {V} from '../../travel/kit';
import {mix} from '../svg/style';
import {yzPal} from '../svg/YangtzeMap';

export const P_WATER = yzPal('green');
export const F_LEN = 1158;                           // 焦距（px）：竖直视场约 50°
export const DZ = 528 / F_LEN;                       // 原来的水纹间距（垂直往下看时 528 px，和航道图贴近时的水纹对上）
const DZW = DZ / 1.8;                                // 第九轮：色带间距收紧（比原来密 1.8 倍）
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smoothW = (a: number, b: number, x: number) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
type Pt = [number, number];
export const projectW = (xg: number, z: number, th: number): Pt | null => {
  const sn = Math.sin(th), cs = Math.cos(th), depth = sn + z * cs;
  if (depth < .04) return null;
  return [960 + (F_LEN * xg) / depth, 540 - (F_LEN * (z * sn - cs)) / depth];
};
export type WaterLook = {zBank: number; color: (j: number, z: number) => string; crest: (j: number) => number};

/** 江面：从对岸（zBank）往近处一层层色带。clipTop：只画这条线以下（上面是背景画面）；xc：镜头横移（地面单位） */
export const PerspWater: React.FC<{th: number; f: number; look: WaterLook; clipTop: number; id: string; xc?: number}> = ({th, f, look, clipTop, id, xc = 0}) => {
  const lines: {top: Pt[]; fill: string; crest: number; t: number}[] = [];
  for (let j = Math.floor(look.zBank / DZW - .5); j >= -8; j--) {
    const z = (j + .5) * DZW;
    if (z >= look.zBank) continue;
    const depth0 = Math.sin(th) + z * Math.cos(th);
    if (depth0 < .06) break;
    const pts: Pt[] = [];
    let ok = true;
    const bob = .006 * Math.sin((2 * Math.PI * f) / 96 + j * .9);
    for (let sx = -160; sx <= 2080; sx += 24) {
      const xg = ((sx - 960) * depth0) / F_LEN, xw = xg + xc;
      // 浪形：一道长浪 + 一道短浪，都往同一个方向走（走得比原来快一倍）；短浪让浪峰尖一点
      const zz = z + bob + .05 * Math.sin((2 * Math.PI * (xw - .011 * f)) / 1.05 + j * 1.7) + .018 * Math.sin((2 * Math.PI * (xw - .016 * f)) / .44 + j * 2.3);
      const q = projectW(xg, zz, th);
      if (!q) { ok = false; break; }
      pts.push(q);
    }
    if (!ok) break;
    const base = look.color(j, z);
    lines.push({top: pts, fill: j % 2 ? base : mix(base, P_WATER.bank, .32), crest: look.crest(j), t: Math.max(8, Math.min(36, 15 / depth0))});
  }
  const yb = 540 + F_LEN * Math.tan(Math.atan(1 / look.zBank) - th);   // 对岸水线
  const path = (pts: Pt[]) => pts.map((q, i) => `${i ? 'L' : 'M'}${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' ');
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      <defs><clipPath id={id}><rect x={-10} y={clipTop} width={1940} height={Math.max(0, 1200 - clipTop)} /></clipPath></defs>
      <g clipPath={`url(#${id})`}>
        <rect x={-10} y={Math.max(-10, yb)} width={1940} height={1300} fill={look.color(99, look.zBank)} />
        {lines.map((l, i) => {
          const d = path(l.top);
          // 浪峰亮带：沿浪顶往上一截有厚度的实带（两头和浪顶重合），压在后面那层色带上
          const up = l.top.map(([x, y]) => [x, y - l.t] as Pt).reverse();
          return (
            <g key={i}>
              <path d={`${d} L2080,1400 L-160,1400 Z`} fill={l.fill} />
              {l.crest > 0 && <path d={`${d} ${up.map((q) => `L${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' ')} Z`} fill={P_WATER.ripple} opacity={l.crest} />}
            </g>
          );
        })}
      </g>
    </svg>
  );
};

/** 全片唯一的一套江面颜色（第九轮回看，用户 25：「最后这个上海的波浪还没有改」——上海原来是一套深橄榄色 + 白浪峰，和开头重庆的不一样）：
 *  近处深、远处浅（z > 2.2 以后都是远处的浅色），top = 往下看的程度（垂直往下看时整片变成航道图的水色），浪峰亮带跟着 top 收掉 */
export const lookRiver = (zBank: number, top: number): WaterLook => ({
  zBank,
  color: (j, z) => mix(mix(mix(P_WATER.water, P_WATER.ripple, .25), mix(P_WATER.water, P_WATER.bank, .85), clamp01(1 - z / 2.2)), P_WATER.water, top),
  crest: () => .8 * (1 - top),
});
// 上海站名卡的黄浦江（26）：平视（th = 0）时江岸在 y 780；25 结尾抬头抬到平视就是这一幅。颜色和开头重庆的江同一套（lookRiver）
export const RIVER_SH = '#708f40', RIVER_SH_D = '#5f7d35';
export const PHI_SH = Math.atan(240 / F_LEN);
export const lookShanghai = (th: number): WaterLook => lookRiver(1 / Math.tan(PHI_SH), smoothW(.6, 1.45, th));
