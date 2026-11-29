// 长沙大屏动效播放器（第二版分镜）：场景由 引擎/shots_v2.py 的 export_seq() 生成，这里只按参数播放。
// 和 Screen.tsx（v4）同一套入场 / 常驻参数，另外加了：
//   iris（圆形显影）、wipeL（从左往右画出）、exit（退场：飞到指定位置并缩放 / 下沉 / 淡出 / 开圆洞露出下一镜）、
//   idle.scroll（图案平铺循环平移）、叶子擦屏（开头扫开、结尾盖满，首尾无缝）。
import React, {useEffect, useLayoutEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, Easing, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

type Idle = {kind: string; amp?: number; per?: number; ph?: number; speed?: number; px?: number; py?: number; bob?: number; vx?: number; vy?: number; size?: number} | null;
type Exit = {t: number; dur: number; dx?: number; dy?: number; x?: number; y?: number; s?: number; op?: number; hole?: boolean; r?: number; flip?: boolean; rot?: number; fx?: number; rot_mid?: number; lift?: number;
  gx?: number; gy?: number; grot?: number; gs?: number; pvx?: number; pvy?: number};          // g*：整组（同一个转心）被抽走
type Anim = {
  enter: string; t: number; dur: number; par: number; idle?: Idle; exit?: Exit;
  dx?: number; dy?: number; s0?: number; rot0?: number; fade?: boolean; ghost?: boolean; r?: number;
  bump?: Bump | Bump[]; out_t?: number; out_dur?: number; y0?: number; amp?: number; arc?: number; fromX?: number; toX?: number;
  sx?: number; sy?: number; qx?: number; qy?: number; ox?: number; oy?: number; spin?: number; cx?: number; cy?: number; rmax?: number;
  alts?: string[]; step?: number; box?: number[]; clipd?: string; r0?: number; r1?: number; gap?: number; speed?: number; col?: string; w?: number;
  fade_out?: [number, number]; fx?: number;
  cut?: {t: number; dur: number; x: number; y: number; r: number};          // A→B：A 纸面上的东西也被同一个圆洞裁掉（和退场动作同时进行；用户 10-23 发现她压在新纸面和洞边上）          // [开始时刻, 时长]：到点后淡出（撕下来的邮票盖满屏、交给 C 以后）
};
type Bump = {t: number; dur: number; amp: number};          // 可以给多个（依次跳一下 + 涟漪经过再跳一下）
type Item = {id: string; role: string; x: number | null; y: number | null; a: Anim; svg: string; k?: number | null; r?: number | null};
type Cam = {t0: number; t1: number; s0: number; s1: number; x0: number; x1: number; sway?: number; per?: number; zb?: number} | null;
type Shot = {name: string; t0: number; t1: number; cam: Cam; items: Item[]; tf?: string};          // tf：整个镜头的变换（多比例时 C 总构图从长卷坐标缩放进屏幕）
export type Scene2 = {key: string; L: number; H: number; W_px: number; H_px: number; fps: number; dur: number; defs: string; seq?: Record<string, number>; seqT?: Record<string, number>;
  wipes: {leaf_in?: [number, number]; leaf_out?: [number, number]}; paper?: Paper[]; tear?: Tear; sheet3d?: Sheet3D; shots: Shot[]};
type PaperKey = [number, number, number[] | null];
type Ring = {svg: string; hi?: string; r: number; t_in: number; w: number; op: number};
type Pulse = {t: number; v: number; r0: number; amp: number; w: number};
type Paper = {cx: number; cy: number; keys: PaperKey[]; rmax: number; rim_from: number; shot?: string; over?: Item[]; rings?: Ring[]; pulses?: Pulse[]};

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const TAU = Math.PI * 2;
const CREAM = '#f6fbe6';
// 第二版（用户 10-22：开场转场太快，整体再优雅一些）：入场开头带一点加速、不在第一帧就跳出来，后半段长拖尾慢慢落定；
// 擦屏两头慢、中间匀，不再"一闪而过"；回弹收小
const E = {
  out: Easing.bezier(.25, .7, .2, 1),
  soft: Easing.bezier(.3, .6, .25, 1),
  inOut: Easing.bezier(.6, 0, .3, 1),
  wipe: Easing.bezier(.62, 0, .32, 1),
  away: Easing.bezier(.5, 0, .75, .25),
  cam: Easing.bezier(.45, 0, .55, 1),
};
const settle = (e: number, k = .07) => (e >= 1 ? 1 : E.out(e) + k * Math.sin(Math.PI * Math.min(1, e * 1.6)) * Math.pow(1 - e, 2));
const bez = (a: number, b: number, c: number, u: number) => (1 - u) * (1 - u) * a + 2 * (1 - u) * u * b + u * u * c;
const mod = (v: number, m: number) => ((v % m) + m) % m;

type St = {tf: string; op: number; clip?: number; clipKind?: string; iris?: {cx: number; cy: number; r: number}; hole?: {cx: number; cy: number; r: number}};
function state(it: Item, t: number, sc: Scene2, cam: Cam): St {
  const a = it.a; const x = it.x ?? sc.L / 2; const y = it.y ?? sc.H / 2;
  const e = a.dur > 0 ? clamp((t - a.t) / a.dur) : 1;
  let tx = 0, ty = 0, s = 1, sx = 1, sy = 1, rot = 0, op = 1, clip: number | undefined, clipKind: string | undefined;
  let iris: St['iris'], hole: St['hole']; let flipF: {fx: number; s: number} | null = null; let grp = '';
  let ox = x, oy = y;
  switch (a.enter) {
    case 'fade': op = E.soft(e); break;
    case 'drop': { const k = 1 - Math.exp(-5 * e) * Math.cos(9 * e); ty = (a.dy ?? -12) * (1 - (e >= 1 ? 1 : k)); op = clamp(e * 4); break; }
    case 'pop': {
      const s0 = a.s0 ?? 0; const k = s0 > 1 ? E.out(e) : settle(e, .1);
      s = s0 + (1 - s0) * k; ty = (a.dy ?? 0) * (1 - E.out(e)); rot = (a.rot0 ?? 0) * (1 - E.out(e));
      op = a.fade ? E.soft(clamp(e * 1.6)) : (e > 0 ? 1 : 0); break;
    }
    case 'rise': { const k = E.out(e); ty = (a.dy ?? 60) * (1 - k); s = 1 + .03 * (1 - k); op = clamp(e * 3); break; }
    case 'slide': { const k = E.out(e); tx = (a.dx ?? 0) * (1 - k); ty = (a.dy ?? 0) * (1 - k); rot = -4 * (1 - k) * (1 - k); op = clamp(e * 3); break; }
    case 'track': { const k = E.out(e); sx = 1 + .18 * (1 - k); op = E.soft(e); break; }
    case 'sweep': { tx = (a.dx ?? 100) * E.inOut(e); op = e > 0 && e < 1 ? Math.sin(Math.PI * e) : 0; break; }
    case 'iris': { iris = {cx: x, cy: y, r: (a.r ?? sc.L) * E.out(e)}; op = e > 0 ? 1 : 0; break; }
    case 'reveal': case 'wipe': clip = E.inOut(e); clipKind = a.enter; op = e > 0 ? 1 : 0; break;
    case 'wipeL': clip = E.inOut(e); clipKind = 'wipeL'; op = e > 0 ? 1 : 0; break;
    case 'wipeU': clip = E.inOut(e); clipKind = 'wipeU'; op = e > 0 ? 1 : 0; break;
    case 'toss': {          // 抛进来：沿一条往上拱的弧线落下，转角带一点回弹、先大一点再落定（登机牌被丢到桌上的感觉）
      const k = E.out(e); tx = (a.dx ?? 0) * (1 - k); ty = (a.dy ?? 0) * (1 - k) - (a.arc ?? 0) * Math.sin(Math.PI * k) * (1 - k) * 2;
      rot = (a.rot0 ?? 0) * (1 - settle(e, .16)); s = (a.s0 ?? 1) + (1 - (a.s0 ?? 1)) * settle(e, .05); op = clamp(e * 4); break;
    }
    case 'cross': tx = (a.fromX ?? 0) + ((a.toX ?? 0) - (a.fromX ?? 0)) * e; ty = 1.2 * Math.sin(TAU * e * 1.5); op = e > 0 && e < 1 ? 1 : 0; break;          // 匀速横穿（舷窗外的小飞机）          // 自下而上揭开（舷窗遮光板往上拉）
    case 'flipin': { const fs = Math.max(.001, Math.sin(Math.PI / 2 * E.out(e))); if (a.fx !== undefined) flipF = {fx: a.fx, s: fs}; else sx = fs; op = e > 0 ? 1 : 0; break; }          // 从中线翻过来（接上一镜翻面）；fx：整张版张绕屏幕中线一起翻
    case 'push': tx = (a.dx ?? sc.L) * (1 - E.inOut(e)); op = e > 0 ? 1 : 0; break;          // 整块推进来（B→D）
    case 'flap': {          // 机场翻牌：落定前每 step 秒换一个字，每换一次从中线压扁弹开；落定时轻轻弹一下
      if (t < a.t) { op = 0; break; }
      const n = (a.alts ?? []).length, st = a.step ?? .07, k = (t - a.t) / st;
      if (k < n) { const fr = k - Math.floor(k); sy = .25 + .75 * Math.min(1, fr * 2.6); } else { const e2 = clamp((k - n) * st / .35); sy = settle(e2, .12); }
      break;
    }
    case 'unroll': sx = Math.max(.001, settle(e, .1)); op = clamp(e * 3); break;
    case 'grow': sy = Math.max(.001, settle(e, .08)); op = clamp(e * 3); break;
    case 'cover': { const eo = clamp((t - (a.out_t ?? 99)) / (a.out_dur ?? .3)); op = E.soft(e) * (1 - E.out(eo)); break; }
    case 'swarm': {
      const ein = E.out(e); const eo = E.away(clamp((t - (a.out_t ?? 99)) / (a.out_dur ?? .9)));
      tx = bez(a.sx ?? 0, a.qx ?? 0, 0, ein) + (a.ox ?? 0) * eo;
      ty = bez(a.sy ?? 0, a.qy ?? 0, 0, ein) + (a.oy ?? 0) * eo + .8 * Math.sin(TAU * (t / 1.7) + x * .07);
      rot = (a.spin ?? 0) * eo; s = (.55 + .45 * settle(e, .15)) * (1 - .45 * eo);
      op = e > 0 ? 1 - clamp((eo - .7) / .3) : 0; break;
    }
    default: break;
  }
  for (const b of (Array.isArray(a.bump) ? a.bump : a.bump ? [a.bump] : [])) { const eb = clamp((t - b.t) / b.dur); if (eb > 0 && eb < 1) { s *= 1 + b.amp * Math.sin(Math.PI * E.out(eb)) * (1 - eb); ty -= 22 * b.amp * Math.sin(Math.PI * eb) * (1 - eb); } }
  const idle = a.idle; const w = clamp((t - a.t - a.dur) / .6);
  if (idle) {
    const per = idle.per ?? 3, ph = idle.ph ?? 0, amp = idle.amp ?? 1;
    if (idle.kind === 'drift') tx += (idle.speed ?? 2) * t;
    if (idle.kind === 'scroll') { const z = idle.size ?? 26; tx += mod((idle.vx ?? 0) * t, z) - z; ty += mod((idle.vy ?? 0) * t, z) - z; }
    if (idle.kind === 'rotate') rot += (idle.speed ?? 3) * Math.max(0, t - a.t);
    if (w > 0) {
      if (idle.kind === 'bob') ty += w * amp * Math.sin(TAU * t / per + ph);
      if (idle.kind === 'breathe') s *= 1 + w * amp * Math.sin(TAU * t / per + ph);
      if (idle.kind === 'twinkle') { s *= 1 + w * (.22 * Math.sin(TAU * t / per + ph)); rot += w * 8 * Math.sin(TAU * t / per + ph); }
      if (idle.kind === 'sway') { rot += w * amp * Math.sin(TAU * t / per + ph + x * .05); ox = idle.px ?? x; oy = idle.py ?? y; }
      if (idle.kind === 'rock') { rot += w * amp * Math.sin(TAU * t / per + ph); ty += w * (idle.bob ?? 0) * Math.sin(2 * TAU * t / per + ph + .6); ox = idle.px ?? x; oy = idle.py ?? y; }
    }
  }
  const ex = a.exit;
  if (ex) {
    const p = E.inOut(clamp((t - ex.t) / ex.dur));
    if (p > 0 && (ex.gx !== undefined || ex.grot !== undefined)) {          // 被抽走：越走越快，整组绕同一个转心转（登机牌各部件刚性地一起走）
      const pa = Easing.bezier(.4, 0, .85, .55)(clamp((t - ex.t) / ex.dur)); const pvx = ex.pvx ?? x, pvy = ex.pvy ?? y; const gs = 1 + ((ex.gs ?? 1) - 1) * pa;
      grp = `translate(${(ex.gx ?? 0) * pa} ${(ex.gy ?? 0) * pa}) translate(${pvx} ${pvy}) rotate(${(ex.grot ?? 0) * pa}) scale(${gs}) translate(${-pvx} ${-pvy}) `;
    } else if (p > 0) {
      if (ex.hole) hole = {cx: ex.x ?? x, cy: ex.y ?? y, r: (ex.r ?? sc.L * 1.3) * E.out(clamp((t - ex.t) / ex.dur))};
      else {
        const pa = E.away(clamp((t - ex.t) / ex.dur));
        if (ex.x !== undefined) tx += (ex.x - x) * p; if (ex.y !== undefined) ty += (ex.y - y) * p;
        tx += (ex.dx ?? 0) * pa; ty += (ex.dy ?? 0) * pa;
        if (ex.s !== undefined) s *= 1 + (ex.s - 1) * p;
        if (ex.flip) { const fs = Math.max(.001, Math.cos(Math.PI / 2 * E.inOut(clamp((t - ex.t) / ex.dur)))); if (ex.fx !== undefined) flipF = {fx: ex.fx, s: fs}; else sx *= fs; }          // fx：绕屏幕上一条竖线翻（登机牌上各部件一起翻）
        if (ex.rot !== undefined) rot += ex.rot * p;
        if (ex.rot_mid !== undefined) rot += ex.rot_mid * Math.sin(Math.PI * p);          // 撕邮票：飞的途中歪一下、落定摆正
        if (ex.lift !== undefined) ty -= ex.lift * Math.sin(Math.PI * Math.min(1, p * 1.6));          // 先往上提一下（从版张上揭起来）
        if (ex.op !== undefined) op *= 1 + (ex.op - 1) * clamp((p - .5) / .5);
      }
    }
  }
  if (a.cut && t > a.cut.t) hole = {cx: a.cut.x, cy: a.cut.y, r: a.cut.r * E.out(clamp((t - a.cut.t) / a.cut.dur))};
  if (a.fade_out) op *= 1 - clamp((t - a.fade_out[0]) / a.fade_out[1]);
  let camS = 1, camX = 0;
  if (cam) {
    const c = E.cam(clamp((t - cam.t0) / (cam.t1 - cam.t0))); camS = 1 + (cam.s0 - 1 + (cam.s1 - cam.s0) * c) * a.par; camX = (cam.x0 + (cam.x1 - cam.x0) * c) * a.par;
    // 用户 10-22：画面不要往一边漂 → 改成左右轻轻晃 + 很轻的呼吸缩放（越靠前的层晃得越多，有景深）
    if (cam.sway) { const w = clamp((t - cam.t0) / 1.2); camX += w * cam.sway * Math.sin(TAU * (t - cam.t0) / (cam.per ?? 6)) * a.par; camS *= 1 + w * (cam.zb ?? 0) * Math.sin(TAU * (t - cam.t0) / ((cam.per ?? 6) * .5) + 1) * a.par; }
  }
  const cx = sc.L / 2, cy = sc.H / 2;
  const tf = grp + (flipF ? `translate(${flipF.fx} 0) scale(${flipF.s} 1) translate(${-flipF.fx} 0) ` : '') + `translate(${cx} ${cy}) scale(${camS}) translate(${-cx + camX} ${-cy}) translate(${tx} ${ty}) translate(${ox} ${oy}) rotate(${rot}) scale(${s * sx} ${s * sy}) translate(${-ox} ${-oy})`;
  return {tf, op, clip, clipKind, iris, hole};
}

const SeqImage: React.FC<{href: string; x: number; y: number; w: number; h: number}> = ({href, x, y, w, h}) => {
  const ref = useRef<number | null>(null);
  useLayoutEffect(() => {
    const id = delayRender('序列帧 ' + href); ref.current = id; const im = new Image(); let done = false;
    const fin = () => { if (!done) { done = true; continueRender(id); } };
    im.onload = () => { im.decode().then(fin, fin); }; im.onerror = fin; im.src = href; const tm = setTimeout(fin, 8000);
    return () => { clearTimeout(tm); fin(); };
  }, [href]);
  return <image href={href} x={x} y={y} width={w} height={h} preserveAspectRatio="none" />;
};
// 部件里嵌的图片（贴纸、地标、邮票里的人物……）：并行渲染时，部件第一次挂上去的那几帧图可能还没解码完 → 截出空白（10-23 E 版张头 7 帧是空的）。
// 挂上（或内容变了）时 delayRender，等里面每张图 decode 完、再等两帧画面刷新才放行
const HtmlG: React.FC<{svg: string; tf: string; op: number}> = ({svg, tf, op}) => {
  const ref = useRef<SVGGElement>(null);
  useLayoutEffect(() => {
    const el = ref.current; if (!el) return;
    const urls = Array.from(el.querySelectorAll('image')).map((e) => e.getAttribute('href') || e.getAttribute('xlink:href') || '').filter(Boolean);
    if (!urls.length) return;
    const id = delayRender('部件图片'); let done = false;
    const fin = () => { if (!done) { done = true; continueRender(id); } };
    Promise.all(urls.map((u) => new Promise<void>((res) => { const im = new Image(); im.onload = () => { im.decode().then(() => res(), () => res()); }; im.onerror = () => res(); im.src = u; })))
      .then(() => requestAnimationFrame(() => requestAnimationFrame(fin)));
    const tm = setTimeout(fin, 15000);
    return () => { clearTimeout(tm); fin(); };
  }, [svg]);
  return <g ref={ref} transform={tf} opacity={op} dangerouslySetInnerHTML={{__html: svg}} />;
};
const SEQ_RE = /^(?:<g transform="([^"]+)">)?<image href="([^"]+)" x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"/;          // C 折行时第二行起外面包一层位移
const seqEl = (svg: string, key: string | number) => {
  const m = svg.match(SEQ_RE); if (!m) return null;
  const im = <SeqImage key={key} href={m[2]} x={+m[3]} y={+m[4]} w={+m[5]} h={+m[6]} />;
  return m[1] ? <g key={key} transform={m[1]}>{im}</g> : im;
};

function Flyby({it, t, sc}: {it: Item; t: number; sc: Scene2}) {
  const a = it.a; const e = clamp((t - a.t) / a.dur); if (e <= 0 || e >= 1) return null;
  const L = sc.L; const y0 = a.y0 ?? 26, amp = a.amp ?? 8;
  const P = (u: number) => [-20 + (L + 40) * u, y0 + amp * Math.sin(u * TAU * 1.5)];
  const u = E.inOut(e); const [x, y] = P(u); const [x2, y2] = P(Math.min(1, u + .002)); const ang = Math.atan2(y2 - y, x2 - x) * 180 / Math.PI;
  const tail = Math.max(0, u - .35); const pts: string[] = [];
  for (let k = 0; k <= 60; k++) { const [px, py] = P(tail + (u - tail) * k / 60); pts.push(`${px},${py}`); }
  return (<g><polyline points={pts.join(' ')} fill="none" stroke="#ffffff" strokeWidth={.7} strokeDasharray="1.8 1.4" strokeLinecap="round" opacity={.9} />
    <g transform={`translate(${x} ${y}) rotate(${ang})`} dangerouslySetInnerHTML={{__html: it.svg}} /></g>);
}

// 叶尖擦屏（用户 10-22：整片大叶子盖满屏"怪怪的，还没以前好看"）→ 回到 v4 锯齿三色条那种又快又薄的擦法，只把锯齿换成一排叶尖：
// 前沿是深绿、浅绿两条细带，后面是奶白的主体（叶尖上各有一道浅色叶脉）；结尾盖满 = 满屏奶白，开头从满屏奶白扫开，循环无缝
function leafEdge(X: number, H: number, tooth: number, slant: number, dir: number, far: number) {
  // dir=+1：叶尖朝右（盖住时的前沿）；dir=-1：叶尖朝左（扫开时的后沿）。返回 [区域路径, 叶脉路径]
  const n = Math.ceil((H + 20) / tooth); const tw = tooth * .95; let d = `M${far},-10 L${X + (-10 - H / 2) * slant},-10`; let v = '';
  for (let i = 0; i < n; i++) {
    const y0 = -10 + i * tooth, y1 = y0 + tooth, ym = (y0 + y1) / 2;
    const bx = (y: number) => X + (y - H / 2) * slant;
    d += ` C${bx(y0) + dir * tw * .35},${y0 - tooth * .02} ${bx(ym) + dir * tw * .92},${ym - tooth * .22} ${bx(ym) + dir * tw},${ym} C${bx(ym) + dir * tw * .92},${ym + tooth * .22} ${bx(y1) + dir * tw * .35},${y1 + tooth * .02} ${bx(y1)},${y1}`;
    v += `M${bx(ym) - dir * tw * .15},${ym} L${bx(ym) + dir * tw * .82},${ym} `;
  }
  d += ` L${far},${H + 10} Z`;
  return [d, v];
}

// 邮戳纸面（用户 10-22：A 开头的擦屏"不太清楚这是什么东西"）→ 满屏奶白纸挖一个圆洞：开场先盖一个邮戳，圆窗从邮戳里打开，
// 再从圆窗往外退开露出整个画面；结尾对称地往标题收拢。洞边一圈深绿细带 + 浅绿带 + 外面一道虚线（邮戳的涟漪），和叶尖擦屏同一套配色
const paperR = (keys: PaperKey[], t: number) => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, r1, ez] = keys[i]; const [t0, r0] = keys[i - 1];
    if (t <= t1) { const e = clamp((t - t0) / Math.max(1e-6, t1 - t0)); const k = ez ? Easing.bezier(ez[0], ez[1], ez[2], ez[3])(e) : e; return r0 + (r1 - r0) * k; }
  }
  return keys[keys.length - 1][1];
};
function RimRings({cx, cy, r, k}: {cx: number; cy: number; r: number; k: number}) {
  const w1 = 2.0 * k, w2 = 4.2 * k, R0 = r + w1 + w2;
  return (<g>
    <circle cx={cx} cy={cy} r={r + w1 / 2} fill="none" stroke="#5f9a0b" strokeWidth={w1} />
    <circle cx={cx} cy={cy} r={r + w1 + w2 / 2} fill="none" stroke="#a6d236" strokeWidth={w2} />
    <circle cx={cx} cy={cy} r={R0 + 3.2} fill="none" stroke="#b9dc62" strokeWidth={.7} strokeDasharray="1.8 1.4" opacity={k} />
  </g>);
}
// 祝福语涟漪：一圈圈字印在纸面上（只在圆洞外面），邮戳落下时从里往外一圈圈亮起来，相邻两圈反向转；
// 每道脉冲经过时那圈字更亮、微微往外鼓一下；纸面退开时字跟着纸被圆洞吃掉
function RingText({p, t}: {p: Paper; t: number}) {
  const {cx, cy} = p;
  return (<>{(p.rings ?? []).map((rg, i) => {
    const e = clamp((t - rg.t_in) / .45); if (e <= 0) return null;
    let pu = 0; (p.pulses ?? []).forEach((q) => { if (t >= q.t) { const fr = q.r0 + q.v * (t - q.t); pu += q.amp * Math.exp(-Math.pow((rg.r - fr) / q.w, 2)); } });
    const s = .93 + .07 * E.out(e) + .018 * pu; const op = Math.min(1, rg.op * E.soft(e) + .5 * pu);
    const tf = `translate(${cx} ${cy}) rotate(${rg.w * t}) scale(${s}) translate(${-cx} ${-cy})`;
    return (<g key={i}><g opacity={op} transform={tf} dangerouslySetInnerHTML={{__html: rg.svg}} />
      {rg.hi && pu > .03 && <g opacity={Math.min(1, pu * 1.7)} transform={tf} dangerouslySetInnerHTML={{__html: rg.hi}} />}</g>);          // 脉冲经过：那圈字闪一下金色
  })}</>);
}
function PaperLayer({p, t, L, H, idx, pfx = ''}: {p: Paper; t: number; L: number; H: number; idx: number; pfx?: string}) {
  const r = Math.max(0, paperR(p.keys, t)); if (r >= p.rmax) return null;
  const {cx, cy} = p; const k = clamp((r - p.rim_from) / 5) * clamp(r / 6); const R0 = r > .01 ? r + 6.2 * k : 0;
  const d = `M-30,-30 H${L + 30} V${H + 30} H-30 Z ` + (R0 > .01 ? `M${cx - R0},${cy} a${R0},${R0} 0 1 0 ${2 * R0},0 a${R0},${R0} 0 1 0 ${-2 * R0},0 Z` : '');
  return (<g>
    <path d={d} fill={CREAM} fillRule="evenodd" />
    {p.rings && <g><clipPath id={`${pfx}ppc${idx}`}><path d={d} clipRule="evenodd" /></clipPath><g clipPath={`url(#${pfx}ppc${idx})`}><RingText p={p} t={t} /></g></g>}
    {k > 0 && r > .01 && <RimRings cx={cx} cy={cy} r={r} k={k} />}
    {k < 1 && r > .01 && <circle cx={cx} cy={cy} r={r} fill="none" stroke="#5f9a0b" strokeWidth={.6} opacity={1 - k} />}
  </g>);
}

