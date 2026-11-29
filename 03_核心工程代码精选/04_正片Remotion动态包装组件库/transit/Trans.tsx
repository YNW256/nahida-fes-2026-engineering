// 转场库（检查点 5，transit 负责，别的会话只 import）：报幕卡 → 节目（转入）、节目 → 下一张卡（转出）。
//   用户 10-25：「转场种类要多几种，尤其转出；报幕卡转入节目现在只是放大，太枯燥」。同一种别连着两次用。
//   每一种都是一个现实里的旅行动作，不是抽象的擦除：屏蔽门开合、撕票、翻牌（出发信息牌）、舷窗（遮光板）、盖章、照片显影。
//
// 接法（两个方向都能用的放在 Trans，转入、转出各包一层）：
//   转入：放在报幕卡合成的最后 dur 帧，卡画面当 children 传进来，最后一帧 = 节目第一帧铺满 → 硬切节目（节目第 0 帧和它一模一样）。
//     <ProgIn kind="doors" prog="item-xukong" f={f} at={total - IN_FRAMES.doors}>{卡画面}</ProgIn>
//   转出：放在节目后面那张卡合成的最前 dur 帧，卡画面当 children，第 0 帧 = 节目最后一帧铺满（接节目最后一帧，不用封面）。
//     <ProgOut kind="photo" prog="item-xukong" f={f}>{卡画面}</ProgOut>
//   children 会被画好几份（撕票的两半、翻牌正在翻的那几块），所以里面别放只能出现一次的东西（音频、Sequence 的副作用）。
//   卡画面在转场期间照常往下走（f 不停），转场只是盖在上面或者把它切开。
// 节目的首尾帧在 public/v3x/prog/（协调会话备好的，说明见同目录 说明.md）：
//   转入用 <id>_first.jpg；转出从 <id>_last.jpg（真最后一帧，很多是黑的）开始，要「从节目里拿出一张画面」的（照片）再显影到 <id>_lastlit.jpg。
// 共同的规矩：起步 4 帧缓入、落定 8 帧缓出；弹簧过冲 ≤ 8%；透视 2000px；浮点位移不取整；没有半透明叠化（用户 52→53 的意见）。
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {bez} from '../../lib/motion';
import {EASE, V, kf, prog, rand} from '../../travel/kit';
import {mix} from '../svg/style';
import {WARM} from '../bg/pal';

export type TransKind = 'doors' | 'tear' | 'flap' | 'porthole' | 'stamp' | 'photo';
/** 转入能用的 */
export type InKind = 'doors' | 'tear' | 'flap' | 'porthole' | 'stamp';
/** 转出能用的（照片只能转出：从节目里拿出一张画面） */
export type OutKind = 'photo' | 'doors' | 'tear' | 'flap' | 'porthole';
/** 每种转场的帧数（60 fps） */
export const TRANS_FRAMES: Record<TransKind, number> = {doors: 50, tear: 48, flap: 58, porthole: 56, stamp: 44, photo: 56};
export const IN_FRAMES = TRANS_FRAMES as Record<InKind, number>;
export const OUT_FRAMES = TRANS_FRAMES as Record<OutKind, number>;
/** 节目的首尾帧 */
export const progFrame = (id: string, which: 'first' | 'last' | 'lastlit') => staticFile(`v3x/prog/${id}_${which}.jpg`);

/** 一面：一张图（节目的帧），或者一段画面（卡） */
export type Face = {img: string} | {node: React.ReactNode};
const FULL: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: 1920, height: 1080};
const FaceEl: React.FC<{face: Face}> = ({face}) => ('img' in face ? <Img src={face.img} style={{...FULL, objectFit: 'cover'}} /> : <div style={{...FULL, overflow: 'hidden'}}>{face.node}</div>);
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
/** 起步 4 帧缓入、落定 8 帧缓出的那条（总长 T 时近似成三次贝塞尔） */
const settle = (T: number) => bez(Math.min(.6, 4 / T * 1.6), 0, 1 - Math.min(.6, 8 / T * 1.6), 1);
/** 弹簧收尾：t 帧以后，从 amp 衰减到 0（过冲 ≤ 8% 由调用方给的 amp 保证） */
const spring = (t: number, amp: number, period = 14, decay = 5) => (t <= 0 ? 0 : amp * Math.exp(-t / decay) * Math.sin((t / period) * Math.PI * 2));
const INK_SHADOW = (y: number, b: number, o: number) => `drop-shadow(0px ${y}px ${b}px rgba(74,99,1,${o}))`;

