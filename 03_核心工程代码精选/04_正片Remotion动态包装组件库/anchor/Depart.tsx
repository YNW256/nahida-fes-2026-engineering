// 启程 A1-Depart（约 4.7 秒）：锚点解锁、传送；落到北京，天亮，新锚点解锁。规矩和交接见 04_视觉/视觉语言/v3/延伸/anchor/记录.md
//
// 接在《夙愿》MV 后面（硬切）。同一个须弥夜，景别比开场近一点；分层、光、唯一的暖色焦点见 scene.tsx 开头。
//   0–10      静一拍（主体动作前留一拍）。镜头极慢地往锚点靠。
//   10–94     解锁（Waypoint 的时间线）：卡扣一松上半身往下一顿 → 凹口亮 → 一道光沿着锚点往上爬，爬过的金边一节节亮起来
//             → 光爬到晶石，晶石点亮 → 上半身随弹簧浮起来，冲过一点再落稳（过冲 ≤ 8%）→ 凹口的三道光环从中心张开、越转越快再回到匀速
//             → 浮到顶那一下，一圈涟漪从凹口荡出去，四周的草和近景叶子按距离被推一下（冲击用涟漪）。
//   94–128    激活：上半身上下漂，光晕跟着漂一起呼吸。夜里它是画面里最亮、唯一暖的东西。
//   128–174   传送：蓄力（往下一沉、光环收紧、光聚到晶石）→ 140 放出光柱冲上天，光点顺着往上冲，草再被推一次
//             → 150 起整屏转白，174 盖满。
//   174       在白里硬切到北京。须弥是夜里走的，到北京是黎明。
//   174–190   白光从两边往中间收，收成一道光柱，正好落在护城河边这座锚点的凹口上，一圈涟漪荡开。
//   190–255   第二次解锁，同一套动作放快 1.3 倍（同类镜头 1.5 秒内到位）；光柱随即变细消失。
//   174–282   黎明（BeijingBg 奶白底，night .55 → .14）：太阳从鼓楼后面一路往上升，天亮成背景库北京章的「晨」
//             （奶白底、night .14），星星和月亮退掉，鼓楼拱门的灯调暗；锚点也从夜版慢慢变成白天版。
//             到 262 天亮完，和北京站名卡（北京地铁站牌，屏与导视；背景库 beijing 机位 0）是同一片天。
//   全程      镜头往右极慢地漂（往前 = 往右），各层按远近视差。
//   282       停在拍子上，硬切北京站名卡。
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {EASE, V, kf, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import type {WpPose} from './scene';
import {NEAR} from './Open';
import {
  CastShadow, Ember, LightPool, PAD_Y, pulseK, SumeruNear, SumeruNearArt, SumeruNearLib, SumeruStage, TELEPORT_CUT, UNLOCK_FRAMES, WARM, windOf,
  WP_DAY, WP_NIGHT, WaypointBody, mixPal, mixc, withEmber, wpPose,
} from './scene';
import {BJ_DAY, BJ_NIGHT, BJ_WINDOWS, BeijingBg} from '../svg/BeijingBg';
import {Sun as SunStd, SUN_STD} from '../bg/Sun';

export const T_UNLOCK = 10, T_TELE = 128, T_BJ = T_TELE + TELEPORT_CUT, T_HIT = T_BJ + 16, BJ_SPEED = 1.3;
export const DEPART_FRAMES = 282;
/** 天亮的进度：光柱落地后 6 帧开始，66 帧亮到白天 */
const DAWN0 = T_HIT + 6, DAWN = 66;
const dayOf = (f: number) => prog(f, DAWN0, DAWN, EASE.sineInOut);

/** 冲击推开的草：从 at 起，离锚点 d 像素的草晚 d/18 帧被推，往外倒、阻尼回来 */
const shove = (f: number, at: number, x: number, cx: number, amp: number) => {
  const d = Math.abs(x - cx), t = f - at - d / 18;
  if (t <= 0) return 0;
  return Math.sign(x - cx) * amp * Math.exp(-t / 22) * Math.sin(Math.min(Math.PI / 2, t / 5) + Math.max(0, t - 8) / 9) * Math.max(.2, 1 - d / 1400);
};

// ───────── 须弥（夜） ─────────
/** 和开场同一片景，景别近一点：锚点在正中（开场停在 1060，这里整片往左挪 100） */
const SX = 960, SY = 960, SS = 1.0, S_CAM = 100;
/** 蓄力（检查点 1 审查：浮稳以后到放光柱之间 1.1 秒什么都没发生）：84 帧起一路加，到 140 放光柱时满。
 *  光环越转越快、光晕变大、上半身往上提一点、地上的亮面变亮变大、草开始颤 */
const T_CHARGE = 84;
const chargeOf = (f: number) => Math.pow(Math.max(0, Math.min(1, (f - T_CHARGE) / (T_TELE + 12 - T_CHARGE))), 2);
const charged = (f: number, p: WpPose): WpPose => {
  const b = chargeOf(f);
  if (b <= 0) return p;
  let extra = 0;
  for (let k = T_CHARGE; k < Math.min(f, T_TELE + 12); k++) extra += .16 * chargeOf(k);
  // 光点的时间也加快（第三轮审查：浮稳以后 84–132 帧差值只有 0.15–0.23）：光点越飘越快、上半身提得更明显
  let extraT = 0;
  for (let k = T_CHARGE; k < Math.min(f, T_TELE + 12); k++) extraT += 1.6 * chargeOf(k);
  return {...p, glow: p.glow * (1 + .5 * b), spin: p.spin + extra, time: p.time + extraT, lift: p.lift + .05 * b * (1 - prog(f, T_TELE, 12)), ringK: p.ringK * (1 + .16 * b)};
};
const Sumeru: React.FC<{f: number}> = ({f}) => {
  const pose = charged(f, withEmber(wpPose(f, {unlockAt: T_UNLOCK, teleportAt: T_TELE, seed: 3})));
  const b = chargeOf(f) * (1 - prog(f, T_TELE + 12, 10));
  // 镜头：比开场近一档，极慢地往锚点靠，传送时不动
  // 第 0 帧起就在极慢地推（第三轮审查：硬切进来以后约 0.5 秒几乎不动）：线性，硬切进来本来就在动
  // 推 10%，同时往右漂 60（往前 = 往右），两段一起让 0–30、84–132 不再像停着（第三轮审查量到 0.05–0.26）
  const k = 1.06 + .1 * prog(f, 0, T_TELE);
  const drift = 60 * prog(f, 0, T_TELE);
  const ox = SX, oy = SY - 380;
  const at = (D: number): React.CSSProperties => {
    const kk = D === 1 ? k : 1 + (k - 1) / D;
    return {position: 'absolute', inset: 0, transformOrigin: `${ox}px ${oy}px`, transform: `translateX(${-drift / D}px) scale(${kk})`};
  };
  // 解锁浮到顶的时刻（涟漪）、放出光柱的时刻：草按离锚点的远近被推一下
  const tRip = T_UNLOCK + 49, tBeam = T_TELE + 12;
  const push = (x: number, amp1: number, amp2: number) => shove(f, tRip, x, SX, amp1) + shove(f, tBeam, x, SX, amp2);
  return (
    <AbsoluteFill>
      <SumeruStage f={f} cam={S_CAM} at={at} id="a1" wx={SX} wy={SY} ws={SS} pose={pose} pal={WP_NIGHT} ember={1 - pose.gem}
        shadowK={1 - .4 * Math.max(0, pose.lift)} tuftExtra={(x) => push(x, 22, 34) + 3.2 * b * Math.sin(f * 1.3 + x * .05)}
        charge={b} pulse={f >= tBeam ? (f - tBeam) / 30 : (f - tRip) / 40}
        near={NEAR === 'art'
          ? <SumeruNearArt f={f} x={-150} sway={(ff, i) => windOf(ff + 120, i * 1900) * (i ? .45 : .2) - push(i ? 1920 : 0, .1, .16) * (i ? -1 : 1)} id="a1-near" />
          : NEAR === 'lib' ? <SumeruNearLib f={f + 600} />
          : <SumeruNear f={f} sway={(ff, c) => windOf(ff + 120, c * 1900) * .3 - push(c ? 1920 : 0, .12, .18) * (c ? -1 : 1)} id="a1" />} />
    </AbsoluteFill>
  );
};

// ───────── 北京（黎明 → 白天） ─────────
/** 落地那一镜：锚点站在石板地上，鼓楼在左，祈年殿在右，西山在后面 */
const BX = 890, BY = 1000, BS = 1.0, CAM_END = 70;
/** 北京长卷从哪里起看（和北京站名卡同物接）：鼓楼停在画面左边，和站名卡第 0 帧的鼓楼同一侧同一位置。
 *  锚点站在鼓楼和祈年殿之间，冠整个衬在天上（第三轮审查：原来冠压在祈年殿屋檐上，两块绿粘成一团） */
const BJ_VIEW = 1090;
/** 远景整体放大 1.15、以 (27, 1209) 为原点：鼓楼在最后一帧的框正好是北京站名卡第 0 帧的框
 *  （屏与导视给的数：x 35、y 320、宽 623、高 460，城台底边在 y 780）。BeijingBg 里鼓楼原大 542×400、底边 836 */
const CITY_FIT: React.CSSProperties = {position: 'absolute', inset: 0, transformOrigin: '27px 1209px', transform: 'scale(1.15)'};   // 第三轮：鼓楼再往左 125（x≈305），和屏与导视的站名卡第 0 帧对齐；锚点站到鼓楼和祈年殿之间，冠整个衬在天上
/** 只亮鼓楼城台三个拱门（小而集中，不抢锚点的暖），天亮时调暗到背景库北京章晨光里的那一档 */
const lightsOf = (d: number) => BJ_WINDOWS.map((w) => (w.id.startsWith('gla') ? .8 - .55 * d : 0));
/** 落地时的夜色 → 天亮后停在背景库北京章的「晨」（奶白底，night .14），接北京站名卡同一片天 */
const BJ_NIGHT0 = .55, BJ_DAWN = .14;
/** 太阳：全片统一的 bg/Sun.tsx（transit），最后停在标准位置 SUN_STD (1800, 120)、半径 80 = 北京站名卡第 0 帧的太阳，切过去不跳。
 *  暖黄日盘 + 软光晕，白天这一镜唯一的暖。从祈年殿后面匀速升起来；刚出来时偏白（pale），天亮后回到暖黄。
 *  Sun 自己的规矩：放不下（离画面边不足 40 px）就不画，所以升起来那段在地平线以下时不出现，不会被裁 */
const SUN = SUN_STD;
const Sun: React.FC<{f: number; d: number}> = ({f, d}) => (
  <SunStd f={f} x={SUN.x} y={kf(f, [T_BJ, DEPART_FRAMES], [700, SUN.y])} r={SUN.r} pale={1 - d} opacity={.3 + .7 * d} />
);
/** 锚点脚下：护城河这一侧的石板地，顶边一道河沿；铺地的缝往远处收 */
const PLAZA_Y = 918;
const Plaza: React.FC<{x: number; d: number}> = ({x, d}) => {
  // 石板地比天低两档（检查点 2：原来整片发白，锚点脚下的亮面显不出来）
  const face = mixc(mixc(V.ink, V.deep, .55), mixc(V.shadow, V.g, .32), d);
  const top = mixc(mixc(V.ink, V.deep, .8), V.light, d);
  const seam = mixc(V.ink, mixc(V.g, V.deep, .25), d);
  const vx = BX + x;
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      <rect x={-400} y={PLAZA_Y} width={2800} height={400} fill={face} />
      <rect x={-400} y={PLAZA_Y} width={2800} height={12} fill={top} />
      <g stroke={seam} strokeWidth={2.5} opacity={.55} fill="none">
        <path d={`M-400,${PLAZA_Y + 64} H2400 M-400,${PLAZA_Y + 150} H2400`} />
        {[-5, -3, -1.6, -.6, .6, 1.6, 3, 5].map((k) => <path key={k} d={`M${vx + k * 70},${PLAZA_Y + 12} L${vx + k * 420},1100`} />)}
      </g>
    </svg>
  );
};
/** 汉白玉栏杆一角：一道扶手板斜着从右下画外伸进来，三根望柱（柱头圆），扶手上沿一道受光亮边。平涂 */
const Balustrade: React.FC<{x: number; d: number}> = ({x, d}) => {
  const body = mixc(mixc(V.ink, V.deep, .4), mixc(V.g, V.deep, .12), d), lit = mixc(mixc(V.ink, V.deep, .8), V.light, d), panel = mixc(V.ink, mixc(V.g, V.deep, .35), d);
  const rail = (t: number, k: number) => [1590 + t * 470, 1004 - t * 78 + k];   // t 0→1 沿着扶手；k 往下的厚度（起点离底座右沿留 ≥ 80 px，不擦边）
  const [ax, ay] = rail(0, 0), [bx, by] = rail(1, 0), [cx2, cy2] = rail(1, 92), [dx2, dy2] = rail(0, 92);
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      <g transform={`translate(${x} 0)`}>
        <path d={`M${ax},${ay} L${bx},${by} L${cx2},${cy2 + 200} L${dx2},${dy2 + 200} Z`} fill={body} />
        {[.12, .5, .88].map((t) => { const [px, py] = rail(t, 18), [qx, qy] = rail(t + .22, 18); return t < .8 && <path key={t} d={`M${px + 30},${py} L${qx - 30},${qy} L${qx - 30},${qy + 52} L${px + 30},${py + 52} Z`} fill={panel} />; })}
        <path d={`M${ax},${ay} L${bx},${by}`} stroke={lit} strokeWidth={6} strokeLinecap="round" />
        {[0, .44, .88].map((t) => {
          const [px, py] = rail(t, 0);
          return (
            <g key={t}>
              <rect x={px - 17} y={py - 46} width={34} height={240} fill={body} />
              <rect x={px - 17} y={py - 46} width={8} height={240} fill={lit} opacity={.55} transform={`translate(26 0)`} />
              <circle cx={px} cy={py - 56} r={20} fill={body} />
              {/* 柱头受光的一道弧：画在圆里面（半径 14，4K 自查：原来半径 20 的弧一半落在柱头外面） */}
              <path d={`M${px + 1},${py - 70} A14,14 0 0 1 ${px + 14},${py - 57}`} fill="none" stroke={lit} strokeWidth={4.5} strokeLinecap="round" />
            </g>
          );
        })}
      </g>
    </svg>
  );
};
const Beijing: React.FC<{f: number}> = ({f}) => {
  const d = dayOf(f);
  const pose = withEmber(wpPose(f, {unlockAt: T_HIT, hitAt: T_HIT, speed: BJ_SPEED, seed: 7}));
  const cam = CAM_END * prog(f, T_BJ, DEPART_FRAMES - T_BJ);   // 镜头匀速往右漂
  const night = BJ_NIGHT0 + (BJ_DAWN - BJ_NIGHT0) * d;
  const bg = (layers: React.ComponentProps<typeof BeijingBg>['layers'], key: string) => (
    <div key={key} style={{position: 'absolute', inset: 0}}>
      {/* 天只画到长卷左边 -200，整卷右挪以后天从 0 起单独取 */}
      <BeijingBg layers={layers} night={night} day="cream" lights={lightsOf(d)} f={f} view={[key === 'sky' ? 0 : BJ_VIEW, 1920]} id={`a1-bj-${key}`}
        shift={{far: -cam * .2, cbd: -cam * .3, city: -cam * .5, mid: -cam * .7, near: BJ_VIEW - 60 - cam * 1.2}} />
    </div>
  );
  return (
    <AbsoluteFill>
      {bg(['sky'], 'sky')}
      {/* 晨光：和北京站名卡同一个画法——太阳那边一团白光（径向，r 1300，以太阳为中心），只亮天（画在城后面） */}
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <defs>
          <radialGradient id="a1-morning" cx={SUN.x} cy={SUN.y} r={1300} gradientUnits="userSpaceOnUse">
            <stop offset={0} stopColor="#ffffff" stopOpacity={.9} /><stop offset={1} stopColor="#ffffff" stopOpacity={0} />
          </radialGradient>
        </defs>
        <rect width={1920} height={1080} fill="url(#a1-morning)" opacity={d} />
      </svg>
      <Sun f={f} d={d} />
      <div style={CITY_FIT}>
        {bg(['far', 'cbd'], 'far')}
        {bg(['city', 'water', 'lights'], 'city')}
      </div>
      {/* 对比预算：城的屋顶比锚点的身子还深，蒙一层平的天色把远处压浅一档（平涂，不是雾；和背景库北京章的 haze 同一个意思） */}
      {/* 城压浅（鼓楼 L≈185，和站名卡第 0 帧的鼓楼同一个亮度；祈年殿退远一档），锚点和前景是画面里最实的 */}
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <defs>
          {/* 只压城那一段（祈年殿宝顶 y≈187 以下），不盖到天上的太阳（日盘下沿 200 在右上角，压的是城不是天） */}
          <linearGradient id="a1-haze" x1="0" x2="0" y1="0" y2="1">
            <stop offset=".12" stopColor={mixc(BJ_NIGHT.skyLow, BJ_DAY.skyLow, d)} stopOpacity={0} />
            <stop offset=".22" stopColor={mixc(BJ_NIGHT.skyLow, BJ_DAY.skyLow, d)} stopOpacity={1} />
          </linearGradient>
        </defs>
        <rect width={1920} height={1080} fill="url(#a1-haze)" opacity={.08 + .42 * d} />
      </svg>
      <Plaza x={-cam} d={d} />
      {/* 前面的亮面：锚点脚下一片被晨光照亮的石板，往光来的右边偏 */}
      <LightPool x={BX - cam} y={BY - 40} rx={660 * (1 + .3 * pulseK((f - T_HIT) / 34))} ry={128 * (1 + .3 * pulseK((f - T_HIT) / 34))} dx={130} id="a1-bj" color={mixc(V.cream, WARM, .18)}
        o={Math.min(1, .95 * d + .8 * pulseK((f - T_HIT) / 34))} />
      {/* 光低，影子拉长，平平地往左投 */}
      <CastShadow x={BX - cam} y={BY} s={BS} id="a1-bj-shadow" k={.45 + .75 * d} len={1 + 1.5 * d} />
      <WaypointBody pose={pose} x={BX - cam} y={BY} s={BS} pal={mixPal(WP_NIGHT, WP_DAY, d)} id="a1-bj-wp" />
      <Ember x={BX - cam} y={BY} s={BS} lift={pose.lift} k={1 - pose.gem} id="a1-bj" />
      {/* 近景：左上的柳条（BeijingBg 自己的）；右下一角汉白玉栏杆（第二轮审查），从画面右下边伸进来，比石板地深一档 */}
      {bg(['near'], 'near')}
      <Balustrade x={-(cam - CAM_END) * 1.2} d={d} />
    </AbsoluteFill>
  );
};

