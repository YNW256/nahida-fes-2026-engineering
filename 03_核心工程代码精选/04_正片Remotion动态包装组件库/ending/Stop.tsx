// 结尾 · 公交站：夜里，黄山脚下的一个站（锁屏上是 21:37）。导视静止，只有屏在变。
//
// 站牌照国内最常见的立杆站牌：杆顶一块圆牌（公交图标），杆上挂一块点阵到站屏，下面是站牌本体——
//   顶上绿色一块写线路号和开往哪里，下面一列站名：走过的站是空心圆点（字照样用主绿，夜里灯箱上浅绿读不出来），本站高亮（不再另写「本站」两个小字），终点站用四叶印（不再写一遍「须弥城」）。
// 站名就是这一趟走过的五站：1027 路把她来时的路又走了一遍，接她回去。
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Clover, Txt, V, rand} from '../../travel/kit';
import {HsPeak, HsPeakRange} from '../svg/HuangshanPeaks';
import {ROUTE, STOP_DIR, STOPS, TERMINUS} from './copy';
import {LED_DEEP, LedPanel, LedState, useLed} from './led';

export const GROUND = 1040;                       // 路面
export const SIGN = {x: 172, w: 470, ledY: 250, boardY: 392, boardH: 580, head: 184};   // 最后一行字守住底边 120
const POLE_X = 136;

// ───────── 夜里的黄山（规范「夜景」：天 deep 往 gd 微微渐变，远景剪影，星月 cream） ─────────
// 照 Codex 参考（out/v3x/ending/codex/H1–H3）分层，由后往前每层只放一两样大形：
//   天和星（视差 .34）→ 月亮和月晕（.4）→ 远峰和峰间的索道（.46）→ 近峰和峰顶的松（.58，峰形照 Codex 元素表 H4）→ 云海（.7）→ 路面、站牌、车（1）→ 草丛（1.15）、右上角的松枝（贴着画面角）
// 黄山 = 一团团圆钝的花岗岩峰（莲花峰、天都峰），峰顶几棵平顶的松，峰脚一层云海；远处一根细高的「梦笔生花」。峰顶在第一个镜头里被画面上沿裁掉，拉远以后才看全。
// 世界坐标 = 第一个镜头（CAM0）的画面坐标；拉远看整辆花车时远的层挪得少，画面会到 x −700…3700、y −900…1400，按这么大画
const WX0 = -700, WX1 = 3700, WY0 = -900, WY1 = 1400;
// 10-25 协调会话：夜不够夜 → 天用最深那档（顶上比 deep 还暗，到地平线才回到 deep），剪影墨绿往下压，
//   暖色只给车灯、花车的灯串和站牌灯箱，其他都压暗
export const NIGHT = {
  // 第二轮审查：夜色漂成了橄榄、卡其——每个颜色的红绿比压回三档绿那一带（约 0.6），不带黄
  skyTop: '#2c4804', skyLow: V.deep,     // 整片天在 deep 这一档，顶上再暗一点
  far: '#2a4203',                // 远峰：比身后的天暗一档
  mid: '#203402',                // 近峰：再暗一档
  cloud1: '#3a5c06', cloud2: '#426806',   // 云海：月光下比近峰亮、和天差不多
  ground: '#2b430a', ground2: '#213507', edge: '#3d5f0a', front: '#1a2a01',   // 路面墨绿灰（不带黄，比近峰亮）；前景最深
  pole: '#2f4a04', hoop: '#3e6206', disc: '#365404', glow: 'rgba(247,252,232,.2)', box: V.paper,   // 灯箱是冷的奶白：这一镜的暖色只给车灯
};

