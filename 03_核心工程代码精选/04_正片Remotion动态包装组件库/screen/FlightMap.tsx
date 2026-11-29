// 屏与导视 · 第二轮第 3 项：机上航线图（座椅屏的 moving map）。参考出处和取舍见 04_视觉/视觉语言/v3/延伸/屏/记录.md
//
// 版式照机上娱乐系统的航线图（Collins / Rockwell Collins 的 Airshow 一类）：
//   地图上一架飞机沿大圆弧慢慢走，飞过的一段实线、没飞的一段虚线；旁边一栏飞行数据：
//   距目的地、剩余时间、预计到达、高度、地速；地图时远时近地换比例。
// 两段：去程 须弥 → 重庆（开场），回程 黄山 → 须弥（回须弥）。
// 地图：右边是地球（城市位置和铁路网那张图同一套），左边是提瓦特；中间一条虚线像国际日期变更线，标着两边的名字。
// 动法：飞机匀速走；距离每帧连续往下数，剩余时间按分钟跳，地速隔一阵变一两公里；镜头先远景看全程，再推近跟着飞机。
//
// 第二轮第 4 项的天气地图也画在这张图上（mode = 'weather'），所以「天气地图 → 航线图」可以一个镜头接过去（mode = 'opening'）：
//   天气地图只看地球：五座城的天气牌，镜头按西南 → 华北 → 华东 → 全国走一圈（央视天气预报那样一片一片地看）；
//   然后镜头往左拉远，提瓦特从左边浮出来，天气牌收起，数据栏滑进来，飞机从须弥城起飞。
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Cap, EASE, Plane, Txt, V, prog} from '../../travel/kit';
import {Clouds, WeatherLayer} from './Weather';
import {CELL, CITIES, Pt, add, mul, sub} from './RailNet';

type Leg = 'out' | 'home';
const TEYVAT: Record<string, Pt> = {须弥城: [-14, 17], 蒙德: [-12, 6], 璃月: [-7, 11], 枫丹: [-21, 10], 纳塔: [-11, 23]};
const LEGS = {
  out: {no: 'NHD01', from: ['须弥', 'SMR'], to: ['重庆', 'CKG'], p: [[-14, 17], [-3, 5], [8, 16]] as [Pt, Pt, Pt], km: 4820, arr: '19:03'},
  home: {no: 'NHD06', from: ['黄山', 'TXN'], to: ['须弥', 'SMR'], p: [[18, 16], [2, 1], [-14, 17]] as [Pt, Pt, Pt], km: 6930, arr: '20:36'},
};
// 陆地：每座城市垫一个大圆，近处两城之间再垫一个，叠起来就是一块圆润的陆地（先垫一圈浅描边，再垫填色）
const landPts = (ps: Pt[], r: number, link: number) => {
  const out: {p: Pt; r: number}[] = ps.map((p) => ({p, r}));
  ps.forEach((a, i) => ps.forEach((b, j) => { if (j > i && Math.hypot(a[0] - b[0], a[1] - b[1]) < link) out.push({p: mul(add(a, b), .5), r: r * .9}); }));
  return out;
};
const LAND_EARTH = landPts(Object.values(CITIES).map((c) => c.p), 2.3, 5.2);
const LAND_TEYVAT = landPts([...Object.values(TEYVAT), [-17, 14], [-9, 15], [-15, 9], [-13, 20], [-6, 7], [-18, 6], [-12, 12], [-9, 9], [-15, 13]], 2.6, 6.5);
const qb = ([a, c, b]: [Pt, Pt, Pt], t: number): Pt => add(add(mul(a, (1 - t) ** 2), mul(c, 2 * t * (1 - t))), mul(b, t * t));
const qd = ([a, c, b]: [Pt, Pt, Pt], t: number): Pt => add(mul(sub(c, a), 2 * (1 - t)), mul(sub(b, c), 2 * t));
const W2 = (p: Pt): Pt => mul(p, CELL);

export const FLIGHT_FRAMES = 480;
const T_A = .1, T_B = .86;                 // 这段小样里飞机从全程的 10% 走到 86%
const ZOOM: [number, number] = [190, 270];  // 远景 → 推近跟拍

const fmt = (n: number) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');

type Mode = 'flight' | 'weather' | 'opening';
type Cam = {s: number; c: Pt};
const lerpCam = (a: Cam, b: Cam, t: number): Cam => ({s: a.s + (b.s - a.s) * t, c: add(a.c, mul(sub(b.c, a.c), t))});
const VX = 640, VY = 560;                   // 航线图的地图视口中心（右边留给数据栏）