// ───────────────────────────── 屏蔽门 ─────────────────────────────
// 地铁站台的屏蔽门：两扇玻璃门从两边合上（门楣先落下来），门楣上的指示灯亮一下，再往两边滑开，门后面已经是下一段。
// 照真门做：门框是浅色金属，中间大块玻璃（不透明到看不清后面，反光两道斜条），齐腰一道防撞贴（主绿底、四叶草），下面踢脚板，
// 两扇门对缝的地方是一条深色的胶条。门有厚度：滑开时对缝那一侧露出一窄条侧面。
const DOOR_TOP = 150;
const DoorLeaf: React.FC<{side: -1 | 1; x: number}> = ({side, x}) => {
  const W = 960, H = 1080 - DOOR_TOP, F = 30;
  const left = side < 0 ? x : 960 + x;
  const gx = F, gw = W - 2 * F, gy = F, gh = H - 2 * F - 130;
  return (
    <div style={{position: 'absolute', left, top: DOOR_TOP, width: W, height: H}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
        {/* 门的厚度：对缝那一侧的侧面（滑开时露出来） */}
        <rect x={side < 0 ? W - 4 : -14} y={0} width={18} height={H} fill={V.shadow} />
        <rect x={0} y={0} width={W} height={H} fill={mix(V.light, V.cream, .35)} />
        {/* 玻璃：几乎不透明的浅绿，两道反光斜条 */}
        <rect x={gx} y={gy} width={gw} height={gh} rx={10} fill={mix(V.light, V.mid, .3)} />
        <clipPath id={`dg${side}`}><rect x={gx} y={gy} width={gw} height={gh} rx={10} /></clipPath>
        <g clipPath={`url(#dg${side})`}>
          {[[.18, 70], [.34, 22], [.62, 46]].map(([p, w], i) => {
            const cx = gx + gw * (p as number), s = Math.tan((28 * Math.PI) / 180) * gh;
            return <path key={i} d={`M${cx},${gy - 10} L${cx + (w as number)},${gy - 10} L${cx + (w as number) - s},${gy + gh + 10} L${cx - s},${gy + gh + 10} Z`} fill={V.cream} opacity={.55} />;
          })}
          {/* 齐腰的防撞贴：主绿条 + 四叶草 */}
          <rect x={gx} y={gy + gh * .56} width={gw} height={64} fill={V.g} />
          <rect x={gx} y={gy + gh * .56 + 74} width={gw} height={8} fill={V.g} />
          {[0, 1, 2].map((i) => <CloverPath key={i} cx={gx + gw * (side < 0 ? .22 + i * .28 : .22 + i * .28)} cy={gy + gh * .56 + 32} s={40} fill={V.cream} />)}
        </g>
        <rect x={gx} y={gy} width={gw} height={gh} rx={10} fill="none" stroke={V.mid} strokeWidth={4} />
        {/* 踢脚板 */}
        <rect x={0} y={H - 130} width={W} height={130} fill={V.mid} />
        <rect x={0} y={H - 130} width={W} height={8} fill={V.shadow} />
        {/* 对缝的胶条 */}
        <rect x={side < 0 ? W - 14 : 0} y={0} width={14} height={H} rx={7} fill={V.ink} />
      </svg>
    </div>
  );
};
const CloverPath: React.FC<{cx: number; cy: number; s: number; fill: string}> = ({cx, cy, s, fill}) => {
  const r = s * .27;
  return (
    <g fill={fill}>
      {[[0, -1], [1, 0], [0, 1], [-1, 0]].map(([dx, dy], i) => <circle key={i} cx={cx + dx * r * .95} cy={cy + dy * r * .95} r={r} />)}
      <rect x={cx - s * .03} y={cy} width={s * .06} height={s * .5} rx={s * .03} transform={`rotate(-30 ${cx} ${cy})`} />
    </g>
  );
};
const DoorHeader: React.FC<{y: number; lamp: number}> = ({y, lamp}) => (
  <svg width={1920} height={DOOR_TOP + 20} style={{position: 'absolute', left: 0, top: y - DOOR_TOP, overflow: 'visible'}}>
    <rect x={-10} y={0} width={1940} height={DOOR_TOP} fill={V.deep} />
    <rect x={-10} y={DOOR_TOP - 14} width={1940} height={14} fill={V.ink} />
    <rect x={-10} y={DOOR_TOP} width={1940} height={10} fill={V.ink} opacity={.25} />
    {/* 门楣正中的指示灯：开门前亮一下暖黄（关着是深一档的绿） */}
    <circle cx={960} cy={DOOR_TOP / 2 - 4} r={50 + 34 * lamp} fill={WARM} opacity={.28 * lamp} />
    <circle cx={960} cy={DOOR_TOP / 2 - 4} r={26} fill={mix(V.gd, WARM, lamp)} stroke={V.ink} strokeWidth={4} />
    {[-1, 1].map((s) => <rect key={s} x={960 + s * 90 - (s < 0 ? 260 : 0)} y={DOOR_TOP / 2 - 8} width={260} height={8} rx={4} fill={V.g} />)}
  </svg>
);
/** 屏蔽门：0–16 关门（门楣先落），16–24 停（灯亮、门后换成下一面），24–50 开门（门后那一面往前凑一点） */
const Doors: React.FC<{t: number; from: Face; to: Face}> = ({t, from, to}) => {
  const close = prog(t, 0, 16, bez(.35, 0, .15, 1)), open = prog(t, 24, 24, bez(.55, 0, .3, 1));
  const bounce = spring(t - 16, 10, 12, 4);
  const x = (1 - close) * 1000 + open * 1040 - bounce;      // 每扇门离关好的位置多远（往外为正）
  const hy = DOOR_TOP * (prog(t, 0, 12, bez(.3, 0, .2, 1)) - prog(t, 34, 12, bez(.6, 0, .9, .6)));
  const lamp = kf(t, [16, 19, 30, 36], [0, 1, 1, 0]);
  const behind = t < 20 ? from : to;
  const push = 1 + .035 * (1 - prog(t, 24, 24, bez(.3, 0, .2, 1)));
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <div style={{...FULL, transform: t >= 20 ? `scale(${push})` : undefined}}><FaceEl face={behind} /></div>
      <div style={{...FULL, filter: INK_SHADOW(10, 18, .22)}}>
        <DoorLeaf side={-1} x={-x} />
        <DoorLeaf side={1} x={x} />
      </div>
      <DoorHeader y={hy} lamp={lamp} />
    </AbsoluteFill>
  );
};

