// 长沙大屏动效播放器 v2：场景由 引擎/cs.py 的 export() 生成（python3 cs.py 导出 国金 600），这里只按参数播放。
// 分镜见 ../分镜_v2.md：A 抬头特写 → 云擦 → B 旅行箱出发 → 圆泡群 → C 总构图（停住，8.0 s 标题波浪、10.2 s 纸飞机横穿）→ 锯齿擦屏接回开头。
import React, {useEffect, useLayoutEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, Easing, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

type Idle = {kind: string; amp?: number; per?: number; ph?: number; speed?: number; px?: number; py?: number; bob?: number} | null;
type Anim = {
  enter: string; t: number; dur: number; par: number; idle?: Idle;
  dx?: number; dy?: number; s0?: number; rot0?: number; fade?: boolean; ghost?: boolean;
  bump?: {t: number; dur: number; amp: number}; out_t?: number; out_dur?: number; y0?: number; amp?: number;
  sx?: number; sy?: number; qx?: number; qy?: number; ox?: number; oy?: number; spin?: number; cx?: number; cy?: number; rmax?: number;
};
type Item = {id: string; role: string; x: number | null; y: number | null; a: Anim; svg: string; k?: number | null; r?: number | null};
type Cam = {t0: number; t1: number; s0: number; s1: number; x0: number; x1: number} | null;
type Shot = {name: string; t0: number; t1: number; cam: Cam; items: Item[]};
export type Scene = {key: string; L: number; H: number; W_px: number; H_px: number; fps: number; dur: number; defs: string; rows: number; seq?: Record<string, number>;
  wipes: {cloud: [number, number]; zig_in: [number, number]; zig_out: [number, number]}; shots: Shot[]};

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const outCubic = (e: number) => 1 - Math.pow(1 - e, 3);
const outExpo = (e: number) => (e >= 1 ? 1 : 1 - Math.pow(2, -10 * e));
const inOutCubic = (e: number) => (e < .5 ? 4 * e * e * e : 1 - Math.pow(-2 * e + 2, 3) / 2);
const inCubic = (e: number) => e * e * e;
const outBack = (e: number, k = 1.70158) => 1 + (k + 1) * Math.pow(e - 1, 3) + k * Math.pow(e - 1, 2);
const TAU = Math.PI * 2;
const CREAM = '#f6fbe6';
// v4 缓动（用户：整体曲线更非线性、更优雅，但不是都慢）：入场快起长拖尾，擦屏两头慢中间快，镜头像呼吸
const E = {
  out: Easing.bezier(.16, 1, .3, 1),          // 入场：前 25% 走完 80%，后面慢慢落定
  soft: Easing.bezier(.22, 1, .36, 1),        // 次要元素
  inOut: Easing.bezier(.65, 0, .35, 1),
  wipe: Easing.bezier(.83, 0, .17, 1),        // 擦屏：慢起 → 一闪而过 → 慢收
  away: Easing.bezier(.5, 0, .75, .25),       // 离场：慢慢加速
  cam: Easing.bezier(.45, 0, .55, 1),
};
// 带一点回弹但很快稳住（比 outBack 更收敛）
const settle = (e: number, k = .12) => (e >= 1 ? 1 : E.out(e) + k * Math.sin(Math.PI * Math.min(1, e * 1.6)) * Math.pow(1 - e, 2));
const bez = (a: number, b: number, c: number, u: number) => (1 - u) * (1 - u) * a + 2 * (1 - u) * u * b + u * u * c;

type St = {tf: string; op: number; clip?: number};
function state(it: Item, t: number, sc: Scene, cam: Cam): St {
  const a = it.a; const x = it.x ?? sc.L / 2; const y = it.y ?? sc.H / 2;
  const e = a.dur > 0 ? clamp((t - a.t) / a.dur) : 1;
  let tx = 0, ty = 0, s = 1, sx = 1, sy = 1, rot = 0, op = 1, clip: number | undefined;
  let ox = x, oy = y;
  switch (a.enter) {
    case 'fade': op = E.soft(e); break;
    case 'drop': { const k = 1 - Math.exp(-5 * e) * Math.cos(9 * e); ty = (a.dy ?? -12) * (1 - (e >= 1 ? 1 : k)); op = clamp(e * 4); break; }
    case 'pop': {
      const s0 = a.s0 ?? 0; const k = s0 > 1 ? E.out(e) : settle(e, .18);
      s = s0 + (1 - s0) * k;
      ty = (a.dy ?? 0) * (1 - E.out(e));
      rot = (a.rot0 ?? 0) * (1 - E.out(e));
      op = a.fade ? E.soft(clamp(e * 1.6)) : (e > 0 ? 1 : 0);
      break;
    }
    case 'rise': { const k = E.out(e); ty = (a.dy ?? 60) * (1 - k); s = 1 + .035 * (1 - k); op = clamp(e * 5); break; }
    case 'slide': { const k = E.out(e); tx = (a.dx ?? 0) * (1 - k); ty = (a.dy ?? 0) * (1 - k); rot = -5 * (1 - k) * (1 - k); op = e > 0 ? 1 : 0; break; }
    case 'spin': op = E.soft(e); rot = -40 * (1 - E.out(e)); s = .7 + .3 * E.out(e); break;
    case 'reveal': clip = E.inOut(e); op = e > 0 ? 1 : 0; break;
    case 'wipe': clip = E.inOut(e); op = e > 0 ? 1 : 0; break;
    case 'unroll': sx = Math.max(.001, settle(e, .2)); op = e > 0 ? 1 : 0; break;
    case 'grow': sy = Math.max(.001, settle(e, .25)); sx = .7 + .3 * E.out(e); op = e > 0 ? 1 : 0; break;
    case 'swarm': {
      // 沿二次曲线从下方 / 两侧飘到位，停一下，再从标题那里往外散开、往上浮、缩小
      const ein = E.out(e);
      const eo = E.away(clamp((t - (a.out_t ?? 99)) / (a.out_dur ?? .9)));
      tx = bez(a.sx ?? 0, a.qx ?? 0, 0, ein) + (a.ox ?? 0) * eo;
      ty = bez(a.sy ?? 0, a.qy ?? 0, 0, ein) + (a.oy ?? 0) * eo + .8 * Math.sin(TAU * (t / 1.7) + x * .07);
      rot = (a.spin ?? 0) * eo;
      s = (.55 + .45 * settle(e, .15)) * (1 - .45 * eo);
      op = e > 0 ? 1 - clamp((eo - .7) / .3) : 0;
      break;
    }
    default: break;
  }
  if (a.bump) { const eb = clamp((t - a.bump.t) / a.bump.dur); if (eb > 0 && eb < 1) { s *= 1 + a.bump.amp * Math.sin(Math.PI * E.out(eb)) * (1 - eb); ty -= 2.2 * a.bump.amp * 10 * Math.sin(Math.PI * eb) * (1 - eb); } }
  const idle = a.idle; const w = clamp((t - a.t - a.dur) / .6);
  if (idle) {
    const per = idle.per ?? 3, ph = idle.ph ?? 0, amp = idle.amp ?? 1;
    if (idle.kind === 'drift') tx += (idle.speed ?? 2) * t;
    if (w > 0) {
      if (idle.kind === 'bob') ty += w * amp * Math.sin(TAU * t / per + ph);
      if (idle.kind === 'breathe') s *= 1 + w * amp * Math.sin(TAU * t / per + ph);
      if (idle.kind === 'twinkle') { s *= 1 + w * (.22 * Math.sin(TAU * t / per + ph)); rot += w * 8 * Math.sin(TAU * t / per + ph); }
      if (idle.kind === 'rotate') rot += (idle.speed ?? 3) * (t - a.t - a.dur);
      if (idle.kind === 'sway') { rot += w * amp * Math.sin(TAU * t / per + ph + x * .05); ox = idle.px ?? x; oy = idle.py ?? y; }
      if (idle.kind === 'rock') { rot += w * amp * Math.sin(TAU * t / per + ph); ty += w * (idle.bob ?? 0) * Math.sin(2 * TAU * t / per + ph + .6); ox = idle.px ?? x; oy = idle.py ?? y; }
    }
  }
  let camS = 1, camX = 0;
  if (cam) { const c = E.cam(clamp((t - cam.t0) / (cam.t1 - cam.t0))); camS = 1 + (cam.s0 - 1 + (cam.s1 - cam.s0) * c) * a.par; camX = (cam.x0 + (cam.x1 - cam.x0) * c) * a.par; }
  const cx = sc.L / 2, cy = sc.H / 2;
  const tf = `translate(${cx} ${cy}) scale(${camS}) translate(${-cx + camX} ${-cy}) translate(${tx} ${ty}) translate(${ox} ${oy}) rotate(${rot}) scale(${s * sx} ${s * sy}) translate(${-ox} ${-oy})`;
  return {tf, op, clip};
}

// 序列帧人物：每帧换一张图，等这张图真的加载完再让 Remotion 截图（并行渲染时不等会出空帧）
const SeqImage: React.FC<{href: string; x: number; y: number; w: number; h: number}> = ({href, x, y, w, h}) => {
  const ref = useRef<number | null>(null);
  useLayoutEffect(() => {
    const id = delayRender('序列帧 ' + href); ref.current = id;
    const im = new Image(); let done = false;
    const fin = () => { if (!done) { done = true; continueRender(id); } };
    im.onload = () => { im.decode().then(fin, fin); }; im.onerror = fin; im.src = href;
    const tm = setTimeout(fin, 8000);
    return () => { clearTimeout(tm); fin(); };
  }, [href]);
  return <image href={href} x={x} y={y} width={w} height={h} preserveAspectRatio="none" />;
};
const SEQ_RE = /^<image href="([^"]+)" x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"/;
const seqEl = (svg: string, key: string | number) => {
  const m = svg.match(SEQ_RE); if (!m) return null;
  return <SeqImage key={key} href={m[1]} x={+m[2]} y={+m[3]} w={+m[4]} h={+m[5]} />;
};

