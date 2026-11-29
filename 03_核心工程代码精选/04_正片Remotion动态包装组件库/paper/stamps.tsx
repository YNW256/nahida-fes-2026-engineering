// 第 2 项：景区纪念章和每城的章形。两种章：
//  · 城市章形（ShapedStamp）：章的外形就是这一站的地标剪影（日本风景印、国内景区打卡章都有这种"外形即图案"的做法），
//    下面压一块名牌，城市名和日期反白；每站一种外形，须弥是四叶印。
//  · 风景日戳（RoundStamp）：照邮政风景日戳的版式——一个圆框，上弧地名，中间地标，一条横框里印日期，下弧英文地名。
// 两种章都是单色印泥：边缘有一点毛、面上有细小的漏墨点和大块的轻重不匀（SVG 噪声，固定种子，每帧一样）。
// 地标剪影全部用几何形自己画（零 Codex），每个都放在 200×200 的框里，底边落在 y = 200。
import React from 'react';
import {ljzSil, qinianSil, yingkeSil} from '../svg/stamps/paperSil';
import {FY, V} from '../../travel/kit';

type Sil = {cn: string; en: string; spot: string; body: React.ReactNode};
const W = 'white', K = 'black';

/** 北京 · 天坛祈年殿：三层汉白玉台基、三重檐圆顶、鎏金宝顶 */
const tiantan = (
  // 10-25 重画：祈年殿的三重檐是圆的、往外鼓（不是宝塔那种往上翘的檐角），顶上是圆顶 + 金球，不是尖刺
  <>
    <g fill={W}>
      <rect x={18} y={187} width={164} height={13} /><rect x={32} y={174} width={136} height={11} /><rect x={46} y={162} width={108} height={10} />
      <rect x={66} y={140} width={68} height={22} />
      <path d="M30,145 Q38,124 72,118 H128 Q162,124 170,145 Z" />
      <rect x={76} y={104} width={48} height={14} />
      <path d="M46,108 Q53,90 80,86 H120 Q147,90 154,108 Z" />
      <rect x={83} y={73} width={34} height={13} />
      <path d="M58,76 Q63,50 100,43 Q137,50 142,76 Z" />
      <rect x={98.5} y={30} width={3} height={14} /><circle cx={100} cy={28} r={6} />
    </g>
    <g fill={K}>
      <rect x={36} y={143} width={128} height={2.6} /><rect x={50} y={106} width={100} height={2.2} /><rect x={62} y={74} width={76} height={2} />
      {[0, 1, 2, 3, 4].map((i) => <rect key={i} x={71 + i * 12} y={148} width={5.5} height={12} rx={1} />)}
      {[0, 1, 2, 3].map((i) => <rect key={i} x={80.5 + i * 11} y={110} width={4.5} height={6} rx={1} />)}
      <rect x={20} y={185} width={160} height={2} /><rect x={34} y={172} width={132} height={2} />
      {Array.from({length: 13}, (_, i) => <rect key={`t${i}`} x={24 + i * 12.5} y={189} width={2} height={7} />)}
    </g>
  </>
);

/** 上海 · 东方明珠：三条斜撑、下球、三根立柱、上球、太空舱、天线 */
const pearl = (
  <>
    <g fill={W}>
      <rect x={56} y={194} width={88} height={6} />
      <path d="M64,194 L75,194 L97,164 L90,160 Z" /><path d="M136,194 L125,194 L103,164 L110,160 Z" /><rect x={97} y={170} width={6} height={24} />
      <circle cx={100} cy={158} r={21} />
      <rect x={93} y={96} width={14} height={62} />
      <circle cx={100} cy={92} r={16.5} />
      <rect x={96.5} y={56} width={7} height={36} />
      <circle cx={100} cy={54} r={7.5} />
      <path d="M97.6,54 L99.4,3 L100.6,3 L102.4,54 Z" />
    </g>
    <g fill={K}>
      <rect x={78} y={155} width={44} height={2.6} /><rect x={83} y={89} width={34} height={2.4} />
      <rect x={97.2} y={114} width={1.7} height={36} /><rect x={101.1} y={114} width={1.7} height={36} />
    </g>
  </>
);