// ───────────────────────────── 撕票 ─────────────────────────────
// 先在画面中间打一排孔（从上往下一个个打穿，孔里先露出后面那一面），两半绷一下，再从上往下撕开：
// 两半绕底端转开、往两边甩出去（带一点 3D 的翻转），撕口是一排半圆的齿，纸边亮一线。
const HOLE_R = 9, HOLE_GAP = 34, NH = Math.ceil(1080 / HOLE_GAP) + 1;
const tearPath = (x0: number, rs: number[], side: -1 | 1) => {
  const far = side < 0 ? -600 : 2520;
  let d = `M${far},-600 L${x0},-600`;
  rs.forEach((r, k) => {
    const y = 17 + k * HOLE_GAP;
    if (r > .2) d += ` L${x0},${y - r} A${r},${r} 0 0 ${side < 0 ? 0 : 1} ${x0},${y + r}`;
  });
  return d + ` L${x0},1680 L${far},1680 Z`;
};
const tearEdge = (x0: number, rs: number[], side: -1 | 1) => {
  let d = `M${x0},-20`;
  rs.forEach((r, k) => {
    const y = 17 + k * HOLE_GAP;
    if (r > .2) d += ` L${x0},${y - r} A${r},${r} 0 0 ${side < 0 ? 0 : 1} ${x0},${y + r}`;
  });
  return d + ` L${x0},1100`;
};
const Tear: React.FC<{t: number; from: Face; to: Face}> = ({t, from, to}) => {
  const x0 = 960;
  const rs = Array.from({length: NH}, (_, k) => HOLE_R * prog(t, (k / NH) * 12, 3, bez(.2, 0, .3, 1.4)));
  const tense = Math.sin(clamp01((t - 13) / 6) * Math.PI) * 4;
  const rip = prog(t, 18, 14, bez(.5, 0, .7, .8)), fly = prog(t, 24, 20, bez(.55, 0, .9, .5));
  const half = (side: -1 | 1) => {
    const rz = side * (10 * rip + 8 * fly), dx = side * (tense + 1500 * fly), dy = 260 * fly, ry = side * -22 * fly;
    return (
      <div key={side} style={{...FULL, transformOrigin: `${x0}px 1120px`, transform: `translate(${dx}px, ${dy}px) rotateY(${ry}deg) rotate(${rz}deg)`, filter: t > 16 ? INK_SHADOW(10 + 20 * fly, 16 + 20 * fly, .3) : undefined}}>
        <div style={{...FULL, clipPath: `path('${tearPath(x0, rs, side)}')`}}><FaceEl face={from} /></div>
        <svg width={1920} height={1080} style={{...FULL, overflow: 'visible'}}>
          <path d={tearEdge(x0, rs, side)} fill="none" stroke={V.cream} strokeWidth={4} opacity={clamp01((t - 10) / 6)} />
        </svg>
      </div>
    );
  };
  const reveal = 1 + .05 * (1 - prog(t, 16, 30, bez(.3, 0, .2, 1)));
  return (
    <AbsoluteFill style={{overflow: 'hidden', perspective: '2000px', perspectiveOrigin: '960px 540px'}}>
      <div style={{...FULL, transform: `scale(${reveal})`}}><FaceEl face={to} /></div>
      {fly < 1 && <>{half(-1)}{half(1)}</>}
    </AbsoluteFill>
  );
};