/** 航线图的镜头：远景框住整段航线，推近后对准飞机（略往前看）；lf = 航线段内的帧 */
const flightCam = (P: [Pt, Pt, Pt], t: number, lf: number, zoom: [number, number]): Cam => {
  const plane = qb(P, t), d = qd(P, t);
  const xs = [P[0][0], P[2][0], plane[0]], ys = [P[0][1], P[2][1], P[1][1] * .6 + P[0][1] * .4];
  const wideC: Pt = [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2 + 40];
  const wideS = Math.min(1180 / (Math.max(...xs) - Math.min(...xs) + 240), .9);
  const ahead = add(plane, mul(d, 60 / Math.hypot(d[0], d[1])));
  const z = prog(lf, zoom[0], zoom[1] - zoom[0], EASE.sineInOut);
  // 镜头对准的世界点放在 (VX, VY)；换算成「放在屏幕中心」的等效中心，方便和天气地图的镜头插值
  const s = wideS + (1.25 - wideS) * z, c = add(wideC, mul(sub(ahead, wideC), z));
  return {s, c: add(c, [(960 - VX) / s, 0])};
};

// 天气地图的镜头（格坐标、缩放）：全国 → 西南 → 华北 → 华东 → 全国，每段 60 帧推过去、停 40–50 帧
export const WEATHER_FRAMES = 440;
const WK: [number, Cam][] = [
  [0, {s: .72, c: [12.5, 13.6]}], [40, {s: .72, c: [12.5, 13.6]}],
  [100, {s: 1.05, c: [7.6, 15.6]}], [150, {s: 1.05, c: [7.6, 15.6]}],
  [210, {s: 1.05, c: [13.6, 7]}], [250, {s: 1.05, c: [13.6, 7]}],
  [310, {s: 1.05, c: [19.6, 15.6]}], [350, {s: 1.05, c: [19.6, 15.6]}],
  [410, {s: .72, c: [12.5, 13.6]}],
];
const weatherCam = (f: number): Cam => {
  let k = 0;
  while (k < WK.length - 1 && f > WK[k + 1][0]) k++;
  if (k >= WK.length - 1) return {s: WK[k][1].s, c: mul(WK[k][1].c, CELL)};
  const [fa, a] = WK[k], [fb, b] = WK[k + 1];
  const m = lerpCam(a, b, EASE.sineInOut(Math.max(0, Math.min(1, (f - fa) / (fb - fa)))));
  return {s: m.s, c: mul(m.c, CELL)};
};

// 开场：天气地图到 410 帧，410–480 拉远换成航线图，480 帧飞机起飞
export const OPENING_FRAMES = 900;
const TW = 410, TX = 480, OPEN_T = .8;
/** 起飞：前 25% 匀加速，之后匀速（x = 0–1 → 0–1） */
const takeoff = (x: number) => { const a = .25, y = x < a ? x * x / (2 * a) : x - a / 2; return y / (1 - a / 2); };

// 打磨版（10-23 晚）：航线图不画陆地（只有一圈城市点围出来的团块，会被当成残缺的中国地图），只留经纬格、城市点和云；
//   飞机从起飞走到快落地（全程 2%–98%），首尾 8% 匀加速 / 匀减速，中间匀速。
const SOFT = .08;
const cruise = (x: number, a = SOFT) => { const v = 1 / (1 - a); return x < a ? v * x * x / (2 * a) : x > 1 - a ? 1 - v * (1 - x) ** 2 / (2 * a) : v * (x - a / 2); };
const SKY: [number, number, number, number][] = [[-20, 8, 4, 1.4], [-12, 20, 4.6, 1.6], [-6, 4, 3.6, 1.2], [1, 14, 4.2, 1.5], [7, 22, 4.8, 1.7], [12, 5, 3.8, 1.3], [17, 18, 4.4, 1.5], [22, 10, 3.6, 1.3], [-16, 26, 4, 1.4], [26, 24, 4, 1.4]];