function Leaf({t, t0, dur, mode, L, H}: {t: number; t0: number; dur: number; mode: 'in' | 'out'; L: number; H: number}) {
  const e = clamp((t - t0) / dur); if (mode === 'in' && e >= 1) return null; if (mode === 'out' && e <= 0) return null;
  const k = E.wipe(e); const tooth = Math.max(8, H * .2), slant = .16, w1 = H * .07, w2 = H * .12, S = H * .5 + tooth;
  const bands: [string, number][] = [['#5f9a0b', 0], ['#a6d236', 0], ['#fbfdf0', 0]];
  if (mode === 'out') {
    const lead = -S - w1 - w2 + (L + 2 * S + w1 + w2) * k;
    bands[0][1] = lead + w1 + w2; bands[1][1] = lead + w2; bands[2][1] = lead;
    return (<g>{bands.map(([c, X], i) => { const [d, v] = leafEdge(X, H, tooth, slant, 1, -4000); return <g key={i}><path d={d} fill={c} />{i === 2 && <path d={v} stroke="#e2efc0" strokeWidth={.9} strokeLinecap="round" />}</g>; })}</g>);
  }
  const trail = -S + (L + 2 * S + w1 + w2) * k;
  bands[0][1] = trail; bands[1][1] = trail + w1; bands[2][1] = trail + w1 + w2;
  return (<g>{bands.map(([c, X], i) => { const [d, v] = leafEdge(X, H, tooth, slant, -1, L + 4000); return <g key={i}><path d={d} fill={c} />{i === 2 && <path d={v} stroke="#e2efc0" strokeWidth={.9} strokeLinecap="round" />}</g>; })}</g>);
}