// 纸飞机横穿：沿波浪线从左飞到右，身后画出虚线
function Flyby({it, t, sc}: {it: Item; t: number; sc: Scene}) {
  const a = it.a; const e = clamp((t - a.t) / a.dur); if (e <= 0 || e >= 1) return null;
  const L = sc.L; const y0 = a.y0 ?? 26, amp = a.amp ?? 8;
  const P = (u: number) => { const x = -20 + (L + 40) * u; return [x, y0 + amp * Math.sin(u * TAU * 1.5)]; };
  const u = E.inOut(e); const [x, y] = P(u); const [x2, y2] = P(Math.min(1, u + .002));
  const ang = Math.atan2(y2 - y, x2 - x) * 180 / Math.PI;
  const tail = Math.max(0, u - .35); const pts: string[] = [];
  for (let k = 0; k <= 60; k++) { const uu = tail + (u - tail) * k / 60; const [px, py] = P(uu); pts.push(`${px},${py}`); }
  return (
    <g>
      <polyline points={pts.join(' ')} fill="none" stroke="#ffffff" strokeWidth={.7} strokeDasharray="1.8 1.4" strokeLinecap="round" opacity={.9} />
      <g transform={`translate(${x} ${y}) rotate(${ang})`} dangerouslySetInnerHTML={{__html: it.svg}} />
    </g>
  );
}