/** 重庆 · 李子坝轻轨穿楼：一栋楼、楼腰开洞、轨道梁穿过、一列车正从楼里开出来 */
const lizba = (
  <>
    <g fill={W}>
      <rect x={74} y={22} width={80} height={178} />
      <rect x={82} y={12} width={22} height={10} /><rect x={126} y={16} width={14} height={6} />
      <rect x={0} y={148} width={200} height={8} />
      <rect x={14} y={156} width={8} height={44} /><rect x={180} y={156} width={8} height={44} />
    </g>
    <g fill={K}>
      {Array.from({length: 7}, (_, r) => Array.from({length: 5}, (_, c) => <rect key={`${r}-${c}`} x={82 + c * 14} y={30 + r * 11} width={7} height={5} rx={.8} />))}
      {Array.from({length: 3}, (_, r) => Array.from({length: 5}, (_, c) => <rect key={`b${r}-${c}`} x={82 + c * 14} y={162 + r * 11} width={7} height={5} rx={.8} />))}
      <rect x={74} y={110} width={80} height={38} />
    </g>
    <g fill={W}><path d="M2,147 V133 Q2,114 22,114 H146 V147 Z" /></g>
    <g fill={K}>
      {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => <rect key={i} x={20 + i * 15.5} y={120} width={10} height={9} rx={1.5} />)}
      <rect x={2} y={137} width={144} height={2} /><rect x={66} y={118} width={2} height={27} />
    </g>
  </>
);

/** 成都 · 熊猫：耳朵、脸的粗轮廓、八字眼圈、鼻子、嘴 */
const panda = (
  <>
    <g fill={W}><circle cx={44} cy={64} r={23} /><circle cx={156} cy={64} r={23} /></g>
    <ellipse cx={100} cy={124} rx={78} ry={68} fill={K} />
    <ellipse cx={100} cy={124} rx={74} ry={64} fill="none" stroke={W} strokeWidth={9} />
    <g fill={W}>
      <ellipse cx={70} cy={118} rx={16} ry={23} transform="rotate(38 70 118)" /><ellipse cx={130} cy={118} rx={16} ry={23} transform="rotate(-38 130 118)" />
      <path d="M87,141 Q100,134 113,141 Q107,154 100,155 Q93,154 87,141 Z" />
    </g>
    <g fill={K}><circle cx={74} cy={113} r={5.5} /><circle cx={126} cy={113} r={5.5} /></g>
    <path d="M100,155 V162 M87,161 Q93.5,170 100,162 Q106.5,170 113,161" fill="none" stroke={W} strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round" />
  </>
);

/** 黄山：三座陡峰、峰腰一条云海（反白）、左峰顶一棵伸出长枝的迎客松 */
const huangshan = (
  <>
    <path fill={W} d="M0,200 L0,176 L10,152 L18,158 L28,118 L36,126 L47,73 L56,90 L62,82 L72,128 L80,118 L91,60 L101,24 L109,31 L115,57 L123,49 L133,92 L141,84 L152,60 L160,67 L170,104 L178,98 L190,140 L200,150 L200,200 Z" />
    <path fill={K} d="M0,158 Q12,148 24,156 Q36,146 50,154 Q64,144 78,153 Q92,145 104,152 Q118,143 132,152 Q146,145 158,153 Q172,146 186,154 Q196,149 200,152 V174 Q186,181 170,174 Q154,182 138,175 Q120,182 104,175 Q86,182 70,175 Q52,182 36,175 Q18,181 0,174 Z" />
    <path fill="none" stroke={W} strokeWidth={2.2} strokeLinecap="round" d="M14,166 Q26,160 38,166 M58,163 Q72,157 86,163 M112,164 Q126,158 140,164 M160,166 Q172,160 184,166" />
    <g fill={W}>
      <path d="M44,78 Q47,66 55,58 L58,60 Q51,68 49,79 Z" />
      <ellipse cx={51} cy={54} rx={10} ry={4.2} /><ellipse cx={65} cy={49} rx={15} ry={4.4} /><ellipse cx={74} cy={57} rx={15} ry={4} /><ellipse cx={81} cy={48.5} rx={9} ry={3.4} />
    </g>
  </>
);