// dur：整段多少帧（第三阶段加的短版用 240）。起飞、落地两头的加减速帧数不变（38 帧），只压中间的巡航；远景推近跟拍的时刻按比例提前
export type FlightProps = {leg: Leg; still?: number; mode?: Mode; land?: boolean; clouds?: boolean; t0?: number; t1?: number; dur?: number};
export const FlightMap: React.FC<FlightProps> = ({leg, still, mode = 'flight', land = mode !== 'flight', clouds = mode === 'flight' && !land, t0, t1, dur = FLIGHT_FRAMES}) => {
  const f0 = useCurrentFrame();
  const f = still ?? f0;
  const L = LEGS[leg];
  const P = L.p.map(W2) as [Pt, Pt, Pt];
  // 航线进度和航线段内的帧
  const lf = mode === 'opening' ? f - TX : f;
  const t = mode === 'flight' ? (t0 ?? T_A) + ((t1 ?? T_B) - (t0 ?? T_A)) * (t0 !== undefined ? cruise(f / (dur - 1), Math.min(.3, SOFT * FLIGHT_FRAMES / dur)) : f / (dur - 1))
    : mode === 'opening' ? OPEN_T * takeoff(Math.max(0, Math.min(1, lf / (OPENING_FRAMES - TX)))) : 0;
  const plane = qb(P, t), d = qd(P, t), rot = Math.atan2(d[1], d[0]) * 180 / Math.PI;
  // 镜头
  const fz: [number, number] = mode === 'opening' ? [170, 250] : [ZOOM[0] * dur / FLIGHT_FRAMES, ZOOM[1] * dur / FLIGHT_FRAMES];
  const cam = mode === 'flight' ? flightCam(P, t, lf, fz)
    : mode === 'weather' ? weatherCam(f)
    : f < TW ? weatherCam(f) : f < TX ? lerpCam(weatherCam(TW), flightCam(P, 0, 0, fz), EASE.sineInOut((f - TW) / (TX - TW))) : flightCam(P, t, lf, fz);
  const s = cam.s, tx = 960 - cam.c[0] * s, ty = 560 - cam.c[1] * s;
  // 各层的显隐：tv = 提瓦特和分界线，wx = 天气层，rt = 航线、飞机、数据栏
  const tv = mode === 'flight' ? 1 : mode === 'weather' ? 0 : prog(f, TW + 6, 56, EASE.sineInOut);
  const wx = mode === 'flight' ? 0 : mode === 'weather' ? 1 : 1 - prog(f, TW, 28, EASE.sineInOut);
  const rt = mode === 'flight' ? 1 : mode === 'weather' ? 0 : prog(f, TX - 30, 30, EASE.sineInOut);
  const panel = mode === 'flight' ? 1 : mode === 'weather' ? 0 : prog(f, TW + 30, 40, EASE.outExpo);
  const stopLab = mode === 'flight' ? 1 : mode === 'weather' ? 0 : prog(f, TW + 10, 30);
  // 航线：飞过的实线 + 没飞的点
  const N = 160, pts = Array.from({length: N + 1}, (_, i) => qb(P, i / N));
  const done = pts.filter((_, i) => i / N <= t);
  const flown = 'M' + [...done, plane].map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' L');
  const rest = pts.filter((_, i) => i / N > t && i % 3 === 0);
  // 数据
  const km = L.km * (1 - t);
  const min = Math.ceil(L.km * (1 - t) / 864 * 60);
  const gs = 864 + [0, 2, -1, 3, 1, -2, 0, 4][Math.floor(f / 50) % 8];
  const destP = P[2];
  const breathe = 1 + .12 * Math.sin(f / 9);
  const cities = Object.entries(CITIES);
  const ends = mode === 'flight' ? [L.from[0], L.to[0]].map((n) => (n === '须弥' ? '须弥城' : n)) : [];
  const gooL = (land: {p: Pt; r: number}[], fill: string, grow: number, id: string) => (
    <g fill={fill} filter={`url(#${id})`}>{land.map((q, i) => <circle key={i} cx={q.p[0] * CELL} cy={q.p[1] * CELL} r={q.r * CELL + grow} />)}</g>
  );
  return (
    <AbsoluteFill style={{background: land ? V.cream : V.light, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 0, top: 0, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${s})`}}>
        {/* 不画陆地时整张图是浅绿底（像从高空往下看），白云慢慢往东飘 */}
        {clouds && <Clouds f={f} list={SKY} id={`sky-${leg}`} opacity={.8} />}
        <svg width={10} height={10} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          {/* 陆地：一堆圆先模糊再按透明度一刀切（metaball），边缘就圆滑了；外面再垫一圈稍大的当海岸线 */}
          <defs>
            <filter id={`goo-${leg}-${mode}`} x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur in="SourceGraphic" stdDeviation={44} result="b" />
              <feColorMatrix in="b" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 40 -18" />
            </filter>
          </defs>
          {land && <>
            {gooL(LAND_EARTH, V.mid, 6 / s, `goo-${leg}-${mode}`)}
            {gooL(LAND_EARTH, V.light, 0, `goo-${leg}-${mode}`)}
            <g opacity={tv}>
              {gooL(LAND_TEYVAT, V.mid, 6 / s, `goo-${leg}-${mode}`)}
              {gooL(LAND_TEYVAT, V.light, 0, `goo-${leg}-${mode}`)}
            </g>
          </>}
          {/* 经纬网 */}
          <g stroke={V.mid} strokeWidth={3 / s} opacity={.4}>
            {Array.from({length: 20}, (_, i) => -27 + i * 3).map((x) => <line key={'x' + x} x1={x * CELL} y1={-12 * CELL} x2={x * CELL} y2={36 * CELL} />)}
            {Array.from({length: 16}, (_, i) => -12 + i * 3).map((y) => <line key={'y' + y} x1={-30 * CELL} y1={y * CELL} x2={30 * CELL} y2={y * CELL} />)}
          </g>
          {/* 提瓦特 | 地球 的分界：像日期变更线一样的虚线 */}
          <line x1={-2 * CELL} y1={-12 * CELL} x2={-2 * CELL} y2={36 * CELL} stroke={V.mid} strokeWidth={5 / s} strokeDasharray={`${18 / s} ${14 / s}`} opacity={tv} />
          {/* 航线 */}
          <g opacity={rt}>
            <path d={flown} fill="none" stroke={V.g} strokeWidth={8 / s} strokeLinecap="round" strokeLinejoin="round" />
            {rest.map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={4.5 / s} fill={V.g} />)}
          </g>
          {/* 城市点 */}
          {cities.map(([n, cc]) => <circle key={n} cx={cc.p[0] * CELL} cy={cc.p[1] * CELL} r={(cc.stop ? 9 : 6) / s} fill={cc.stop ? V.g : V.shadow} />)}
          {Object.entries(TEYVAT).map(([n, p]) => <circle key={n} cx={p[0] * CELL} cy={p[1] * CELL} r={(n === '须弥城' ? 9 : 6) / s} fill={n === '须弥城' ? V.g : V.shadow} opacity={tv} />)}
          {/* 目的地：主绿圆点一呼一吸 */}
          <g opacity={rt}>
            <circle cx={destP[0]} cy={destP[1]} r={18 * breathe / s} fill={V.light} />
            <circle cx={destP[0]} cy={destP[1]} r={10 / s} fill={V.g} />
          </g>
        </svg>
        {/* 地名：只随镜头移动，不随比例变大小；五站的大名字在天气地图里让给天气牌 */}
        {[...cities.map(([n, cc]) => ({n, p: cc.p, big: !!cc.stop, op: cc.stop ? stopLab : 1})), ...Object.entries(TEYVAT).map(([n, p]) => ({n, p, big: n === '须弥城', op: tv}))].map(({n, p, big, op}) => (
          // 这一段航线的起点、终点：飞机起飞落地时会压在点上，名字挪到点的正下方
          ends.includes(n)
            ? <div key={n} style={{position: 'absolute', left: p[0] * CELL, top: p[1] * CELL + 64 / s, transform: `translateX(-50%) scale(${1 / s})`, transformOrigin: '50% 0', opacity: op}}>
              <Txt size={big ? 34 : 24} color={big ? V.g : V.deep} w={big ? 700 : 600} ls={.04}>{n}</Txt>
            </div>
            :
          <div key={n} style={{position: 'absolute', left: p[0] * CELL + 14 / s, top: p[1] * CELL, transform: `translateY(-50%) scale(${1 / s})`, transformOrigin: '0 50%', opacity: op}}>
            <Txt size={big ? 34 : 24} color={big ? V.g : V.deep} w={big ? 700 : 600} ls={.04}>{n}</Txt>
          </div>
        ))}
        {[['提瓦特', 'TEYVAT', -4.2], ['地球', 'EARTH', .2]].map(([cn, en, x]) => (
          <div key={cn as string} style={{position: 'absolute', left: (x as number) * CELL, top: (140 - ty) / s, transform: `scale(${1 / s})`, transformOrigin: x as number < 0 ? '100% 0' : '0 0', textAlign: x as number < 0 ? 'right' : 'left', width: x as number < 0 ? 200 : undefined, marginLeft: x as number < 0 ? -200 : 0, opacity: tv}}>
            <Txt size={30} color={V.mid} ls={.12}>{cn}</Txt>
            <Cap size={14} color={V.mid} style={{marginTop: 8}}>{en}</Cap>
          </div>
        ))}
        {/* 天气层（天气牌和云跟着地图走） */}
        {wx > 0 && <WeatherLayer f={f} op={wx} />}
        {/* 飞机 */}
        {rt > 0 && (
          <div style={{position: 'absolute', left: plane[0], top: plane[1], transform: `translate(-50%, -50%) scale(${rt / s})`}}>
            <div style={{width: 104, height: 104, borderRadius: 52, background: V.cream, boxShadow: `0 0 0 6px ${V.light}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Plane w={76} color={V.g} rot={rot} />
            </div>
          </div>
        )}
      </div>
      {/* 天气地图的标题（屏幕上固定） */}
      {wx > 0 && (
        <div style={{position: 'absolute', left: 92, top: 96, opacity: wx, background: V.cream, borderRadius: 24, padding: '24px 34px 26px 28px', boxShadow: `0 0 0 4px ${V.light}`}}>
          <Cap size={20} color={V.g}>天气预报 WEATHER FORECAST</Cap>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 14, marginTop: 18}}>
            <Txt size={72} color={V.g}>10月27日</Txt>
            <Txt size={30} color={V.g}>星期二</Txt>
          </div>
        </div>
      )}
      {/* 数据栏 */}
      {panel > 0 && (
      <div style={{position: 'absolute', left: 1290 + (1 - panel) * 640, top: 120, width: 520, height: 840, background: V.g, borderRadius: 28, padding: '44px 48px', boxSizing: 'border-box'}}>
        <div style={{display: 'flex', alignItems: 'baseline', justifyContent: 'space-between'}}>
          <Cap size={18} color={V.light}>航班 FLIGHT</Cap>
          <Txt size={30} color={V.cream} ls={.06}>{L.no}</Txt>
        </div>
        <div style={{marginTop: 26, display: 'flex', alignItems: 'center', gap: 18}}>
          <div><Txt size={48} color={V.cream} ls={.08}>{L.from[0]}</Txt><Cap size={16} color={V.light} style={{marginTop: 10}}>{L.from[1]}</Cap></div>
          <div style={{flex: 1, height: 4, background: V.light, borderRadius: 2, position: 'relative', top: -14}}>
            <div style={{position: 'absolute', left: 0, top: 0, height: 4, width: `${t * 100}%`, background: V.cream, borderRadius: 2}} />
            <div style={{position: 'absolute', left: `${t * 100}%`, top: -15, transform: 'translateX(-50%)'}}><Plane w={34} color={V.cream} rot={0} /></div>
          </div>
          <div style={{textAlign: 'right'}}><Txt size={48} color={V.cream} ls={.08}>{L.to[0]}</Txt><Cap size={16} color={V.light} style={{marginTop: 10}}>{L.to[1]}</Cap></div>
        </div>
        <div style={{marginTop: 40, borderTop: `3px solid ${V.gd}`}}>
          {[
            ['距目的地', 'DISTANCE TO GO', fmt(km), 'km'],
            ['剩余时间', 'TIME TO GO', `${Math.floor(min / 60)}:${String(min % 60).padStart(2, '0')}`, ''],
            ['预计到达', 'ARRIVAL', L.arr, ''],
            ['高度', 'ALTITUDE', '10,668', 'm'],
            ['地速', 'GROUND SPEED', String(gs), 'km/h'],
          ].map(([cn, en, v, u]) => (
            <div key={cn} style={{display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', padding: '24px 0 20px', borderBottom: `3px solid ${V.gd}`}}>
              <div><Txt size={26} color={V.cream}>{cn}</Txt><Cap size={13} color={V.light} style={{marginTop: 8}}>{en}</Cap></div>
              <div style={{display: 'flex', alignItems: 'baseline', gap: 8}}>
                <Txt size={50} color={V.cream} style={{fontVariantNumeric: 'tabular-nums'}}>{v}</Txt>
                {u && <Txt size={20} color={V.light}>{u}</Txt>}
              </div>
            </div>
          ))}
        </div>
      </div>
      )}
    </AbsoluteFill>
  );
};