export const Depart: React.FC = () => {
  const f = useCurrentFrame();
  const inBj = f >= T_BJ;
  // 须弥这边：传送的白
  // 须弥这边：白从光柱往外胀开（径向，边缘渐隐），172 帧盖满整屏，174 在白里切到北京
  const grow = inBj ? 0 : prog(f, T_TELE + 18, 26, bez(.55, 0, .9, .7));
  // 北京这边：白光往中间收成光柱，落在新锚点凹口上，然后变细消失
  const cx = BX - CAM_END * prog(f, T_BJ, DEPART_FRAMES - T_BJ);
  // 落地：白从光柱往外泛开的一大团径向光，一路收拢到光柱上（边缘渐隐，不是矩形）；光柱芯落地以后 18 帧变细消失
  // 收拢起步慢一点（满屏白之后头一帧不能一下收掉一大截：逐帧差值查过 174→175）
  const e = prog(f, T_BJ, T_HIT - T_BJ, bez(.45, 0, .2, 1));
  const w = inBj ? kf(f, [T_BJ, T_HIT, T_HIT + 18], [60, 34, 0], [EASE.linear, EASE.inAccel]) : 0;
  const bloomK = inBj ? 1 - prog(f, T_HIT, 22, EASE.sineInOut) : 0;
  const padY = BY + PAD_Y * BS;
  return (
    <AbsoluteFill style={{background: V.deep, overflow: 'hidden'}}>
      {inBj ? <Beijing f={f} /> : <Sumeru f={f} />}
      {grow > 0 && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
          <defs>
            <radialGradient id="a1-out">
              <stop offset="0" stopColor={V.cream} stopOpacity={1} />
              <stop offset=".5" stopColor={V.cream} stopOpacity={1} />
              <stop offset="1" stopColor={V.cream} stopOpacity={0} />
            </radialGradient>
          </defs>
          <ellipse cx={SX} cy={430} rx={90 + 2700 * grow} ry={420 + 1600 * grow} fill="url(#a1-out)" opacity={Math.min(1, grow * 3)} />
        </svg>
      )}
      {inBj && (bloomK > 0 || w > .5) && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
          <defs>
            <radialGradient id="a1-bloom">
              <stop offset="0" stopColor={V.cream} stopOpacity={1} />
              <stop offset=".5" stopColor={V.cream} stopOpacity={1 - .25 * e} />
              <stop offset="1" stopColor={V.cream} stopOpacity={0} />
            </radialGradient>
            <linearGradient id="a1-core" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" stopColor={V.cream} stopOpacity={0} />
              <stop offset=".3" stopColor={V.cream} stopOpacity={1} />
              <stop offset=".7" stopColor={V.cream} stopOpacity={1} />
              <stop offset="1" stopColor={V.cream} stopOpacity={0} />
            </linearGradient>
          </defs>
          {bloomK > 0 && <ellipse cx={cx} cy={padY * .5} rx={2700 * (1 - e) + 150 * e} ry={1900 * (1 - e) + 700 * e} fill="url(#a1-bloom)" opacity={bloomK * (1 - .45 * e)} />}
          {w > .5 && <rect x={cx - w * 1.6} y={-10} width={w * 3.2} height={padY + 10} fill="url(#a1-core)" />}
        </svg>
      )}
    </AbsoluteFill>
  );
};

/** 检查用：解锁到底花了多少帧 */
export const DEPART_NOTE = {unlock: UNLOCK_FRAMES, bjUnlock: Math.ceil(UNLOCK_FRAMES / BJ_SPEED)};