/** 须弥 · 四叶印（素材库 clover.svg 的外轮廓和镂空，按 200 框缩放） */
const CLOVER = 'M69.638,0.681C69.452,15.065 66.872,30.095 59.475,35.067C66.772,40.186 69.054,55.251 68.955,69.636C54.571,69.45 39.542,66.869 34.569,59.472C29.451,66.769 14.385,69.051 0,68.953C0.187,54.568 2.77,39.541 10.167,34.569C2.87,29.45 0.588,14.385 0.686,0C15.07,0.186 30.1,2.767 35.072,10.164C40.191,2.867 55.253,0.581 69.638,0.681ZM34.207,44.539C34.556,43.672 34.902,43.658 35.224,44.507C36.355,47.492 39.424,54.535 44.074,57.305C52.082,62.076 60.415,60.92 60.415,60.92C60.415,60.92 61.737,52.611 57.125,44.51C54.414,39.746 47.289,36.522 44.393,35.371C43.615,35.061 43.609,34.754 44.379,34.465C47.282,33.378 54.498,30.29 57.311,25.57C62.082,17.561 60.925,9.228 60.925,9.228C60.925,9.228 52.617,7.906 44.515,12.518C39.812,15.195 36.607,22.171 35.417,25.133C35.077,25.978 34.738,25.979 34.419,25.136C33.291,22.158 30.223,15.104 25.567,12.33C17.559,7.559 9.226,8.716 9.226,8.716C9.226,8.716 7.904,17.024 12.516,25.126C15.159,29.769 21.995,32.949 25.021,34.174C25.933,34.543 25.912,34.92 24.968,35.282C21.899,36.458 15.053,39.497 12.331,44.066C7.56,52.075 8.716,60.408 8.716,60.408C8.716,60.408 17.025,61.729 25.126,57.118C29.808,54.452 33.005,47.524 34.207,44.539Z';
const clover = (
  <g transform="translate(100 104) rotate(45) scale(2.3) translate(-34.82 -34.82)">
    <path d={CLOVER} fill={W} fillRule="evenodd" />
    <circle cx={34.82} cy={34.82} r={3.6} fill={W} />
  </g>
);

export const SIL: Record<string, Sil> = {
  SMR: {cn: '须弥', en: 'SUMERU', spot: '须弥城', body: clover},
  CKG: {cn: '重庆', en: 'CHONGQING', spot: '李子坝', body: lizba},
  CTU: {cn: '成都', en: 'CHENGDU', spot: '熊猫基地', body: panda},
  PEK: {cn: '北京', en: 'BEIJING', spot: '天坛', body: qinianSil()},     // 10-25 换成 svg 会话照照片核对过的祈年殿（原来的读成宝塔）
  SHA: {cn: '上海', en: 'SHANGHAI', spot: '陆家嘴', body: ljzSil()},       // 10-25 换成 svg 会话的陆家嘴三件套（日戳写的就是陆家嘴）
  TXN: {cn: '黄山', en: 'HUANGSHAN', spot: '迎客松', body: yingkeSil()},   // 10-25 换成 svg 会话的迎客松（原来是一排尖峰）
};
export const ORDER = ['SMR', 'CKG', 'CTU', 'PEK', 'SHA', 'TXN'];

/** 印泥的质感：边缘轻微抖动 + 细小漏墨点 + 大块轻重不匀。全在 mask 里做，章底下的东西照样透出来 */
export const InkDefs: React.FC<{id: string; seed: number; x: number; y: number; w: number; h: number; ink?: number}> = ({id, seed, x, y, w, h, ink = 1}) => (
  <>
    <filter id={`r-${id}`} x={x} y={y} width={w} height={h} filterUnits="userSpaceOnUse">
      <feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves={2} seed={seed} result="n" />
      <feDisplacementMap in="SourceGraphic" in2="n" scale={2.2} xChannelSelector="R" yChannelSelector="G" />
    </filter>
    <filter id={`s-${id}`} x={x} y={y} width={w} height={h} filterUnits="userSpaceOnUse">
      <feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves={2} seed={seed + 7} />
      <feColorMatrix type="matrix" values={`0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  ${13 * ink} 0 0 0 ${-8.6 * ink}`} />
    </filter>
    <filter id={`p-${id}`} x={x} y={y} width={w} height={h} filterUnits="userSpaceOnUse">
      <feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves={1} seed={seed + 3} />
      <feColorMatrix type="matrix" values={`0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  ${1.1 * ink} 0 0 0 ${-.42}`} />
    </filter>
  </>
);
export const InkWear: React.FC<{id: string; x: number; y: number; w: number; h: number}> = ({id, x, y, w, h}) => (
  <>
    <rect x={x} y={y} width={w} height={h} filter={`url(#s-${id})`} />
    <rect x={x} y={y} width={w} height={h} filter={`url(#p-${id})`} />
  </>
);