export type Cam = {s: number; x: number; y: number};
/** 某一层的镜头：p = 视差系数，远的层推拉得少、挪得少；1 = 和车、站牌同一层 */
export const layerCam = (c: Cam, p: number): Cam => ({s: Math.pow(c.s, p), x: 960 + (c.x - 960) * p, y: 540 + (c.y - 540) * p});
export const camT = (c: Cam) => `translate(${960 - c.x * c.s}px, ${540 - c.y * c.s}px) scale(${c.s})`;
const Layer: React.FC<{cam: Cam; p: number; children: React.ReactNode}> = ({cam, p, children}) => (
  <AbsoluteFill style={{transform: camT(layerCam(cam, p)), transformOrigin: '0 0'}}>
    <svg width={WX1 - WX0} height={WY1 - WY0} viewBox={`${WX0} ${WY0} ${WX1 - WX0} ${WY1 - WY0}`} style={{position: 'absolute', left: WX0, top: WY0, overflow: 'visible'}}>{children}</svg>
  </AbsoluteFill>
);

// 峰形：SVG 会话的黄山峰形元件（src/v3x/svg/HuangshanPeaks.tsx，全片统一一套）；这里只定位置和夜里的颜色
const BASE = 980;
const FAR_PAL = {body: NIGHT.far, shade: '#203502', pine: '#1c2e02'};
const MID_PAL = {body: NIGHT.mid, shade: '#162501', pine: '#142201'};
// 近峰：最前面一座最大（天都峰那样的 tall），压在站牌后面、被画面左边和上沿裁掉；车尾上方一座矮的峰群；拉远以后右边再两座
const MID_PEAKS: {kind: 'cluster' | 'tall' | 'dome' | 'pillar' | 'cluster2'; x: number; s: number; flip?: boolean}[] = [
  {kind: 'tall', x: 180, s: 3.5},
  {kind: 'cluster2', x: 1880, s: 2.6, flip: true},
  {kind: 'cluster', x: 2650, s: 3.0},
  {kind: 'dome', x: 3250, s: 3.2, flip: true},
];
/** 路线大弧：远峰之间一根黄山的索道（细线 + 一个小厢），画在远峰前、近峰后，奶白很淡。
 *  只在拉远的英雄镜头里出现（第一个镜头里它贴着画面上沿、吊厢被切掉） */
const ROPE = {x0: -260, y0: -40, x1: 2620, y1: -220, sag: 160};
const ropeAt = (t: number) => ({x: ROPE.x0 + (ROPE.x1 - ROPE.x0) * t, y: ROPE.y0 + (ROPE.y1 - ROPE.y0) * t + ROPE.sag * 4 * t * (1 - t)});
const ROPE_D = `M${ROPE.x0},${ROPE.y0} Q${(ROPE.x0 + ROPE.x1) / 2},${(ROPE.y0 + ROPE.y1) / 2 + ROPE.sag * 2} ${ROPE.x1},${ROPE.y1}`;
const Ropeway: React.FC<{f: number}> = ({f}) => {
  const c = ropeAt(.62 + .00004 * f);           // 小厢慢慢往右上走（点缀，不占时间）
  return (
    <g opacity={.38}>
      <path d={ROPE_D} fill="none" stroke={V.cream} strokeWidth={3} />
      <path d={`M${c.x},${c.y} V${c.y + 22}`} stroke={V.cream} strokeWidth={3} />
      <rect x={c.x - 17} y={c.y + 20} width={34} height={26} rx={7} fill={V.cream} />
    </g>
  );
};
const Paths: React.FC<{d: string[]; fill: string}> = ({d, fill}) => <>{d.map((x, i) => <path key={i} d={x} fill={fill} />)}</>;
/** 云海：两条长长的软带（很宽很扁的波），盖住峰脚；不是一排一样大的半圆 */
const cloud = (y: number, r: number, ph: number, seed: number) => {
  let d = `M${WX0 - 400},${y}`;
  for (let x = WX0 - 400 + ph, i = 0; x < WX1 + 400; i++) {
    const w = r * (1.6 + 1.4 * rand(seed + i * 1.7)), h = r * (.16 + .14 * rand(seed + i * 2.9));
    d += ` Q${(x + w / 2).toFixed(1)},${(y - h * 2).toFixed(1)} ${(x + w).toFixed(1)},${y}`;
    x += w;
  }
  return `${d} V${WY1} H${WX0 - 400} Z`;
};
/** 星星：五十来颗，大多在画面上半、离车远的地方（碎东西只放外侧）；几颗大的画成四角星，四分之一慢慢闪（点缀，不占时间） */
const STARS = Array.from({length: 56}, (_, i) => {
  const x = WX0 + rand(i * 5.1 + 1) * (WX1 - WX0), y = WY0 + 40 + Math.pow(rand(i * 9.7 + 2), 1.5) * (520 - WY0);
  return {x, y, r: 1.8 + 2.4 * rand(i * 2.3 + 3) ** 2, big: i % 9 === 0, tw: i % 4 === 0, ph: rand(i * 4.4) * 6.28, per: 120 + 140 * rand(i * 6.6)};
}).filter((st) => Math.hypot(st.x - 1110, st.y - 150) > 190);
const MOON = {x: 1110, y: 150, r: 44};