function useImages(urls: string[]) {
  const [handle] = useState(() => delayRender('预加载图片'));
  useEffect(() => {
    Promise.all(urls.map((u) => new Promise<void>((res) => { const im = new Image(); im.onload = () => res(); im.onerror = () => res(); im.src = u; })))
      .then(() => continueRender(handle));
  }, [handle, urls]);
}

// 锯齿边（带一点斜度）：x = 边的位置，dir = 1 往右盖 / -1
function zigEdge(X: number, H: number, tooth: number, slant: number) {
  const pts: string[] = []; const n = Math.ceil((H + 20) / tooth);
  for (let i = 0; i <= n; i++) { const yy = -10 + i * tooth; pts.push(`${X + (i % 2 ? tooth * .9 : 0) + (yy - H / 2) * slant},${yy}`); }
  return pts;
}

export const Screen: React.FC<{scene: Scene; slug: string}> = ({scene, slug}) => {
  const frame = useCurrentFrame(); const {fps, width: VW, height: VH} = useVideoConfig(); const t = (frame / fps) % scene.dur;
  const shots = useMemo(() => scene.shots.map((sh) => ({...sh, items: sh.items.map((it) => ({...it, svg: it.svg.replace(/@@IMG@@\/([^"]+)/g, (_m, p) => staticFile(`${slug}/img/${p}`)).replace(/@@SEQ@@/g, staticFile('_seq/'))}))})), [scene, slug]);
  // 序列帧：每个文件夹 n 帧 = 4 秒一循环（30fps 烘的 120 帧，60fps 烘的 240 帧）
  const seqN = (dir: string) => scene.seq?.[dir] ?? 120;
  const seqSwap = (svg: string) => svg.replace(/(_seq\/([^/"]+)\/)0000\.png/g, (_m, pre, dir) => pre + String(Math.floor(t * seqN(dir) / 4 + 1e-6) % seqN(dir)).padStart(4, '0') + '.png');
  const urls = useMemo(() => {
    const u = new Set<string>();
    shots.forEach((sh) => sh.items.forEach((it) => Array.from(it.svg.matchAll(/href="([^"]+\.png)"/g)).forEach((m) => {
      const sm = m[1].match(/_seq\/([^/]+)\/0000\.png$/);
      if (sm) for (let k = 0; k < (scene.seq?.[sm[1]] ?? 120); k++) u.add(m[1].replace('0000.png', String(k).padStart(4, '0') + '.png'));
      else u.add(m[1]);
    })));
    return Array.from(u);
  }, [shots, scene.seq]);
  useImages(urls);
  const {L, H} = scene; const W = scene.wipes;
  // 云擦：一块奶白大云从左往右横扫，云的中线左边是下一个镜头
  const ec = clamp((t - W.cloud[0]) / W.cloud[1]); const cloudR = H * .62;
  const cloudX = -cloudR * 1.6 + (L + cloudR * 3.2) * E.wipe(ec);
  const cloudOn = ec > 0 && ec < 1;
  const cloudShape = (() => {
    const bumps = [[0, 0, 1], [-.55, -.45, .62], [.5, -.5, .58], [-.6, .5, .66], [.55, .55, .6], [0, -.85, .5], [0, .9, .5], [-.95, 0, .5], [.95, .05, .48]];
    return bumps.map(([bx, by, br], i) => <circle key={i} cx={cloudX + bx * cloudR} cy={H / 2 + by * cloudR} r={br * cloudR} />);
  })();
  // 锯齿擦屏：结尾从左往右盖满，开头接着往右扫开
  const tooth = Math.max(5, H * .07), slant = .22, w1 = H * .06, w2 = H * .11, S = H * .5;
  const eOut = E.wipe(clamp((t - W.zig_out[0]) / W.zig_out[1]));
  const eIn = E.wipe(clamp((t - W.zig_in[0]) / W.zig_in[1]));
  const lead = -S - w1 - w2 + (L + 2 * S + w1 + w2) * eOut;
  const trail = -S + (L + 2 * S + w1 + w2) * eIn;
  const coverPoly = (X: number) => `${-2000},-10 ${zigEdge(X, H, tooth, slant).join(' ')} ${-2000},${H + 10}`;
  const revealPoly = (X: number) => `${L + 2000},-10 ${zigEdge(X, H, tooth, slant).join(' ')} ${L + 2000},${H + 10}`;
  return (
    <AbsoluteFill style={{background: CREAM}}>
      <svg width={VW} height={VH} viewBox={`0 0 ${L} ${H}`} preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
        <defs dangerouslySetInnerHTML={{__html: scene.defs}} />
        <clipPath id="cloudclip"><rect x={-2000} y={-20} width={2000 + cloudX} height={H + 40} /></clipPath>
        {shots.map((sh) => {
          if (t < sh.t0 || t > sh.t1) return null;
          const body = sh.items.map((it0) => { let it = it0;
            if (it.role === 'flyby') return <Flyby key={it.id} it={it} t={t} sc={scene} />;
            if (it.role === 'cover') {
              const a = it.a; const ei = E.soft(clamp((t - a.t) / a.dur)); if (ei <= 0) return null;
              const eo = E.out(clamp((t - (a.out_t ?? 99)) / (a.out_dur ?? .8))); if (eo >= 1) return null;
              const R = (a.rmax ?? L) * eo; const cx0 = a.cx ?? L / 2, cy0 = a.cy ?? H / 2;
              const d = `M-30,-10 H${L + 30} V${H + 10} H-30 Z ` + (R > 0 ? `M${cx0 - R},${cy0} a${R},${R} 0 1 0 ${2 * R},0 a${R},${R} 0 1 0 ${-2 * R},0 Z` : '');
              return <path key={it.id} d={d} fill={CREAM} fillRule="evenodd" opacity={ei} />;
            }
            const st = state(it, t, scene, sh.cam);
            if (st.op <= 0.001) return null;
            if (it.svg.includes('/_seq/')) it = {...it, svg: seqSwap(it.svg)};
            const isSeq = it.svg.includes('/_seq/');
            const inner = isSeq ? <g transform={st.tf} opacity={st.op}>{seqEl(it.svg, 'i')}</g> : <g transform={st.tf} opacity={st.op} dangerouslySetInnerHTML={{__html: it.svg}} />;
            const ghosts: React.ReactNode[] = [];
            if (it.a.ghost) {
              const e = (t - it.a.t) / it.a.dur;
              if (e > 0 && e < .45) [1, 2].forEach((g) => { const sg = state(it, t - g / 60, scene, sh.cam); ghosts.push(isSeq ? <g key={g} transform={sg.tf} opacity={.32 / g}>{seqEl(it.svg, g)}</g> : <g key={g} transform={sg.tf} opacity={.32 / g} dangerouslySetInnerHTML={{__html: it.svg}} />); });
            }
            if (st.clip !== undefined && st.clip < 1) {
              const full = it.a.enter === 'wipe'; const x0 = full ? -20 : (it.x ?? 0) - 52; const ww = full ? L + 40 : 104;
              return (
                <g key={it.id}>
                  <clipPath id={`cl_${it.id}`}><rect x={full ? L + 20 - ww * st.clip : x0} y={-10} width={ww * st.clip} height={H + 20} /></clipPath>
                  <g clipPath={`url(#cl_${it.id})`}>{inner}</g>
                </g>
              );
            }
            return <g key={it.id}>{ghosts}{inner}</g>;
          });
          const clipB = sh.name === 'B' && cloudOn;
          return <g key={sh.name} clipPath={clipB ? 'url(#cloudclip)' : undefined}>{body}</g>;
        })}
        {cloudOn && (
          <g>
            <g fill="#e3f1c0" transform="translate(2 3)">{cloudShape}</g>
            <g fill="#fbfdf0">{cloudShape}</g>
          </g>
        )}
        {eOut > 0 && (
          <g>
            <polygon points={coverPoly(lead + w1 + w2)} fill="#5f9a0b" />
            <polygon points={coverPoly(lead + w2)} fill="#a6d236" />
            <polygon points={coverPoly(lead)} fill="#fbfdf0" />
          </g>
        )}
        {eIn < 1 && (
          <g>
            <polygon points={revealPoly(trail)} fill="#5f9a0b" />
            <polygon points={revealPoly(trail + w1)} fill="#a6d236" />
            <polygon points={revealPoly(trail + w1 + w2)} fill="#fbfdf0" />
          </g>
        )}
      </svg>
    </AbsoluteFill>
  );
};