// ───────────────────────────── 翻牌 ─────────────────────────────
// 车站的翻牌信息牌（split-flap）：画面切成 6 行 × 4 列的牌，从左上往右下一块块翻；每块先翻到一张空牌（深绿、细框），再翻到下一面。
// 照真牌的翻法：上半张绕中线往下倒（先慢后快，像掉下去），过了 90° 看到的是它背面 = 新的下半张，落到底弹一下（≤ 8%）。
// 第七轮（用户：「根本没有单个单元这么长的翻牌器」「翻牌器尽量是方形或者接近方形的」）：4 × 6 的长条改成 10 × 6，每片 192 × 180，接近方形
const FR = 6, FC = 10, FW = 1920 / FC, FH = 1080 / FR, FLIP = 9;
/** 每一块第几帧开始翻第一下 */
const flapStart = (i: number, j: number) => j * 1.4 + i * 2.2 + rand(i * 7 + j * 13 + 5) * 2.5;   // 列多了，起翻的间隔按比例压，整段仍在 58 帧里翻完
const flapAngle = (t: number) => {
  if (t <= 0) return 0;
  if (t >= FLIP) return 180 - spring(t - FLIP, 12, 8, 3);
  const s = t / FLIP;
  return 180 * s * s;
};
// 翻牌的牌面用全片最深的墨绿（真翻牌是近黑的），整屏一瞬间是一块信息牌，不是一片高饱和绿（全局第 9 条）
const GAP = mix(V.ink, '#1c2600', .55), FACE_T = mix(V.ink, V.deep, .28), FACE_B = V.ink;
/** 空牌：一块真翻牌的样子——牌和牌之间一道深缝，牌面上半比下半亮一档，中间一道铰链缝 */
const Blank: React.FC<{i: number; j: number; part: 'top' | 'bot'}> = ({part}) => (
  <svg width={FW} height={FH / 2} style={{position: 'absolute', left: 0, top: 0}}>
    <rect width={FW} height={FH / 2} fill={GAP} />
    {part === 'top' ? <>
      <rect x={6} y={6} width={FW - 12} height={FH / 2 - 8} rx={12} fill={FACE_T} />
      <rect x={6} y={FH / 2 - 14} width={FW - 12} height={12} fill={FACE_T} />
    </> : <>
      <rect x={6} y={2} width={FW - 12} height={FH / 2 - 8} rx={12} fill={FACE_B} />
      <rect x={6} y={2} width={FW - 12} height={12} fill={FACE_B} />
      <rect x={6} y={2} width={FW - 12} height={5} fill={GAP} opacity={.6} />
    </>}
  </svg>
);
type FlapFace = 'from' | 'mid' | 'to';
type Rect4 = [number, number, number, number];
const rectsPath = (rs: Rect4[]) => rs.map(([x, y, w, h]) => `M${x},${y} h${w} v${h} h${-w} Z`).join(' ');
const Flap: React.FC<{t: number; from: Face; to: Face}> = ({t, from, to}) => {
  // 底：「画面」那一面整张垫在最底下画一次（两面都是画面时垫下一面）；另一面不动的部分合成一份、用一个裁切画出来，
  // 只有正在翻的那几片单独画（避免把卡画面画几十份）
  const baseIs: FlapFace = 'node' in to ? 'to' : 'from';
  const face = (which: FlapFace) => (which === 'from' ? from : to);
  const still: Record<'from' | 'to', Rect4[]> = {from: [], to: []};
  const blanks: React.ReactNode[] = [], flaps: React.ReactNode[] = [];
  const put = (which: FlapFace, i: number, j: number, part: 'top' | 'bot' | 'all') => {
    const y = i * FH + (part === 'bot' ? FH / 2 : 0), h = part === 'all' ? FH : FH / 2;
    if (which === 'mid') {
      if (part !== 'bot') blanks.push(<div key={`bt${i}${j}`} style={{position: 'absolute', left: j * FW, top: i * FH, width: FW, height: FH / 2, overflow: 'hidden'}}><Blank i={i} j={j} part="top" /></div>);
      if (part !== 'top') blanks.push(<div key={`bb${i}${j}`} style={{position: 'absolute', left: j * FW, top: i * FH + FH / 2, width: FW, height: FH / 2, overflow: 'hidden'}}><Blank i={i} j={j} part="bot" /></div>);
      return;
    }
    if (which !== baseIs) still[which].push([j * FW, y, FW, h]);
  };
  /** 翻片上的那半张（单独画一份，跟着翻） */
  const flapFace = (which: FlapFace, i: number, j: number, part: 'top' | 'bot') => {
    if (which === 'mid') return <Blank i={i} j={j} part={part} />;
    const y0 = i * FH + (part === 'bot' ? FH / 2 : 0);
    return <div style={{position: 'absolute', left: -j * FW, top: -y0, width: 1920, height: 1080}}><FaceEl face={face(which)} /></div>;
  };
  for (let i = 0; i < FR; i++) for (let j = 0; j < FC; j++) {
    const s0 = flapStart(i, j), s1 = s0 + FLIP + 3 + rand(i * 3 + j * 11) * 4;
    const ta = t - s0, tb = t - s1;
    if (ta <= 0) { put('from', i, j, 'all'); continue; }
    if (tb >= FLIP + 6) { put('to', i, j, 'all'); continue; }
    const [oldF, newF, tt]: [FlapFace, FlapFace, number] = tb > 0 ? ['mid', 'to', tb] : ['from', 'mid', ta];
    const a = flapAngle(tt);
    // 不动的上半 = 新的上半；不动的下半 = 旧的下半（翻片落下、弹完之前）
    put(newF, i, j, 'top');
    put(tt < FLIP + 6 ? oldF : newF, i, j, 'bot');
    const front = a < 90;
    flaps.push(
      <div key={`f${i}${j}`} style={{position: 'absolute', left: j * FW, top: i * FH + (front ? 0 : FH / 2), width: FW, height: FH / 2, overflow: 'hidden',
        transformOrigin: front ? '50% 100%' : '50% 0%', transform: `perspective(1400px) rotateX(${front ? -a : 180 - a}deg)`,
        filter: `brightness(${front ? 1 - .25 * (a / 90) : .75 + .25 * ((a - 90) / 90)})`}}>{front ? flapFace(oldF, i, j, 'top') : flapFace(newF, i, j, 'bot')}</div>,
    );
  }
  const other: 'from' | 'to' = baseIs === 'from' ? 'to' : 'from';
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: GAP}}>
      <FaceEl face={face(baseIs)} />
      {still[other].length > 0 && <div style={{...FULL, clipPath: `path('${rectsPath(still[other])}')`}}><FaceEl face={face(other)} /></div>}
      {blanks}
      {flaps}
    </AbsoluteFill>
  );
};