/** 背景（画在车后面）：每层一个镜头。calm 0 → 1 = 主体到位（花车灯全亮），背景主动变空：星星和月晕淡下去一些 */
export const StopBack: React.FC<{f: number; cam: Cam; calm?: number; rope?: number}> = ({f, cam, calm = 0, rope = 0}) => (
  <>
    <Layer cam={cam} p={.34}>
      <defs>
        <linearGradient id="end-sky" x1="0" y1={-400} x2="0" y2={900} gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor={NIGHT.skyTop} /><stop offset="1" stopColor={NIGHT.skyLow} />
        </linearGradient>
      </defs>
      <rect x={WX0} y={WY0} width={WX1 - WX0} height={WY1 - WY0} fill="url(#end-sky)" />
      {STARS.map((st, i) => {
        const o = (st.tw ? .5 + .5 * Math.sin((f / st.per) * 6.28 + st.ph) ** 2 : .85) * (1 - .45 * calm);
        return st.big ? (
          <path key={i} d={`M${st.x},${st.y - st.r * 3} Q${st.x},${st.y} ${st.x + st.r * 3},${st.y} Q${st.x},${st.y} ${st.x},${st.y + st.r * 3} Q${st.x},${st.y} ${st.x - st.r * 3},${st.y} Q${st.x},${st.y} ${st.x},${st.y - st.r * 3} Z`} fill={V.cream} opacity={o} />
        ) : <circle key={i} cx={st.x} cy={st.y} r={st.r} fill={V.cream} opacity={o} />;
      })}
    </Layer>
    <Layer cam={cam} p={.4}>
      <defs><mask id="end-moon"><circle cx={MOON.x} cy={MOON.y} r={MOON.r} fill="#fff" /><circle cx={MOON.x + 20} cy={MOON.y - 16} r={MOON.r * .86} fill="#000" /></mask></defs>
      {/* 月晕：一圈平涂，只比天亮一点点 */}
      <circle cx={MOON.x} cy={MOON.y} r={MOON.r * 2.6} fill={V.cream} opacity={.06 * (1 - .5 * calm)} />
      <circle cx={MOON.x} cy={MOON.y} r={MOON.r} fill={V.cream} mask="url(#end-moon)" />
    </Layer>
    {/* 峰形用 SVG 会话的黄山峰形元件（全片统一一套，照 Codex 元素表 H4）；颜色压到这里的夜 */}
    <Layer cam={cam} p={.46}><HsPeakRange x0={WX0} x1={WX1} base={BASE} h={900} pal={FAR_PAL} seed={5} />{rope > 0 && <g opacity={rope}><Ropeway f={f} /></g>}</Layer>
    <Layer cam={cam} p={.58}>{MID_PEAKS.map((p, i) => <HsPeak key={i} kind={p.kind} x={p.x} y={BASE} s={p.s} flip={p.flip} pal={MID_PAL} pineK={.7} />)}</Layer>
    <Layer cam={cam} p={.7}>
      {/* 云海两排反向慢慢漂（每秒 4–6 px，点缀，不占时间） */}
      <path d={cloud(740, 260, 10, 5)} fill={NIGHT.cloud1} transform={`translate(${-f * .1} 0)`} />
      <path d={cloud(860, 320, -60, 17)} fill={NIGHT.cloud2} transform={`translate(${f * .07} 0)`} />
    </Layer>
    {/* 主体到位（花车灯全亮）：背景整片再压暗一档，对比跟着变小（变空），只剩车是亮的 */}
    {calm > 0 && <AbsoluteFill style={{background: '#121c00', opacity: .46 * calm}} />}
    <Layer cam={cam} p={1}>
      {/* 路面：一条路牙（站台边，稍亮）+ 柏油 + 一排很淡的车道虚线 */}
      <rect x={WX0} y={GROUND} width={WX1 - WX0} height={WY1 - GROUND} fill={NIGHT.ground} />
      <rect x={WX0} y={GROUND} width={WX1 - WX0} height={14} fill={NIGHT.edge} />
      <rect x={WX0} y={GROUND} width={WX1 - WX0} height={3} fill={V.cream} opacity={.3} />
      {Array.from({length: 30}, (_, i) => <rect key={i} x={WX0 + i * 160} y={GROUND + 62} width={84} height={8} rx={4} fill={V.cream} opacity={.22} />)}
      <rect x={WX0} y={GROUND + 120} width={WX1 - WX0} height={WY1 - GROUND - 120} fill={NIGHT.ground2} />
    </Layer>
  </>
);