/** 城市章形：地标剪影 + 名牌（城市名、日期反白）。w = 渲染宽度（px） */
export const ShapedStamp: React.FC<{code: string; w: number; id: string; seed?: number; color?: string; date?: string; ink?: number; flat?: boolean}> = ({
  code, w, id, seed = 1, color = V.g, date = '10.27', ink = 1, flat = false,
}) => {
  // flat（10-25 审查）：平涂、不做旧颗粒，章边的字放大（城名 30、日期 26，章宽 180 时约 25 / 22 px）
  const s = SIL[code];
  const vx = -8, vy = -8, vw = 216, vh = 268;
  return (
    <svg width={w} height={(w * vh) / vw} viewBox={`${vx} ${vy} ${vw} ${vh}`} style={{overflow: 'visible', display: 'block'}}>
      <defs>
        <InkDefs id={id} seed={seed} x={vx} y={vy} w={vw} h={vh} ink={ink} />
        <mask id={`m-${id}`} maskUnits="userSpaceOnUse" x={vx} y={vy} width={vw} height={vh}>
          <rect x={vx} y={vy} width={vw} height={vh} fill={K} />
          <g filter={flat ? undefined : `url(#r-${id})`}>
            {s.body}
            <rect x={2} y={208} width={196} height={46} rx={10} fill={W} />
            <text x={16} y={flat ? 243 : 240} fill={K} style={{...FY(700), fontSize: flat ? 30 : 27, letterSpacing: 2} as React.CSSProperties}>{s.cn}</text>
            <text x={186} y={flat ? 241 : 239} fill={K} textAnchor="end" style={{...FY(700), fontSize: flat ? 26 : 21, letterSpacing: 1} as React.CSSProperties}>{date}</text>
          </g>
          {!flat && <InkWear id={id} x={vx} y={vy} w={vw} h={vh} />}
        </mask>
      </defs>
      <rect x={vx} y={vy} width={vw} height={vh} fill={color} mask={`url(#m-${id})`} />
    </svg>
  );
};

/** 风景日戳：圆框，上弧地名，中间地标，一条横框里印日期，下弧英文。d = 渲染直径（px） */
export const RoundStamp: React.FC<{code: string; d: number; id: string; seed?: number; color?: string; date?: string; ink?: number}> = ({
  code, d, id, seed = 1, color = V.g, date = '2026.10.27.19', ink = 1,
}) => {
  const s = SIL[code];
  const R = 100, ri = 93, b0 = 24, b1 = 52;
  const chord = (y: number) => Math.sqrt(ri * ri - y * y);
  const box = -R - 8, size = (R + 8) * 2;
  return (
    <svg width={d} height={d} viewBox={`${box} ${box} ${size} ${size}`} style={{overflow: 'visible', display: 'block'}}>
      <defs>
        <InkDefs id={id} seed={seed} x={box} y={box} w={size} h={size} ink={ink} />
        <clipPath id={`c-${id}`}><path d={`M${-chord(b0)},${b0} A${ri},${ri} 0 1 1 ${chord(b0)},${b0} Z`} /></clipPath>
        <path id={`at-${id}`} d={`M${-72},0 A72,72 0 0 1 72,0`} />
        <path id={`ab-${id}`} d={`M${-79},0 A79,79 0 0 0 79,0`} />
        <mask id={`m-${id}`} maskUnits="userSpaceOnUse" x={box} y={box} width={size} height={size}>
          <rect x={box} y={box} width={size} height={size} fill={K} />
          <g filter={`url(#r-${id})`}>
            <circle r={R} fill="none" stroke={W} strokeWidth={5} />
            {/* 地标：压在日期框上沿，顶部让出上弧的地名 */}
            <g clipPath={`url(#c-${id})`}><g transform={`translate(-46 ${b0 - 92}) scale(.46)`}>{s.body}</g></g>
            <text fill={W} style={{...FY(700), fontSize: 17, letterSpacing: 3} as React.CSSProperties}><textPath href={`#at-${id}`} startOffset="50%" textAnchor="middle">{s.spot.startsWith(s.cn) ? s.spot : `${s.cn}·${s.spot}`}</textPath></text>
            <path d={`M${-chord(b0)},${b0} H${chord(b0)} M${-chord(b1)},${b1} H${chord(b1)}`} stroke={W} strokeWidth={3} />
            <text x={0} y={(b0 + b1) / 2 + 7} textAnchor="middle" fill={W} style={{...FY(700), fontSize: 19, letterSpacing: 1.2} as React.CSSProperties}>{date}</text>
            <text fill={W} style={{...FY(700), fontSize: 13, letterSpacing: 3} as React.CSSProperties}><textPath href={`#ab-${id}`} startOffset="50%" textAnchor="middle">{s.en}</textPath></text>
          </g>
          <InkWear id={id} x={box} y={box} w={size} h={size} />
        </mask>
      </defs>
      <rect x={box} y={box} width={size} height={size} fill={color} mask={`url(#m-${id})`} />
    </svg>
  );
};