// ───────────────────────────── 舷窗 ─────────────────────────────
// 客机的舷窗：圆角很大的竖窗、一圈奶白的内饰板窗框、斜着往里收的窗洞、拉下来的遮光板（横棱、下沿一道拉手）。
// 窗从远处飞过来（带一点 3D 的偏转），遮光板往上推开，窗里是下一面，然后镜头穿过窗洞（窗框出画）。
// 反过来用（转出）就是从窗里退出来：窗框从画面外收进来，遮光板拉下，窗退远。
const PW = 600, PH = 840;                                           // 窗洞（缩放 1 时）
const winPath = (w: number, h: number, cx = 0, cy = 0) => {
  const r = w * .46, x = cx - w / 2, y = cy - h / 2;
  return `M${x + r},${y} L${x + w - r},${y} A${r},${r} 0 0 1 ${x + w},${y + r} L${x + w},${y + h - r} A${r},${r} 0 0 1 ${x + w - r},${y + h} L${x + r},${y + h} A${r},${r} 0 0 1 ${x},${y + h - r} L${x},${y + r} A${r},${r} 0 0 1 ${x + r},${y} Z`;
};
const PortholeFrame: React.FC<{shade: number}> = ({shade}) => {
  const B = 150;                                                    // 内饰板宽
  return (
    <svg width={PW + 2 * B + 200} height={PH + 2 * B + 200} viewBox={`${-PW / 2 - B - 100} ${-PH / 2 - B - 100} ${PW + 2 * B + 200} ${PH + 2 * B + 200}`} style={{position: 'absolute', left: -PW / 2 - B - 100, top: -PH / 2 - B - 100, overflow: 'visible'}}>
      <defs><clipPath id="phole"><path d={winPath(PW, PH)} /></clipPath></defs>
      {/* 内饰板：外圈奶白，往里一圈浅、一圈中（窗洞的斜面），最里一道深色的胶边 */}
      <path d={winPath(PW + 2 * B, PH + 2 * B) + winPath(PW, PH)} fillRule="evenodd" fill={V.cream} />
      <path d={winPath(PW + 2 * B - 26, PH + 2 * B - 26) + winPath(PW + 2 * B - 34, PH + 2 * B - 34)} fillRule="evenodd" fill={V.light} />
      <path d={winPath(PW + 70, PH + 70) + winPath(PW, PH)} fillRule="evenodd" fill={V.light} />
      <path d={winPath(PW + 30, PH + 30) + winPath(PW, PH)} fillRule="evenodd" fill={V.mid} />
      <path d={winPath(PW, PH)} fill="none" stroke={V.ink} strokeWidth={8} />
      {/* 遮光板：从上往下拉，shade = 拉下来多少（1 = 关严） */}
      <g clipPath="url(#phole)">
        <g transform={`translate(0 ${-(1 - shade) * PH})`}>
          <rect x={-PW / 2} y={-PH / 2 - 20} width={PW} height={PH + 20} fill={V.cream} />
          {Array.from({length: 9}, (_, k) => <rect key={k} x={-PW / 2} y={-PH / 2 + 60 + k * 80} width={PW} height={6} fill={V.light} />)}
          <rect x={-PW / 2} y={PH / 2 - 46} width={PW} height={46} fill={V.light} />
          <rect x={-90} y={PH / 2 - 34} width={180} height={18} rx={9} fill={V.mid} />
        </g>
      </g>
    </svg>
  );
};
/** dir 1 = 穿进窗里（from 在窗外、to 在窗里）；-1 = 从窗里退出来（from 在窗里、to 在窗外） */
const Porthole: React.FC<{t: number; from: Face; to: Face; dir: 1 | -1; dur: number}> = ({t, from, to, dir, dur}) => {
  const u = dir > 0 ? t : dur - t;                                  // 按「穿进去」的时间轴算，转出时倒着放
  const outside = dir > 0 ? from : to, inside = dir > 0 ? to : from;
  // 0–16 飞近（.16 → .62），16–30 遮光板推上去（窗再凑近一点），30–56 穿过去（对数放大到 4.8，窗框出画）
  const s1 = Math.exp(lerp(Math.log(.16), Math.log(.62), prog(u, 0, 16, bez(.2, .6, .3, 1))));
  const s2 = lerp(1, .72 / .62, prog(u, 16, 14, EASE.sineInOut));
  const s3 = Math.exp(Math.log(4.8 / .72) * prog(u, 30, 24, bez(.55, 0, .85, .7)));
  const s = s1 * s2 * s3;
  const shade = 1 - prog(u, 16, 14, bez(.45, 0, .25, 1));
  const appear = prog(u, 0, 5);
  const ry = 12 * (1 - prog(u, 0, 22, bez(.3, 0, .2, 1))), rx = -6 * (1 - prog(u, 0, 22, bez(.3, 0, .2, 1)));
  // 窗里那一面：比窗慢（视差），最后正好 1:1 铺满
  const k = lerp(1.14, 1, prog(u, 16, 38, bez(.3, 0, .4, 1)));
  const cy = 540 + 30 * (1 - prog(u, 0, 30, EASE.sineInOut));
  if (s > 4.7) return <AbsoluteFill><FaceEl face={inside} /></AbsoluteFill>;
  return (
    <AbsoluteFill style={{overflow: 'hidden', perspective: '2000px', perspectiveOrigin: '960px 540px'}}>
      <FaceEl face={outside} />
      {/* 窗外那一面稍微暗一点（注意力收到窗上），只压一档 */}
      <AbsoluteFill style={{background: V.ink, opacity: .14 * appear * (1 - prog(u, 30, 20))}} />
      <div style={{...FULL, transformOrigin: `960px ${cy}px`, transform: `rotateY(${ry}deg) rotateX(${rx}deg)`, opacity: appear}}>
        <div style={{...FULL, clipPath: `path('${winPath(PW * s, PH * s, 960, cy)}')`}}>
          <div style={{...FULL, transform: `scale(${k})`}}><FaceEl face={inside} /></div>
        </div>
        <div style={{position: 'absolute', left: 960, top: cy, transform: `scale(${s})`, filter: INK_SHADOW(10, 20, .25)}}><PortholeFrame shade={shade} /></div>
      </div>
    </AbsoluteFill>
  );
};