/** 草丛：站牌脚下一丛，从左下角伸进来 */
const GRASS = Array.from({length: 11}, (_, i) => {
  const x = -40 + i * 26 + 10 * rand(i * 3.1), h = 70 + 110 * Math.sin((i + 1) / 12 * Math.PI) * (.6 + .4 * rand(i * 7.7)), lean = -30 + 70 * rand(i * 5.3);
  return `M${x - 9},${GROUND + 60} Q${x + lean * .3},${GROUND + 60 - h * .6} ${x + lean},${GROUND + 60 - h} Q${x + lean * .2 + 6},${GROUND + 60 - h * .5} ${x + 11},${GROUND + 60} Z`;
});
/** 右上角的黄山松枝：一根粗而拐弯的枝从画面角伸进来，几根细枝，枝头托着平平的针叶团（黄山松的样子：一层层平顶） */
const needlePad = (cx: number, cy: number, w: number, h: number) => {
  // 平平的一团：下沿几乎是直的，上沿三个鼓包（不画针，针叶的碎留给剪影外轮廓）
  const l = cx - w / 2, r = cx + w / 2, b = cy + h * .28;
  return `M${l},${b} Q${l - w * .04},${cy - h * .35} ${l + w * .16},${cy - h * .45} Q${l + w * .26},${cy - h * 1.05} ${cx - w * .02},${cy - h * .82} Q${cx + w * .2},${cy - h * 1.1} ${r - w * .16},${cy - h * .5} Q${r + w * .04},${cy - h * .3} ${r},${b} Q${cx},${b + h * .14} ${l},${b} Z`;
};
/** 一根渐细的枝：沿三次贝塞尔走，从 w0 粗收到 w1 */
const limb = (p0: number[], p1: number[], p2: number[], p3: number[], w0: number, w1: number) => {
  const N = 16, top: string[] = [], bot: string[] = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N, u = 1 - t;
    const x = u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0];
    const y = u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1];
    const dx = 3 * u * u * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]);
    const dy = 3 * u * u * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]);
    const len = Math.hypot(dx, dy) || 1, hw = (w0 + (w1 - w0) * t) / 2;
    top.push(`${(x - dy / len * hw).toFixed(1)},${(y + dx / len * hw).toFixed(1)}`);
    bot.push(`${(x + dy / len * hw).toFixed(1)},${(y - dx / len * hw).toFixed(1)}`);
  }
  return `M${top.join(' L')} L${bot.reverse().join(' L')} Z`;
};
const BRANCH_W = 680;
const BRANCH = [
  limb([740, -50], [610, 20], [480, 10], [340, 100], 62, 30),
  limb([344, 98], [260, 150], [190, 140], [96, 186], 30, 12),
  limb([500, 30], [440, 100], [450, 160], [390, 228], 22, 9),
  limb([620, 10], [610, 60], [650, 96], [620, 146], 18, 8),
  needlePad(96, 190, 230, 60), needlePad(262, 142, 200, 52), needlePad(384, 236, 220, 56),
  needlePad(470, 84, 240, 62), needlePad(624, 152, 170, 48), needlePad(650, 30, 190, 52),
];