function useImages(urls: string[]) {
  const [handle] = useState(() => delayRender('预加载图片'));
  useEffect(() => { Promise.all(urls.map((u) => new Promise<void>((res) => { const im = new Image(); im.onload = () => res(); im.onerror = () => res(); im.src = u; }))).then(() => continueRender(handle)); }, [handle, urls]);
}

// 一个场景画进一块 svg 区域（x / 宽 / 高 是外层像素）。多比例：场景的 L × H 就是这块屏的单位尺寸（短边 = 100）；
// 邮票联张（长卷）里同一个场景会画好几次、时间错开 → 播放器自己生成的 clip / mask id 加前缀 pfx，免得互相串
export const Scene2Svg: React.FC<{scene: Scene2; slug: string; t: number; x?: number; w: number; h: number; pfx?: string}> = ({scene, slug, t, x = 0, w: VW, h: VH, pfx = ''}) => {
  const shots = useMemo(() => scene.shots.map((sh) => ({...sh, items: sh.items.map((it) => ({...it, svg: it.svg.replace(/@@IMG@@\/([^"]+)/g, (_m, p) => staticFile(`${slug}/img/${p}`)).replace(/@@SEQ@@/g, staticFile('_seq/'))}))})), [scene, slug]);
  const seqN = (dir: string) => scene.seq?.[dir] ?? 120;
  const seqT = (dir: string) => scene.seqT?.[dir] ?? 4;          // 一个循环几秒：旅行箱 4 秒、抬头（GPT 分层）8 秒
  const seqSwap = (svg: string) => svg.replace(/(_seq\/([^/"]+)\/)0000\.png/g, (_m, pre, dir) => pre + String(Math.floor(t * seqN(dir) / seqT(dir) + 1e-6) % seqN(dir)).padStart(4, '0') + '.png');
  const urls = useMemo(() => {
    const u = new Set<string>();
    shots.forEach((sh) => sh.items.forEach((it) => Array.from(it.svg.matchAll(/href="([^"]+\.png)"/g)).forEach((m) => {
      const sm = m[1].match(/_seq\/([^/]+)\/0000\.png$/);
      if (sm) for (let k = 0; k < (scene.seq?.[sm[1]] ?? 120); k++) u.add(m[1].replace('0000.png', String(k).padStart(4, '0') + '.png')); else u.add(m[1]);
    })));
    return Array.from(u);
  }, [shots, scene.seq]);
  useImages(urls);
  const {L, H} = scene; const W = scene.wipes;
  const renderItem = (it0: Item, cam: Cam): React.ReactNode => {
                let it = it0;
                if (it.role === 'rim') {          // A→B 圆洞边上的涟漪带（和 exit hole 同一条曲线）
                  const a = it.a; const e = clamp((t - a.t) / a.dur); if (e <= 0 || e >= 1) return null;
                  return <g key={it.id}><RimRings cx={it.x ?? 0} cy={it.y ?? 0} r={(a.r ?? L) * E.out(e)} k={1} /></g>;
                }
                if (it.role === 'flyby') return <Flyby key={it.id} it={it} t={t} sc={scene} />;
                if (it.role === 'ripple') {          // E：同心环一直往外荡（程序化，半径随时间涨、越外越淡），裁在邮票里
                  const a = it.a; if (t < a.t) return null; const w0 = clamp((t - a.t) / .5);
                  const r0 = a.r0 ?? 20, r1 = a.r1 ?? L, gap = a.gap ?? 9, sp = a.speed ?? 6, n = Math.ceil((r1 - r0) / gap) + 1;
                  const cx0 = it.x ?? L / 2, cy0 = it.y ?? H / 2, ph = mod((t - a.t) * sp, gap); const bx = a.box ?? [0, 0, L, H];
                  return (<g key={it.id}><clipPath id={`${pfx}rp_${it.id}`}><rect x={bx[0]} y={bx[1]} width={bx[2] - bx[0]} height={bx[3] - bx[1]} /></clipPath>
                    <g clipPath={`url(#${pfx}rp_${it.id})`} opacity={w0}>{Array.from({length: n}).map((_, k) => { const r = r0 + ph + k * gap; const u = (r - r0) / (r1 - r0);
                      return <circle key={k} cx={cx0} cy={cy0} r={r} fill="none" stroke={a.col ?? '#a8d63e'} strokeWidth={(a.w ?? 1.2) * (k % 2 ? .45 : 1)} opacity={Math.max(0, 1 - u) * Math.min(1, (r - r0) / gap)} />; })}</g></g>);
                }
                if (it.a.enter === 'flap' && t >= it.a.t) {          // 翻牌：落定前显示候选字
                  const n = (it.a.alts ?? []).length, k = Math.floor((t - it.a.t) / (it.a.step ?? .07));
                  if (k < n) it = {...it, svg: it.svg.replace(/>([^<>]*)<\/text>/, '>' + (it.a.alts ?? [])[k] + '</text>')};
                }
                if (it.role === 'cover') {
                  const a = it.a; const ei = E.soft(clamp((t - a.t) / a.dur)); if (ei <= 0) return null;
                  const eo = E.out(clamp((t - (a.out_t ?? 99)) / (a.out_dur ?? .8))); if (eo >= 1) return null;
                  const R = (a.rmax ?? L) * eo; const cx0 = a.cx ?? L / 2, cy0 = a.cy ?? H / 2;
                  const d = `M-30,-10 H${L + 30} V${H + 10} H-30 Z ` + (R > 0 ? `M${cx0 - R},${cy0} a${R},${R} 0 1 0 ${2 * R},0 a${R},${R} 0 1 0 ${-2 * R},0 Z` : '');
                  return <path key={it.id} d={d} fill={CREAM} fillRule="evenodd" opacity={ei} />;
                }
                const st = state(it, t, scene, cam);
                if (st.op <= .001) return null;
                if (st.hole && st.hole.r > L * 1.6) return null;
                const hasSeq = it.svg.includes('/_seq/'); const isSeq = hasSeq && SEQ_RE.test(it.svg);          // 序列帧图片在最外层：用 SeqImage 等加载；嵌在组里（邮票、缩小的总构图）：直接换帧号走 innerHTML（10-23 修：之前整块不画）
                if (isSeq) it = {...it, svg: seqSwap(it.svg)};          // 嵌在组里的序列帧保持第 0 帧（逐帧换 innerHTML 时图来不及解码会闪空）
                const inner = isSeq ? <g transform={st.tf} opacity={st.op}>{seqEl(it.svg, 'i')}</g> : <HtmlG svg={it.svg} tf={st.tf} op={st.op} />;
                const ghosts: React.ReactNode[] = [];
                if (it.a.ghost) { const e = (t - it.a.t) / it.a.dur; if (e > 0 && e < .45) [1, 2].forEach((g) => { const sg = state(it, t - g / 60, scene, cam); ghosts.push(isSeq ? <g key={g} transform={sg.tf} opacity={.32 / g}>{seqEl(it.svg, g)}</g> : <g key={g} transform={sg.tf} opacity={.32 / g} dangerouslySetInnerHTML={{__html: it.svg}} />); }); }
                let node: React.ReactNode = <>{ghosts}{inner}</>;
                if (st.clip !== undefined && st.clip < 1) {
                  const k = st.clip; let r = {x: 0, w: 0};
                  if (st.clipKind === 'wipe') r = {x: L + 20 - (L + 40) * k, w: (L + 40) * k};
                  else if (st.clipKind === 'wipeL') r = {x: -20, w: (L + 40) * k};
                  else r = {x: (it.x ?? 0) - 60, w: 120 * k};
                  if (st.clipKind === 'wipeU') { const b = it.a.box ?? [0, 0, L, H]; const hh = (b[3] - b[1]) * k;
                    node = <g><clipPath id={`${pfx}cl_${it.id}`}><rect x={-20} y={b[3] - hh} width={L + 40} height={hh + 1} /></clipPath><g clipPath={`url(#${pfx}cl_${it.id})`}>{node}</g></g>; }
                  else node = <g><clipPath id={`${pfx}cl_${it.id}`}><rect x={r.x} y={-H} width={r.w} height={3 * H} /></clipPath><g clipPath={`url(#${pfx}cl_${it.id})`}>{node}</g></g>;
                }
                if (st.iris && st.iris.r < L * 1.5) node = <g><clipPath id={`${pfx}ir_${it.id}`}><circle cx={st.iris.cx} cy={st.iris.cy} r={Math.max(.01, st.iris.r)} /></clipPath><g clipPath={`url(#${pfx}ir_${it.id})`}>{node}</g></g>;
                if (it.a.clipd) node = <g><clipPath id={`${pfx}cd_${it.id}`}><path d={it.a.clipd} /></clipPath><g clipPath={`url(#${pfx}cd_${it.id})`}>{node}</g></g>;
                if (st.hole) node = <g><mask id={`${pfx}ho_${it.id}`}><rect x={-100} y={-100} width={L + 200} height={H + 200} fill="#fff" /><circle cx={st.hole.cx} cy={st.hole.cy} r={st.hole.r} fill="#000" /></mask><g mask={`url(#${pfx}ho_${it.id})`}>{node}</g></g>;
                return <g key={it.id}>{node}</g>;
  };
  return (
      <svg x={x} y={0} width={VW} height={VH} viewBox={`0 0 ${L} ${H}`} preserveAspectRatio="none" overflow="hidden" xmlns="http://www.w3.org/2000/svg">
        {!scene.sheet3d && <rect x={-50} y={-50} width={L + 100} height={H + 100} fill={CREAM} />}          {/* 有 3D 纸张场景时它画在 svg 底下，svg 不能铺底色 */}
        <defs dangerouslySetInnerHTML={{__html: scene.defs}} />
        {shots.map((sh) => {
          if (t < sh.t0 || t > sh.t1) return null;
          return (
            <g key={sh.name} transform={sh.tf}>
              {sh.items.map((it0) => renderItem(it0, sh.cam))}
            </g>
          );
        })}
        {(scene.paper ?? []).map((p, i) => {
          const cam = p.shot ? (scene.shots.find((sh) => sh.name === p.shot)?.cam ?? null) : null;
          return <g key={'pp' + i}><PaperLayer p={p} t={t} L={L} H={H} idx={i} pfx={pfx} />{(p.over ?? []).map((it) => renderItem({...it, svg: it.svg.replace(/@@IMG@@\/([^"]+)/g, (_m, q) => staticFile(`${slug}/img/${q}`))}, cam))}</g>;
        })}
        {W.leaf_out && <Leaf t={t} t0={W.leaf_out[0]} dur={W.leaf_out[1]} mode="out" L={L} H={H} />}
        {W.leaf_in && <Leaf t={t} t0={W.leaf_in[0]} dur={W.leaf_in[1]} mode="in" L={L} H={H} />}
      </svg>
  );
};

export const Screen2: React.FC<{scene: Scene2; slug: string}> = ({scene, slug}) => {
  const frame = useCurrentFrame(); const {fps, width: VW, height: VH} = useVideoConfig(); const t = (frame / fps) % scene.dur;
  return (<AbsoluteFill style={{background: CREAM}}>
    {scene.sheet3d && <SheetScene sh={scene.sheet3d} t={t} L={scene.L} H={scene.H} w={VW} h={VH} slug={slug} />}
    <svg width={VW} height={VH} style={{position: 'absolute', left: 0, top: 0}}><Scene2Svg scene={scene} slug={slug} t={t} w={VW} h={VH} /></svg></AbsoluteFill>);
};

// 撕邮票（10-23 用户："撕邮票转场可以更精彩一点，通过适当的弯曲和透视、运动节奏来展现出邮票的轻盈、有一点可弯曲能力的那种质感"）：
// 邮票先光栅化成一张 PNG（引擎 write_scene），切成 NSTRIP 条横带，按一条「纸的中线」逐条转角度，用 CSS 3D 加透视画出来——
// ① 揭：底边先翘起，卷曲沿纸往上走（卷曲半径 Rc，翘起的部分最多抬到 thMax），纸往上被拽一点、微微歪；高光扫过卷起的弯
// ② 飘：揭下以后整张很轻——卷曲慢慢放松、一道弯曲波从下往上走、绕横轴/竖轴摆几下越摆越小，先往上飘再一个弧线滑向屏幕中心
// ③ 落：放大到图案区刚好盖满整屏、摊平，最后轻轻一顿；此时画面和后面真正的 C 完全一样，淡出交接
type Tear = {png: string; box: number[]; art: number[]; t0: number; t_peel: number; t_fill: number; fade: number};
const NSTRIP = 36;
export function TearOverlay({tear, t, L, H, w, h, slug}: {tear: Tear; t: number; L: number; H: number; w: number; h: number; slug: string}) {
  if (t < tear.t0 || t > tear.t_fill + tear.fade) return null;
  const u = w / L; const [x0, y0, x1, y1] = tear.box; const SW = (x1 - x0) * u, SH = (y1 - y0) * u;
  const [ax0, ay0, ax1, ay1] = tear.art; const k = L / (ax1 - ax0);
  const tt = t - tear.t0, Tp = tear.t_peel - tear.t0, Tf = tear.t_fill - tear.t0;
  const pe = Easing.bezier(.5, 0, .45, 1)(clamp(tt / Tp));                 // 揭的进度
  const fl = clamp((tt - Tp) / (Tf - Tp)); const tau = Math.max(0, tt - Tp); // 飞的进度、揭下以后过了多久
  const flying = tt > Tp ? 1 : 0;
  const env = flying * Math.pow(1 - fl, 1.5) * Math.min(1, tau / .22);      // 飘动幅度：揭下后很快起来，越接近落定越小
  const Rc = SH * .24, thMax = .95, s0 = SH * (1.02 - pe * 1.1);
  const relax = flying ? Math.pow(1 - E.out(clamp(tau / .75)), 1.2) : 1;   // 揭下时的卷曲 0.75 秒内放松
  const hs = SH / NSTRIP; const ang: number[] = []; const ys: number[] = [0]; const zs: number[] = [0];
  for (let i = 0; i < NSTRIP; i++) {
    const sm = (i + .5) * hs; let th = sm > s0 ? Math.min(thMax, (sm - s0) / Rc) : 0;
    th = th * relax
      + env * .30 * Math.sin(TAU * tau / 1.05 + .4)                              // 整张绕横轴前后摆
      + env * .26 * Math.sin(TAU * (sm / SH * .85 - 1.25 * tau))                  // 弯曲波从下往上走（纸是软的）
      + env * .35 * (sm / SH - .5) * Math.sin(TAU * tau / 1.6);                   // 整张微微弓起、反弓
    ang.push(th); ys.push(ys[i] + hs * Math.cos(th)); zs.push(zs[i] + hs * Math.sin(th));
  }
  // 揭的时候顶边粘着（以顶边为锚）；飞起来以后改以纸的中心为锚（0.3 秒内过渡，避免整张绕顶边甩）
  const b = flying ? E.inOut(clamp(tau / .3)) : 0; const mid = NSTRIP / 2;
  const oy = b * (SH / 2 - ys[mid]), oz = b * (0 - zs[mid]);
  // 整体：位置、缩放（绕纸中心）、转角
  const C2 = [SW / 2, SH / 2]; const A = [((ax0 + ax1) / 2 - x0) * u, ((ay0 + ay1) / 2 - y0) * u];
  const qs = Easing.bezier(.62, 0, .28, 1)(fl);
  const S = (1 + (k - 1) * qs) * (1 + .1 * Math.sin(Math.PI * Math.min(1, fl / .45)) * (1 - fl)) * (1 + .012 * Math.sin(Math.PI * clamp((fl - .86) / .14)));
  const X0 = x0 * u, Y0 = y0 * u - pe * .8 * u;                                 // 揭的时候被往上拽一点
  const Xf = w / 2 - C2[0] - k * (A[0] - C2[0]), Yf = h / 2 - C2[1] - k * (A[1] - C2[1]);
  const qx = Easing.bezier(.5, 0, .3, 1)(fl);
  const X = X0 + (Xf - X0) * qx, Y = Y0 + (Yf - Y0) * qx - .085 * h * Math.sin(Math.PI * Math.min(1, fl * 1.15)) * (1 - fl * .6);   // 先往上飘一段弧线
  const rz = -4 * pe * (1 - E.out(fl)) + 7 * Math.sin(TAU * tau / 1.7) * env;
  const ry = 16 * Math.sin(TAU * tau / 1.25 + .9) * env;
  const op = 1 - clamp((t - tear.t_fill) / tear.fade);
  const lift = pe * (1 - fl);                                                    // 影子：纸离开纸面的高度感
  const src = staticFile(`${slug}/img/${tear.png}`);
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: w, height: h, overflow: 'hidden', perspective: `${h * 2.3}px`, perspectiveOrigin: `${w / 2}px ${h / 2}px`, opacity: op, pointerEvents: 'none'}}>
      {lift > .01 && <div style={{position: 'absolute', left: 0, top: 0, width: SW, height: SH, transformOrigin: `${C2[0]}px ${C2[1]}px`,
        transform: `translate(${X + (1.2 + 4 * lift) * u}px, ${Y + (2 + 6 * lift) * u}px) rotate(${rz}deg) scale(${S * (1 - .06 * lift)})`,
        background: 'rgba(40,80,5,.55)', filter: `blur(${(1 + 3.5 * lift) * u}px)`, opacity: .55 * Math.min(1, lift * 2.2), borderRadius: 2 * u}} />}
      <div style={{position: 'absolute', left: 0, top: 0, width: SW, height: SH, transformStyle: 'preserve-3d', transformOrigin: `${C2[0]}px ${C2[1]}px`,
        transform: `translate(${X}px, ${Y}px) rotateZ(${rz}deg) rotateY(${ry}deg) scale(${S})`}}>
        {ang.map((th, i) => {
          const dot = .62 * Math.sin(th) + .78 * Math.cos(th); const bl = dot / .78 - 1;   // 光从上前方来：转向光的条更亮，背光的条更暗
          const shade = bl > 0 ? `rgba(255,255,250,${Math.min(.32, bl * 1.6)})` : `rgba(20,45,0,${Math.min(.4, -bl * 1.4)})`;
          return (<div key={i} style={{position: 'absolute', left: 0, top: 0, width: SW, height: hs + 1.2, transformOrigin: '50% 0 0',
            transform: `translate3d(0px, ${ys[i] + oy}px, ${zs[i] + oz}px) rotateX(${th}rad)`,
            backgroundImage: `url(${src})`, backgroundSize: `${SW}px ${SH}px`, backgroundPosition: `0px ${-i * hs}px`, backgroundRepeat: 'no-repeat'}}>
            {Math.abs(bl) > .004 && <div style={{position: 'absolute', inset: 0, background: shade, WebkitMaskImage: `url(${src})`, WebkitMaskSize: `${SW}px ${SH}px`, WebkitMaskPosition: `0px ${-i * hs}px`, WebkitMaskRepeat: 'no-repeat'}} />}
          </div>);
        })}
      </div>
    </div>);
}

// E 第三版：桌上的一张邮票页（10-23 用户："太横平竖直……可以稍微倾斜或增加动效""撕邮票更灵动更大胆，幅度不够"）
// 画在 svg 底下（D 的纸被扒开就露出来）：桌面 PNG（轻微漂移）+ 透视里斜放的版张（慢慢转、慢慢推近；邮戳砸下时纸一沉）+ 第四枚。
// 第四枚：36 条横带，每条正反两面（背面是带背胶的奶白纸）——
//   揭 0.55 秒：底边翘起、卷曲沿纸往上走，卷过头（最多 2.3 rad）露出背面，像揭贴纸；纸被往上拽、往右歪
//   弹开：揭下的一瞬间卷曲弹回去又反弹（阻尼振荡），纸是有弹性的
//   飘 2.1 秒：沿一条大 S 弧线（先甩到左上、再荡到右边、最后落到屏幕中心）；空中整张翻一圈（看得到背面）、
//     前后左右摆、弯曲波走过纸面、一直在弓起反弓；从版张的斜放姿态慢慢转正（外层透视姿态 0.6 内融到正面）
//   落：放大到图案区盖满整屏、摊平、轻轻一顿，和后面真正的 C 一模一样，淡出交接
type TearSim = {hz: number; n: number; N: number; Hb: number; Wb: number; phi: number; Tp: number; Tf: number; rows: number[][]};
type Sheet3D = {desk: string; sheet: string; sheet_box: number[]; pm: string; pm_box: number[]; tear: string; tear_box: number[]; art: number[];
  t_in: number; t_shine: number; t_pm: number; t0: number; t_peel: number; t_fill: number; fade: number; sim?: TearSim; tear_mask?: string; code?: string};
const simAt = (sim: TearSim, tt: number): number[] => {          // 引擎算好的撕邮票（120 Hz）线性插值；揭之前是平的原样
  const n = sim.rows[0].length; if (tt <= 0) { const r = new Array(n).fill(0); r[3] = 1; return r; }
  const f = tt * sim.hz; const i = Math.min(sim.n - 2, Math.floor(f)); const a = Math.min(1, f - i);
  const r0 = sim.rows[i], r1 = sim.rows[i + 1]; return r0.map((v, k) => v + (r1[k] - v) * a);
};
type Pose = {rx: number; ry: number; rz: number; s: number; tx: number; ty: number};
function sheetPose(sh: Sheet3D, t: number): Pose {
  const d = E.inOut(clamp((t - sh.t_in) / (sh.t_fill - sh.t_in)));
  const st = 1 - E.out(clamp((t - sh.t_in) / 1.0));                         // 刚露出来时纸还没落稳：大一点、更斜，一秒内落定
  const eh = clamp((t - (sh.t_pm + .16)) / .55); const thud = Math.sin(Math.PI * eh) * Math.pow(1 - eh, 1.5);   // 邮戳砸下：纸一沉
  return {rx: 11 - 4 * d + 4 * st + 2.5 * thud, ry: -7 + 3.5 * d - 2 * st, rz: -5 + 2.5 * d - 2 * st, s: (.8 + .05 * d) * (1 + .04 * st) * (1 - .015 * thud), tx: 1.5 - 1 * d, ty: -1.5 - 1.5 * d};          // 10-23：倾斜减小；纸缩小一点，让背后的大字露出来
}
const poseCss = (p: Pose, cx: number, cy: number, u: number) =>
  `translate(${p.tx * u}px, ${p.ty * u}px) translate(${cx}px, ${cy}px) rotateX(${p.rx}deg) rotateY(${p.ry}deg) rotateZ(${p.rz}deg) scale(${p.s}) translate(${-cx}px, ${-cy}px)`;
const blendPose = (p: Pose, w: number): Pose => ({rx: p.rx * (1 - w), ry: p.ry * (1 - w), rz: p.rz * (1 - w), s: 1 + (p.s - 1) * (1 - w), tx: p.tx * (1 - w), ty: p.ty * (1 - w)});
const bez2 = (a: number[], b: number[], c: number[], d: number[], q: number) => [0, 1].map((k) => (1 - q) ** 3 * a[k] + 3 * (1 - q) ** 2 * q * b[k] + 3 * (1 - q) * q * q * c[k] + q ** 3 * d[k]);
// 邮票页背后的大字滚动（第二版，学用户给的绝区零 / 异环角色界面录屏）：
//   底色压暗（深绿，中间亮四周暗），让奶白的版张跳出来——两款游戏都是暗底衬人物
//   ① 幽灵大字：两三行超大斜体字，只比底色亮一点点（异环背后那层暗字），慢慢左右交替地滚，被画面切掉一半
//   ② 一条斜穿画面的半透明长胶囊带，带里是更大的斜体字、滚得快（异环那条品红色的 NEVERNESS 带；我们用浅黄绿）；版张刚露出来时它从左边滑进来
//   ③ 一条细黑带 + 拉得很开的小字（绝区零 AGENT SELECT 那条），滚得最快
//   ④ 透视地面：画面下方一块往远处倒下去的平面，上面印着描边大字往前推（异环卡带页那层地板字）
//   ⑤ 技术感小装饰：十字标、条码、小编号、刻度尺，低透明度，跟着漂
//   第四枚飞起来时所有滚动一起加速一把
type Row = {txt: string; size: number; v: number; y: number; col: string; op: number};
const GHOST: Row[] = [
  {txt: 'NAHIDA FES 2026 ✦ ', size: 30, v: 3.2, y: -.62, col: '#6aa815', op: .9},
  {txt: '旅叶知微 ✦ 第四届纳西妲生日会 ✦ ', size: 24, v: -2.6, y: -.18, col: '#64a011', op: .9},
  {txt: 'SUMERU POST ✦ 10.27 ✦ ', size: 30, v: 2.8, y: .44, col: '#6aa815', op: .9},
];
const BARS: {txt: string; y: number; h: number; fs: number; v: number; col: string; op: number; from: number; d: number; edge?: number}[] = [
  {txt: 'NAHIDA FES 2026 ✦ ', y: -.36, h: 23, fs: 21, v: 7, col: '#dff0a0', op: .95, from: -1, d: .05, edge: 1.1},
  {txt: '须弥邮政 ✦ SUMERU POST ✦ ', y: .33, h: 17, fs: 15, v: -9, col: '#21470a', op: .92, from: 1, d: .16},
];
function BgType({sh, t, w, h, u, pid = 0}: {sh: Sheet3D; t: number; w: number; h: number; u: number; pid?: number}) {
  const T = Math.max(0, t - sh.t_in); const Tf = sh.t_fill - sh.t_peel;
  const travel = (v: number) => v * u * (T + 2.2 * Tf * Easing.bezier(.5, 0, .3, 1)(clamp((t - sh.t_peel) / Tf)));
  const fadeIn = E.soft(clamp(T / .45));
  const bandIn = Easing.bezier(.2, .8, .2, 1)(clamp((T - .1) / .7));        // 长胶囊带滑进来
  const stripIn = Easing.bezier(.2, .8, .2, 1)(clamp((T - .25) / .5));
  const font = "'Alimama FangYuanTi VF'";
  const line = (txt: string, size: number, off: number, extra: React.CSSProperties, n = 24): React.ReactNode =>
    <div style={{position: 'absolute', left: -w * 1.6, top: 0, whiteSpace: 'nowrap', fontFamily: font, fontSize: size * u, lineHeight: `${size * u * 1.05}px`,
      fontVariationSettings: "'wght' 900, 'BEVL' 100", transform: `translateX(${off % (w * 1.2)}px) skewX(-14deg)`, ...extra}}>{txt.repeat(n)}</div>;
  const marks: React.ReactNode[] = [];
  const rnd = (k: number) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  for (let k = 0; k < 16; k++) {
    const x = (rnd(k) * 1.3 - .15) * w, y = (rnd(k + 50) * 1.3 - .15) * h, dx = (rnd(k + 90) - .5) * 6 * u * T * .4;
    const kind = k % 4;
    const st: React.CSSProperties = {position: 'absolute', left: x + dx, top: y, opacity: .32, color: '#e6f3c0', fontFamily: font, fontVariationSettings: "'wght' 800, 'BEVL' 100", fontSize: 3.2 * u, letterSpacing: .3 * u};
    if (kind === 0) marks.push(<div key={k} style={{...st, fontSize: 6 * u, lineHeight: 1}}>+</div>);
    else if (kind === 1) marks.push(<div key={k} style={{...st, display: 'flex', gap: .5 * u}}>{Array.from({length: 14}).map((_, j) => <div key={j} style={{width: (j % 3 ? .45 : 1) * u, height: 4.5 * u, background: '#e6f3c0'}} />)}</div>);
    else if (kind === 2) marks.push(<div key={k} style={st}>{['NO.1027', '(4-1)—(4-4)', `SMR→${sh.code ?? 'CSX'}`, 'NHDFES'][k % 4]}</div>);
    else marks.push(<div key={k} style={{...st, width: 18 * u, height: 2 * u, backgroundImage: `repeating-linear-gradient(90deg, #e6f3c0 0 ${.35 * u}px, rgba(0,0,0,0) ${.35 * u}px ${2 * u}px)`}} />);
  }
  return (<div style={{position: 'absolute', left: 0, top: 0, width: w, height: h, overflow: 'hidden', background: 'radial-gradient(85% 60% at 50% 48%, #67a20f 0%, #538c09 55%, #3d6e05 100%)'}}>
    {/* ④ 透视地面 */}
    <div style={{position: 'absolute', left: 0, top: 0, width: w, height: h, perspective: `${h * .9}px`, perspectiveOrigin: `${w / 2}px ${h * .35}px`, opacity: fadeIn * .7}}>
      <div style={{position: 'absolute', left: -w * .5, top: h * .62, width: w * 2, height: h * .9, transformOrigin: '50% 0', transform: 'rotateX(68deg)', overflow: 'hidden'}}>
        {[0, 1, 2, 3].map((j) => <div key={j} style={{position: 'absolute', left: 0, top: j * 26 * u, width: '100%', height: 24 * u}}>
          {line('须弥邮政 ✦ SUMERU POST ✦ ', 22, travel(j % 2 ? -7 : 7), {color: 'rgba(0,0,0,0)', WebkitTextStroke: `${.45 * u}px rgba(214,236,156,.55)`})}</div>)}
      </div>
    </div>
    <div style={{position: 'absolute', left: w / 2, top: h / 2, width: 0, height: 0, transform: `rotate(-12deg) scale(${1.02 + .03 * E.inOut(clamp(T / 5))})`, opacity: fadeIn}}>
      {/* ① 幽灵大字 */}
      {GHOST.map((r, i) => <div key={i} style={{position: 'absolute', left: 0, top: r.y * h, opacity: r.op}}>{line(r.txt, r.size, travel(r.v), {color: r.col})}</div>)}
      {/* ② 两条大粗横条，字是镂空的负形（10-23 用户："更大胆一些，比如一些大粗横条，当中是负形文字"）：
           浅黄绿实心条里挖出 NAHIDA FES 2026，透出底下的深绿；深绿条里挖出 须弥邮政 SUMERU POST，透出底下的绿。版张出来时两条从左右两边对冲滑进来 */}
      {BARS.map((b, i) => {
        const inE = Easing.bezier(.16, .9, .2, 1)(clamp((T - b.d) / .62)); const slide = (1 - inE) * w * 2.4 * b.from;
        const BW = w * 3.2, BH = b.h * u, fs = b.fs * u; const id = `bk${pid}_${i}`; const off = ((travel(b.v) % (w * 1.1)) + w * 1.1) % (w * 1.1);
        return (<svg key={i} width={BW} height={BH} style={{position: 'absolute', left: -BW / 2 + slide, top: b.y * h - BH / 2, overflow: 'visible'}}>
          <defs><mask id={id} maskUnits="userSpaceOnUse" x={0} y={0} width={BW} height={BH}>
            <rect x={0} y={0} width={BW} height={BH} fill="#fff" />
            <text x={-off} y={BH / 2 + fs * .36} fill="#000" transform={`skewX(-14) translate(${BH * .25} 0)`}
              style={{fontFamily: font, fontSize: fs, fontVariationSettings: "'wght' 900, 'BEVL' 100", letterSpacing: fs * .04}}>{b.txt.repeat(14)}</text>
          </mask></defs>
          <rect x={0} y={0} width={BW} height={BH} fill={b.col} opacity={b.op} mask={`url(#${id})`} />
          {b.edge && <><rect x={0} y={-b.edge * u * 1.6} width={BW} height={b.edge * u} fill={b.col} opacity={b.op * .8} /><rect x={0} y={BH + b.edge * u * .6} width={BW} height={b.edge * u} fill={b.col} opacity={b.op * .8} /></>}
        </svg>);
      })}
      {/* ③ 细黑带 + 拉开的小字 */}
      <div style={{position: 'absolute', left: -w * 1.2 + (1 - stripIn) * w * 2.4, top: h * .19, width: w * 2.4, height: 5.2 * u, overflow: 'hidden', background: '#24470a'}}>
        <div style={{position: 'absolute', left: 0, top: .55 * u}}>{line('S U M E R U   P O S T   ✦   C O M M E M O R A T I V E   S T A M P S   ✦   ', 3.4, travel(-18), {color: '#eef7d6', fontVariationSettings: "'wght' 800, 'BEVL' 100", letterSpacing: 1.2 * u}, 10)}</div>
      </div>
    </div>
    {/* ⑤ 小装饰 */}
    <div style={{position: 'absolute', inset: 0, opacity: fadeIn}}>{marks}</div>
    <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(75% 55% at 50% 50%, rgba(0,0,0,0) 45%, rgba(18,45,0,.35) 100%)'}} />
  </div>);
}

const NS = 46, PHI = -35 * Math.PI / 180;          // 揭的方向：从右下角往左上斜着揭（横带沿这个方向排）
export function SheetScene({sh, t, L, H, w, h, slug, pid = 0}: {sh: Sheet3D; t: number; L: number; H: number; w: number; h: number; slug: string; pid?: number}) {
  if (t < sh.t_in - .03 || t > sh.t_fill + sh.fade) return null;
  const u = w / L; const img = (n: string) => staticFile(`${slug}/img/${n}`);
  const P = sheetPose(sh, t); const cx = w / 2, cy = h / 2;
  const [bx0, by0, bx1, by1] = sh.sheet_box; const [px0, py0, px1, py1] = sh.pm_box;
  const [x0, y0, x1, y1] = sh.tear_box; const SW = (x1 - x0) * u, SH = (y1 - y0) * u;
  const [ax0, ay0, ax1, ay1] = sh.art; const k = L / (ax1 - ax0);
  const Wb = SW * Math.abs(Math.cos(PHI)) + SH * Math.abs(Math.sin(PHI)), Hb = SW * Math.abs(Math.sin(PHI)) + SH * Math.abs(Math.cos(PHI));
  // ---- 第四枚的运动：引擎 tear_sim.py 逐帧算好（揭、揭下后弹簧放松、飘、翻、落），这里只插值 ----
  const tt = t - sh.t0; const sim = sh.sim!; const R = simAt(sim, tt);
  const [X, Y, Zt, S, rz, ry, wB, lift, oyU, ozU] = R; const NS_ = sim.N;
  const hs = Hb / NS_; const ang = R.slice(10, 10 + NS_); const ys = [oyU * u]; const zs = [ozU * u];
  for (let i = 0; i < NS_; i++) { ys.push(ys[i] + hs * Math.cos(ang[i])); zs.push(zs[i] + hs * Math.sin(ang[i])); }
  const C2 = [SW / 2, SH / 2];
  const op = 1 - clamp((t - sh.t_fill) / sh.fade);
  // ---- 版张上的东西 ----
  const eS = clamp((t - sh.t_shine) / .9); const ePm = clamp((t - sh.t_pm) / .45);
  const pmS = 1 + .7 * (1 - E.out(ePm)); const pmO = ePm > 0 ? E.soft(clamp(ePm * 1.6)) : 0;
  const abs = (x: number, y: number, ww: number, hh: number): React.CSSProperties => ({position: 'absolute', left: x, top: y, width: ww, height: hh});
  const paperBack = `repeating-linear-gradient(45deg, rgba(150,138,80,.08) 0 ${.18 * u}px, rgba(0,0,0,0) ${.18 * u}px ${1.6 * u}px), repeating-linear-gradient(-45deg, rgba(150,138,80,.08) 0 ${.18 * u}px, rgba(0,0,0,0) ${.18 * u}px ${1.6 * u}px), radial-gradient(120% 90% at 30% 20%, #fffdf4 0%, #f6f1df 60%, #ece5ca 100%)`;          // 邮票背面：带背胶的奶白纸（细细的菱形背胶纹）
  const msk: React.CSSProperties = {WebkitMaskImage: `url(${img(sh.tear_mask ?? sh.tear)})`, WebkitMaskSize: '100% 100%', WebkitMaskRepeat: 'no-repeat'};          // 遮罩用缩小的外形图（提速）
  const shade = (b: number) => b > 0 ? `rgba(255,255,250,${Math.min(.35, b * 1.6)})` : `rgba(20,45,0,${Math.min(.32, -b * .9)})`;
  return (
    <div style={{...abs(0, 0, w, h), overflow: 'hidden', opacity: op}}>
      <BgType sh={sh} t={t} w={w} h={h} u={u} pid={pid} />
      <div style={{...abs(0, 0, w, h), perspective: `${h * 2.1}px`, perspectiveOrigin: `${cx}px ${cy}px`}}>
        <div style={{...abs(0, 0, w, h), transformStyle: 'preserve-3d', transformOrigin: '0 0', transform: poseCss(P, cx, cy, u)}}>
          <div style={{...abs(bx0 * u, by0 * u, (bx1 - bx0) * u, (by1 - by0) * u), background: 'rgba(30,70,0,.45)', filter: `blur(${2.2 * u}px)`, transform: `translate(${1.4 * u}px, ${2.6 * u}px)`, borderRadius: 1.2 * u}} />
          <img src={img(sh.sheet)} style={abs(bx0 * u, by0 * u, (bx1 - bx0) * u, (by1 - by0) * u)} />
          {eS > 0 && eS < 1 && <div style={{...abs(bx0 * u, by0 * u, (bx1 - bx0) * u, (by1 - by0) * u), WebkitMaskImage: `url(${img(sh.sheet)})`, WebkitMaskSize: '100% 100%',
            background: `linear-gradient(105deg, rgba(255,255,255,0) ${-40 + eS * 160}%, rgba(255,255,250,.55) ${-28 + eS * 160}%, rgba(255,255,255,0) ${-16 + eS * 160}%)`}} />}
          {pmO > 0 && <img src={img(sh.pm)} style={{...abs(px0 * u, py0 * u, (px1 - px0) * u, (py1 - py0) * u), opacity: pmO, transform: `scale(${pmS}) rotate(${-8 * (1 - E.out(ePm))}deg)`}} />}
          {lift > .01 && <div style={{...abs(x0 * u, y0 * u, SW, SH), background: 'rgba(20,55,0,.6)', filter: `blur(${(1 + 4 * lift) * u}px)`, opacity: .6 * Math.min(1, lift * 2),
            transform: `translate(${(1 + 5 * lift) * u}px, ${(2 + 8 * lift) * u}px) rotate(${4 * lift}deg)`}} />}
        </div>
        <div style={{...abs(0, 0, w, h), transformStyle: 'preserve-3d', transformOrigin: '0 0', transform: poseCss(blendPose(P, wB), cx, cy, u)}}>
          <div style={{...abs(0, 0, SW, SH), transformStyle: 'preserve-3d', transformOrigin: `${C2[0]}px ${C2[1]}px`,
            transform: `translate3d(${(x0 + X) * u}px, ${(y0 + Y) * u}px, ${Zt * u}px) rotateZ(${rz}deg) rotateY(${ry}deg) scale(${S})`}}>
            {tt <= 0 && <img src={img(sh.tear)} style={abs(0, 0, SW, SH)} />}          {/* 揭之前它就是平的一张，不用切条（提速） */}
            {tt > 0 && <div style={{...abs(SW / 2 - Wb / 2, SH / 2 - Hb / 2, Wb, Hb), transformStyle: 'preserve-3d', transformOrigin: '50% 50%', transform: `rotateZ(${PHI}rad)`}}>
              {ang.map((th, i) => {
                const dot = .62 * Math.sin(th) + .78 * Math.cos(th); const bl = dot / .78 - 1;   // 光从上前方来：转向光的更亮，背光的更暗
                const inner = (sgn: number): React.CSSProperties => ({...abs(Wb / 2 - SW / 2, Hb / 2 - i * hs - SH / 2, SW, SH), transformOrigin: '50% 50%', transform: `rotate(${-sgn * PHI}rad)`});
                return (
                  <div key={i} style={{...abs(0, 0, Wb, hs + 1.2), transformOrigin: '50% 0 0', transformStyle: 'preserve-3d', transform: `translate3d(0px, ${ys[i]}px, ${zs[i]}px) rotateX(${th}rad)`}}>
                    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', backfaceVisibility: 'hidden'}}>
                      <div style={inner(1)}><img src={img(sh.tear)} style={abs(0, 0, SW, SH)} />{Math.abs(bl) > .02 && <div style={{position: 'absolute', inset: 0, background: shade(bl), ...msk}} />}</div>
                    </div>
                    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', backfaceVisibility: 'hidden', transform: 'rotateY(180deg)'}}>
                      <div style={inner(-1)}><div style={{position: 'absolute', inset: 0, background: paperBack, ...msk}} /><div style={{position: 'absolute', inset: 0, background: shade(bl * .6), ...msk}} /></div>
                    </div>
                  </div>);
              })}
            </div>}
          </div>
        </div>
      </div>
    </div>);
}

// 多比例 / 长卷：一条视频里放一块或几块场景（public/v3/manifest.json 每条一个合成）。长卷切成「邮票联张」：每张一套完整 15 秒、依次错开，
// 张与张之间画邮票齿孔
type Panel = {slug: string; x: number; w: number; t_off: number};
export type StripSpec = {id: string; title?: string; W_px: number; H_px: number; fps: number; dur: number; panels: Panel[]; perf?: boolean};
function Perf({x, H}: {x: number; H: number}) {
  const bw = H * .032, gap = H * .036, r = H * .0105; const n = Math.ceil(H / gap) + 1;
  return (<g><rect x={x - bw / 2} y={-2} width={bw} height={H + 4} fill="#fbfdf0" />
    <line x1={x - bw / 2} y1={0} x2={x - bw / 2} y2={H} stroke="#cfe6a0" strokeWidth={H * .002} /><line x1={x + bw / 2} y1={0} x2={x + bw / 2} y2={H} stroke="#cfe6a0" strokeWidth={H * .002} />
    {Array.from({length: n}).map((_, i) => <circle key={i} cx={x} cy={i * gap + gap * .25} r={r} fill="#7fb51a" opacity={.85} />)}</g>);
}
export const Strip: React.FC<{spec: StripSpec}> = ({spec}) => {
  const frame = useCurrentFrame(); const {fps, width: VW, height: VH} = useVideoConfig();
  const [scenes, setScenes] = useState<Record<string, Scene2> | null>(null);
  const [handle] = useState(() => delayRender('载入场景'));
  useEffect(() => {
    const slugs = Array.from(new Set(spec.panels.map((p) => p.slug)));
    Promise.all(slugs.map((s_) => fetch(staticFile(`${s_}/scene.json`)).then((r) => r.json()).then((j) => [s_, j] as [string, Scene2])))
      .then((arr) => { setScenes(Object.fromEntries(arr)); continueRender(handle); });
  }, [spec, handle]);
  if (!scenes) return null;
  const tg = frame / fps;
  return (<AbsoluteFill style={{background: CREAM}}>
  {spec.panels.map((p, i) => { const sc = scenes[p.slug]; if (!sc.sheet3d) return null; const t = mod(tg + p.t_off, sc.dur);
    const px0 = Math.round(p.x * VW), pw = Math.round((p.x + p.w) * VW) - px0;
    return <div key={'s3' + i} style={{position: 'absolute', left: px0, top: 0, width: pw, height: VH}}><SheetScene sh={sc.sheet3d} t={t} L={sc.L} H={sc.H} w={pw} h={VH} slug={p.slug} pid={i} /></div>; })}
  <svg width={VW} height={VH} style={{position: 'absolute', left: 0, top: 0}}>
    {spec.panels.map((p, i) => { const sc = scenes[p.slug]; const t = mod(tg + p.t_off, sc.dur);
      return <Scene2Svg key={i} scene={sc} slug={p.slug} t={t} x={Math.round(p.x * VW)} w={Math.round((p.x + p.w) * VW) - Math.round(p.x * VW)} h={VH} pfx={`p${i}_`} />; })}
    {spec.perf && spec.panels.slice(1).map((p, i) => <Perf key={i} x={Math.round(p.x * VW)} H={VH} />)}
  </svg>
  {spec.panels.map((p, i) => { const sc = scenes[p.slug]; if (!sc.tear) return null; const t = mod(tg + p.t_off, sc.dur);
    const px0 = Math.round(p.x * VW), pw = Math.round((p.x + p.w) * VW) - px0;
    return <div key={'tr' + i} style={{position: 'absolute', left: px0, top: 0, width: pw, height: VH}}><TearOverlay tear={sc.tear} t={t} L={sc.L} H={sc.H} w={pw} h={VH} slug={p.slug} /></div>; })}
  </AbsoluteFill>);
};