// ───────────────────────────── 盖章 ─────────────────────────────
// 一枚圆形的验讫章悬在画面上 6 帧（淡、大一圈），4 帧砸下去（卡画面被震得往下一沉再弹回），
// 章面里面是下一面（印上去的是一扇窗），然后印面往外晕开（圆圈越扩越大、章边越来越细），盖满画面。
const Stamp: React.FC<{t: number; from: Face; to: Face}> = ({t, from, to}) => {
  const HOV = 6, SL = 4, HIT = HOV + SL;
  const hov = prog(t, 0, HOV, bez(.33, 1, .68, 1)), slam = prog(t, HOV, SL, EASE.inAccel);
  const r0 = 230, sc = t < HOV ? 1.25 : 1.25 - .25 * slam;
  const sink = t >= HIT ? spring(t - HIT, .012, 10, 4) : 0;
  const grow = Math.exp(Math.log(1240 / r0) * prog(t, HIT + 4, 26, bez(.55, 0, .8, .8)));
  const r = t < HIT ? r0 * sc : r0 * grow;
  const ink = t < HOV ? 0 : t < HIT ? slam : 1;
  const ringW = 22 / Math.sqrt(t < HIT ? 1 : grow);
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <div style={{...FULL, transform: `scale(${1 - sink})`}}><FaceEl face={from} /></div>
      {t >= HIT && (
        <div style={{...FULL, clipPath: `circle(${r - ringW}px at 960px 540px)`}}>
          <div style={{...FULL, transform: `scale(${1 + .06 * (1 - prog(t, HIT, 30, bez(.3, 0, .2, 1)))})`}}><FaceEl face={to} /></div>
        </div>
      )}
      <svg width={1920} height={1080} style={{...FULL, overflow: 'visible', opacity: t < HOV ? hov * .3 : t < HIT ? .3 + .7 * slam : 1 - prog(t, HIT + 18, 12)}}>
        <circle cx={960} cy={540} r={r} fill="none" stroke={V.deep} strokeWidth={ringW} />
        <circle cx={960} cy={540} r={Math.max(0, r - ringW * 2.2)} fill="none" stroke={V.deep} strokeWidth={ringW * .35} strokeDasharray={`${ringW * .9} ${ringW * .7}`} />
        {t < HIT && <circle cx={960} cy={540} r={r - ringW} fill={V.deep} opacity={.12 * ink} />}
        <g transform={`translate(960 ${540 - r + ringW * .5})`}><CloverPath cx={0} cy={0} s={ringW * 2.6} fill={V.cream} /></g>
      </svg>
    </AbsoluteFill>
  );
};