/** 前景（画在车和站牌前面）：草丛跟着世界走（视差 1.15）；松枝贴着画面右上角，拉远时缩一点，
 *  花车灯全亮以后（calm）往右上出画，推近时也被推出画面 */
export const StopFront: React.FC<{cam: Cam; f: number; calm?: number}> = ({cam, f, calm = 0}) => {
  const k = Math.pow(Math.min(cam.s, 1), .5);
  const out = Math.max(0, cam.s - 1) * 1100 + calm * 760;
  const sway = 1.2 * Math.sin(f / 150 * 2 * Math.PI);
  return (
    <>
      <Layer cam={cam} p={1.15}><Paths d={GRASS} fill={NIGHT.front} /></Layer>
      <svg width={BRANCH_W + 40} height={330} viewBox={`0 -60 ${BRANCH_W + 40} 330`} style={{position: 'absolute', right: 0, top: 0, transform: `translate(${out}px, ${-out * .6}px) scale(${k}) rotate(${sway}deg)`, transformOrigin: '100% 0%', overflow: 'visible'}}>
        <Paths d={BRANCH} fill={NIGHT.front} />
      </svg>
    </>
  );
};

/** 站牌本体 */
const Board: React.FC = () => {
  const rowH = 58, top = SIGN.head + 26;
  return (
    <div style={{position: 'absolute', left: SIGN.x, top: SIGN.boardY, width: SIGN.w, height: SIGN.boardH}}>
      {/* 夜里站牌是灯箱：四周一圈淡淡的奶白光（不暖，暖色只给车灯）；光从右上来，两层投影往左下（贴地小而实、环境大而软），一圈白边 */}
      <div style={{position: 'absolute', inset: 0, borderRadius: 22, boxShadow: `0 0 90px 18px ${NIGHT.glow}, -4px 8px 12px rgba(74,99,1,.18), -24px 48px 90px rgba(74,99,1,.14), 0 0 0 3px rgba(247,252,232,.7)`}} />
      <div style={{position: 'absolute', inset: 0, background: NIGHT.box, borderRadius: 22, overflow: 'hidden'}}>
        {/* 顶上：线路号 + 开往 */}
        <div style={{position: 'absolute', left: 0, top: 0, width: SIGN.w, height: SIGN.head, background: V.g, display: 'flex', flexDirection: 'column', justifyContent: 'center', paddingLeft: 38, boxSizing: 'border-box'}}>
          <div style={{display: 'flex', alignItems: 'baseline'}}>
            <Txt size={112} color={V.cream} style={{lineHeight: .9}}>{ROUTE}</Txt>
            <Txt size={56} color={V.cream} style={{marginLeft: 8}}>路</Txt>
          </div>
          <Txt size={40} color={V.cream} ls={.06} style={{marginTop: 12}}>{STOP_DIR}</Txt>
        </div>
        {/* 一列站名：竖线串起站点；走过的浅，本站高亮，终点四叶印 */}
        <div style={{position: 'absolute', left: 58, top, width: 8, height: rowH * STOPS.length, background: V.mid, borderRadius: 4}} />
        {[...STOPS, ''].map((s, i) => {
          const y = top + i * rowH, here = i === STOPS.length - 1, end = i === STOPS.length;
          return (
            <div key={i} style={{position: 'absolute', left: 0, top: y, height: rowH, width: SIGN.w, display: 'flex', alignItems: 'center'}}>
              {end ? (
                <div style={{position: 'absolute', left: 40, top: rowH / 2 - 22, width: 44, height: 44, borderRadius: '50%', background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Clover s={30} color={V.cream} /></div>
              ) : (
                <div style={{position: 'absolute', left: 62 - 13, top: rowH / 2 - 13, width: 26, height: 26, borderRadius: '50%', background: here ? V.g : V.paper, boxShadow: `0 0 0 6px ${here ? V.g : V.mid} inset`}} />
              )}
              {end ? (
                <Txt size={46} color={V.g} style={{position: 'absolute', left: 106}}>{TERMINUS}</Txt>
              ) : here ? (
                <div style={{position: 'absolute', left: 92, background: V.g, borderRadius: 12, padding: '6px 14px'}}><Txt size={46} color={V.cream}>{s}</Txt></div>
              ) : (
                <Txt size={46} color={V.gd} style={{position: 'absolute', left: 106}}>{s}</Txt>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** 到站屏：84 × 20 点、点距 5.25（大字 putX2，「即将进站」占 80 列），一行字（还有1站 / 即将进站 / 已到站） */
export const LED_C = 84, LED_R = 20, LED_P = 5.25;
const StopLed: React.FC<{st: LedState}> = ({st}) => {
  const b = useLed(LED_C, LED_R, st);
  // 全片统一的点阵屏：LED_DEEP 墨绿底板、主绿圆角外壳、外面两层投影（同站名卡）
  return <LedPanel b={b} pitch={LED_P} pal={LED_DEEP} r={16} shadow={false} res={2} style={{position: 'absolute', left: SIGN.x, top: SIGN.ledY, borderRadius: 16, boxShadow: `0 0 0 6px ${V.g}, -4px 8px 12px rgba(74,99,1,.18), -24px 48px 90px rgba(74,99,1,.14)`}} />;
};


/** 站牌（画在车前面，车停在它右边，不压住） */
export const StopSign: React.FC<{led: LedState}> = ({led}) => (
  <>
    <div style={{position: 'absolute', left: POLE_X, top: 190, width: 18, height: GROUND - 190 + 6, background: NIGHT.pole, borderRadius: 9}} />
    <div style={{position: 'absolute', left: POLE_X + 9 - 62, top: 128, width: 124, height: 124, borderRadius: '50%', background: NIGHT.disc, boxShadow: `0 8px 0 ${NIGHT.hoop}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <svg width={74} height={74} viewBox="0 0 70 70">
        <rect x={10} y={8} width={50} height={46} rx={9} fill={V.cream} />
        <rect x={16} y={15} width={38} height={18} rx={3} fill={NIGHT.disc} />
        <circle cx={20} cy={58} r={6} fill={V.cream} /><circle cx={50} cy={58} r={6} fill={V.cream} />
      </svg>
    </div>
    {/* 屏和站牌挂在杆上的两道箍 */}
    {[SIGN.ledY + 40, SIGN.boardY + 60, SIGN.boardY + SIGN.boardH - 80].map((y) => <div key={y} style={{position: 'absolute', left: POLE_X - 6, top: y, width: 44, height: 18, background: NIGHT.hoop, borderRadius: 6}} />)}
    <StopLed st={led} />
    <Board />
  </>
);