// ───────────────────────────── 照片显影（只转出） ─────────────────────────────
// 节目的最后一帧变成一张照片：镜头往后拉，画面缩成一张带奶白边的照片，在空中偏一下（rotateY ≤ 14°、rotateX ≈ -8°），
// 落到下一张卡旁边停住（弹簧过冲 ≤ 8%），停稳后极轻地呼吸（≤ 0.6°）。节目最后是黑场的，照片在飞的路上从黑显影成最后一张亮画面。
export type PhotoLand = {x: number; y: number; w: number; rot: number};
export const PHOTO_LAND: PhotoLand = {x: 1480, y: 330, w: 560, rot: -4};
const TapeStrip: React.FC<{w: number; h: number; x: number; y: number; pop: number}> = ({w, h, x, y, pop}) => {
  const n = 5, z = h / n;
  let d = `M0,0 L${w},0`;
  for (let k = 0; k < n; k++) d += ` L${w + (k % 2 ? 0 : -z * .5)},${(k + 1) * z}`;
  d += ` L0,${h}`;
  for (let k = n - 1; k >= 0; k--) d += ` L${k % 2 ? 0 : z * .5},${k * z}`;
  return (
    <svg width={w} height={h} style={{position: 'absolute', left: x - w / 2, top: y - h / 2, overflow: 'visible', transform: `rotate(-6deg) scale(${.85 + .15 * pop})`, opacity: Math.min(1, pop * 2)}}>
      <path d={d + ' Z'} fill={V.mid} opacity={.92} />
      <path d={`M${w * .08},${h * .3} L${w * .92},${h * .3}`} stroke={V.light} strokeWidth={h * .08} opacity={.7} />
    </svg>
  );
};
const Photo: React.FC<{t: number; last: string; lit: string; to: Face; land: PhotoLand; exitAt?: number; exitTo?: 'left' | 'right' | 'down'; tape?: boolean}> = ({t, last, lit, to, land, exitAt, exitTo = 'right', tape = true}) => {
  const e = prog(t, 2, 40, bez(.42, 0, .18, 1));
  const W = Math.exp(lerp(Math.log(1920), Math.log(land.w), e));
  const m = (1920 - W) / (1920 - land.w);                          // 按缩了多少来走位（像镜头往后拉）
  let cx = lerp(960, land.x, m), cy = lerp(540, land.y, m);
  const arc = Math.sin(Math.PI * e);
  let rz = land.rot * e + spring(t - 40, land.rot * .6, 16, 5);
  const ry = 14 * arc, rx = -8 * arc;
  const breathe = t > 54 ? .5 * Math.sin(((t - 54) / 150) * Math.PI * 2) : 0;
  if (exitAt !== undefined && t > exitAt) {
    const x = prog(t, exitAt, 22, EASE.inAccel);
    if (exitTo === 'down') cy += x * 900; else cx += (exitTo === 'left' ? -1 : 1) * x * 1600;
    rz += (exitTo === 'left' ? -1 : 1) * 10 * x;
  }
  const b = W * .05, H = W * 9 / 16;
  const dev = prog(t, 6, 30, EASE.sineInOut);
  const sheen = prog(t, 40, 18, EASE.sineInOut);
  return (
    <AbsoluteFill style={{overflow: 'hidden', perspective: '2000px', perspectiveOrigin: '960px 540px'}}>
      <FaceEl face={to} />
      <div style={{position: 'absolute', left: cx - W / 2 - b, top: cy - H / 2 - b, width: W + 2 * b, height: H + 2 * b,
        transform: `rotateY(${ry}deg) rotateX(${rx}deg) rotate(${rz + breathe}deg)`, filter: INK_SHADOW(8 + 18 * e, 12 + 18 * e, .3 * clamp01(e * 3))}}>
        <div style={{position: 'absolute', inset: 0, background: V.paper, borderRadius: W * .008}} />
        <div style={{position: 'absolute', left: b, top: b, width: W, height: H, overflow: 'hidden', background: '#000'}}>
          <Img src={last} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}} />
          <Img src={lit} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', opacity: dev}} />
          {/* 落定时一道斜光扫过相纸 */}
          {sheen > 0 && sheen < 1 && <div style={{position: 'absolute', inset: 0, background: `linear-gradient(118deg, transparent ${sheen * 140 - 30}%, rgba(247,252,232,.35) ${sheen * 140 - 15}%, transparent ${sheen * 140}%)`}} />}
        </div>
        {/* 落定那一下，上沿贴一截纸胶带（两头锯齿），把照片贴在卡旁边 */}
        {tape && t >= 38 && <TapeStrip w={W * .3} h={W * .075} x={(W + 2 * b) / 2} y={0} pop={prog(t, 38, 8, bez(.3, 1.6, .5, 1))} />}
      </div>
    </AbsoluteFill>
  );
};

// ───────────────────────────── 接口 ─────────────────────────────
/** 通用：t = 转场里的第几帧（0 – dur），from 是开头那一面、to 是结尾那一面 */
export const Trans: React.FC<{kind: Exclude<TransKind, 'photo'>; t: number; from: Face; to: Face; dir?: 1 | -1}> = ({kind, t, from, to, dir = 1}) => {
  const dur = TRANS_FRAMES[kind];
  // 第 0 帧正好是 from、最后一帧（dur − 1）正好是 to：转入的最后一帧就是节目第一帧，转出的第 0 帧就是节目最后一帧
  if (t <= 0) return <AbsoluteFill><FaceEl face={from} /></AbsoluteFill>;
  if (t >= dur - 1) return <AbsoluteFill><FaceEl face={to} /></AbsoluteFill>;
  if (kind === 'doors') return <Doors t={t} from={from} to={to} />;
  if (kind === 'tear') return <Tear t={t} from={from} to={to} />;
  if (kind === 'flap') return <Flap t={t} from={from} to={to} />;
  if (kind === 'porthole') return <Porthole t={t} from={from} to={to} dir={dir} dur={dur} />;
  return <Stamp t={t} from={from} to={to} />;
};

/** 转入：报幕卡（children）→ 节目第一帧。at = 转场从卡合成的第几帧开始；之前原样画卡，之后整张是节目第一帧 */
export const ProgIn: React.FC<{kind: InKind; prog?: string; src?: string; f: number; at: number; children: React.ReactNode}> = ({kind, prog: id, src, f, at, children}) => {
  const img = src ?? progFrame(id!, 'first');
  if (f < at) return <>{children}</>;
  return <Trans kind={kind} t={f - at} from={{node: children}} to={{img}} dir={1} />;
};

/** 转出：节目最后一帧 → 卡（children）。f = 卡合成的帧号（转场占最前 OUT_FRAMES[kind] 帧）。
 *  照片：落到 land（照片中心、宽、角度）停住，之后一直留在画面里呼吸；给 exitAt 就在那一帧往 exitTo 飞走 */
export const ProgOut: React.FC<{kind: OutKind; prog?: string; src?: string; lit?: string; f: number; children: React.ReactNode; land?: PhotoLand; exitAt?: number; exitTo?: 'left' | 'right' | 'down'; tape?: boolean; until?: number}> = ({kind, prog: id, src, lit, f, children, land = PHOTO_LAND, exitAt, exitTo, tape, until}) => {
  const last = src ?? progFrame(id!, 'last');
  if (kind === 'photo') {
    // until（第七轮 19）：照片落定的那一帧交给卡自己画（回形针夹在副券上、跟着副券走），这里不再画
    if (until !== undefined && f >= until) return <>{children}</>;
    if (exitAt !== undefined && f > exitAt + 24) return <>{children}</>;
    return <Photo t={f} last={last} lit={lit ?? (id ? progFrame(id, 'lastlit') : last)} to={{node: children}} land={land} exitAt={exitAt} exitTo={exitTo} tape={tape} />;
  }
  if (f >= TRANS_FRAMES[kind]) return <>{children}</>;
  return <Trans kind={kind} t={f} from={{img: last}} to={{node: children}} dir={-1} />;
};
