// 04 启程 · 第八版（用户 10-25 深夜，原话见 04_视觉/视觉语言/v3/延伸/旅行包装/22_逐段意见_1025深夜.md 的 02 节）。合成名沿用 A1-Switch7。
//   · 开头也是锚点：须弥夜里的传送锚点激活、蓄力、光柱冲天、整屏转白（复用 A1-Depart 第 94–174 帧）；结尾锚点的光柱落在什刹海上，白光盖满接 03（03 一开头就是锚点落地）。
//   · 地图全换成生成插画（Codex 照官方无标注地图、提瓦特渲染、EPIC 地球、MODIS 华北、OSM 北京转绘，图在 public/v3x/switch8/，出处见 打磨/codex_02_第八轮/）：
//     须弥城 → 须弥 → 提瓦特星球 →（跃迁约 1 秒）→ 地球 →（穿云）→ 华北 → 北京。须弥两级照官方地图的配色，玩家一眼认得出。
//   · 层与层的衔接照 GTA 实录拆出来的做（G1_GTA切换实录，城市切换 PC 1080p60）：一帧硬切；新画面先失焦发虚、带一道重影、过曝泛光，
//     约 16 帧里对上焦、曝光回落；切的那一下镜头往外弹一点；整段一直压着冷色调和暗角（GTA 切换时偏蓝），到地球以后染上纳西妲的绿（GTA 到达时染目标角色的颜色）。
//     切和切之间几乎不动，只极慢地漂。
//   · 提瓦特停约 1.7 秒（GTA 在这里等加载），星球几乎不转，背后星空三层视差慢慢浮动；跃迁 1 秒：蓄力 → 爆发 → 高速（星星拉成带头的长光）→ 急刹，地球砸进来。
//   · 不再往下扎放大（用户：GTA 的放大是放到人物身上，我们没有这个）：北京停住，锚点的光柱落下来。
import React from 'react';
import {AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {V, rand} from '../../travel/kit';
import {mix} from '../svg/style';
import {Depart} from '../anchor/Depart';
import {CUT8, SWITCH8_FRAMES} from './switch8Timeline';

export {SWITCH8_FRAMES};
const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ss = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t); };
const SRC = (n: string) => staticFile(`v3x/switch8/${n}.png`);
const SPACE = mix(V.ink, '#0b1200', .55);
/** 插画是 1672 × 941，铺满 1920 × 1080 要放大 1.148 倍；星球的圆心、半径（插画像素，量出来的） */
const IMG_K = 1920 / 1672;
/** 北京那张插画里什刹海（前海东岸）的位置（铺满 1920 × 1080 后的像素）：光柱落在这里 */
const BJ_LAND = {x: 928, y: 428};
const BEAM = '#f4ffd8';
const PLANET = {teyvat: {cx: 825, cy: 457, r: 409}, earth: {cx: 826.5, cy: 455.5, r: 393.5}};
// 第十轮（用户：「风格还不对，需要 codex 生成扁平风格的」→「这个还需要大幅简化」→「似乎有点简化过头了，能中间一些吗」「提瓦特星球需要增加阴影区」
//   「中间那个地图范围有点太大了，只需要大致包括须弥的范围」）：六张换成第三版「适中」插画（打磨/codex_05_适中/；扁平版留在 switch8/_r10a/），圆心半径重新量过

// ───────── GTA 式切点：t = 切过去多少帧 ─────────
const cutFx = (t: number) => ({
  blur: t < 0 ? 0 : 9 * Math.exp(-t / 5.5),                 // 失焦，约 16 帧对上焦
  ghost: t < 0 ? 0 : .38 * Math.exp(-t / 6),                // 重影
  ghostD: 26 * Math.exp(-t / 7),
  bloom: t < 0 ? 0 : .75 * Math.exp(-t / 8),                // 过曝泛光
  flash: t < 0 || t > 16 ? 0 : .5 * (1 - t / 16) ** 2,      // 一下提亮
  kick: t < 0 || t > 12 ? 0 : .03 * (1 - t / 12) ** 2,      // 往外弹一点
});
/** 一级画面加上切点效果：主图（失焦）+ 重影 + 泛光 */
const CutLayer: React.FC<{t: number; children: React.ReactNode; zoom?: number; origin?: string}> = ({t, children, zoom = 1, origin = '960px 540px'}) => {
  const e = cutFx(t);
  const base: React.CSSProperties = {position: 'absolute', inset: 0, transformOrigin: origin, transform: `scale(${zoom * (1 + e.kick)})`};
  return (
    <>
      <div style={{...base, filter: e.blur > .3 ? `blur(${e.blur}px)` : undefined}}>{children}</div>
      {e.ghost > .01 && <div style={{...base, transform: `${base.transform} translate(${e.ghostD}px, ${-e.ghostD * .55}px)`, opacity: e.ghost, filter: `blur(${2 + e.blur}px)`}}>{children}</div>}
      {e.bloom > .01 && <div style={{...base, opacity: e.bloom, mixBlendMode: 'screen', filter: 'blur(26px) brightness(1.7)'}}>{children}</div>}
    </>
  );
};
const Pic: React.FC<{n: string}> = ({n}) => <Img src={SRC(n)} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />;
/** 两层薄云往两边慢慢漂（视差）。u = 这一级走了多少（0 → 1）；k = 云的大小（高空的级别小一点）。
 *  第十一轮（用户：「两级须弥地图加云层」）：须弥城、须弥两级也加上，和北京那级同一套 */
const Clouds: React.FC<{u: number; k?: number; o?: number}> = ({u, k = 1, o = 1}) => (
  <>
    <div style={{position: 'absolute', inset: 0, transform: `translate(${-60 * u}px, ${-20 * u}px) scale(${1.15 * k})`, opacity: .9 * o}}><Pic n="clouds_thin" /></div>
    <div style={{position: 'absolute', inset: 0, transform: `translate(${90 * u}px, ${30 * u}px) scale(${1.35 * k}) rotate(180deg)`, opacity: .5 * o}}><Pic n="clouds_thin" /></div>
  </>
);

// ───────── 星空：三层远近，视差浮动；跃迁时拉成带头的长光 ─────────
const STARS = [{n: 420, k: .2, r: 1.4, o: .55}, {n: 170, k: .55, r: 2.2, o: .8}, {n: 48, k: 1, r: 3.4, o: 1}].map((L, j) =>
  Array.from({length: L.n}, (_, i) => ({x: rand(j * 1000 + i) * 3840 - 960, y: rand(j * 1000 + i + 500) * 1180 - 50, tw: rand(j * 7 + i * 3), ...L})));
const Stars: React.FC<{shift: number; len: number; f: number; drift: [number, number]}> = ({shift, len, f, drift}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
    <defs><linearGradient id="s8-streak" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor={V.cream} stopOpacity={0} /><stop offset=".85" stopColor={V.cream} stopOpacity={.9} /><stop offset="1" stopColor="#ffffff" stopOpacity={1} /></linearGradient></defs>
    {STARS.map((layer) => layer.map((s, i) => {
      const x = (((s.x - shift * s.k + drift[0] * s.k) % 3840) + 3840 * 4) % 3840 - 960, y = s.y + drift[1] * s.k;
      if (x < -60 || x > 1980) return null;
      const l = len * s.k, tw = .7 + .3 * Math.sin(f / 11 + s.tw * 20);
      // 往右飞（世界往左扫）：光头在左、尾巴拖到右边
      return l > 3 ? <rect key={`${s.k}-${i}`} x={x} y={y - s.r * .7} width={l} height={s.r * 1.4} rx={s.r * .7} fill="url(#s8-streak)" opacity={s.o} transform={`rotate(180 ${x + l / 2} ${y})`} />
        : <circle key={`${s.k}-${i}`} cx={x} cy={y} r={s.r} fill={V.cream} opacity={s.o * tw} />;
    }))}
  </svg>
);
/** 星球：插画里那颗球按圆裁出来（插画自己的星空换成我们的三层星空），放在 (x, 540)、缩放 k */
const Planet: React.FC<{n: 'teyvat' | 'earth'; x: number; k?: number; rot?: number}> = ({n, x, k = 1, rot = 0}) => {
  const P = PLANET[n], cx = P.cx * IMG_K, cy = P.cy * IMG_K, r = P.r * IMG_K;
  return (
    <div style={{position: 'absolute', inset: 0, transformOrigin: `${cx}px ${cy}px`, transform: `translate(${x - cx}px, ${540 - cy}px) scale(${k}) rotate(${rot}deg)`}}>
      <div style={{position: 'absolute', inset: 0, clipPath: `circle(${r}px at ${cx}px ${cy}px)`}}><Pic n={n} /></div>
      {/* 第十轮回看（用户：「提瓦特星球需要多一点的云遮挡和阴影（暗一些）」）：插画自己带了云带和右边的暗面，这里再整颗压暗一点——
          光从左上来，往右下的边缘越来越暗 */}
      {n === 'teyvat' && <div style={{position: 'absolute', left: cx - r, top: cy - r, width: 2 * r, height: 2 * r, borderRadius: '50%',
        background: 'radial-gradient(circle at 34% 32%, rgba(16,26,0,0) 0%, rgba(16,26,0,.16) 50%, rgba(16,26,0,.5) 100%)'}} />}
      {/* 大气光一圈（插画边上的光被圆裁掉了，补回来） */}
      <div style={{position: 'absolute', left: cx - r * 1.12, top: cy - r * 1.12, width: r * 2.24, height: r * 2.24, borderRadius: '50%', background: `radial-gradient(closest-side, transparent 87%, ${mix(V.light, V.mid, .4)}55 89.3%, transparent 94%)`}} />
    </div>
  );
};

export const Switch8: React.FC = () => {
  const f = useCurrentFrame(), C = CUT8;
  let body: React.ReactNode = null, t = -1, tint: 'cold' | 'green' | null = null, sat = 1;
  if (f < C.c1) {
    // 开头：须弥夜里的锚点，前 18 帧从黑里显出来，c1 前整屏转白。第十一轮：锚点多停约 1 秒——
    //   原来从 A1-Depart 第 94 帧（已经激活）接进来，现在从第 30 帧（解锁后半：光爬上晶石、上半身浮起、光环张开、涟漪）接，多出来的 64 帧是锚点自己的动作
    return (
      <AbsoluteFill style={{background: '#000'}}>
        <Sequence from={-30}><Depart /></Sequence>
        <AbsoluteFill style={{background: '#000', opacity: 1 - ss(f / 18)}} />
      </AbsoluteFill>
    );
  }
  if (f < C.c2) { t = f - C.c1; tint = 'cold'; sat = .85; body = <CutLayer t={t} zoom={1.03 - .02 * (t / (C.c2 - C.c1))}><Pic n="city" /><Clouds u={t / (C.c2 - C.c1)} /></CutLayer>; }
  else if (f < C.c3) { t = f - C.c2; tint = 'cold'; sat = .75; body = <CutLayer t={t} zoom={1.03 - .02 * (t / (C.c3 - C.c2))}><Pic n="region" /><Clouds u={t / (C.c3 - C.c2)} k={.8} o={.85} /></CutLayer>; }
  else if (f < C.earth) {
    // 提瓦特：停住（星球几乎不转，星空三层慢慢浮动）→ 跃迁（蓄力 8 帧 → 爆发 → 高速 → 急刹，地球砸进来）
    t = f - C.c3; tint = 'cold'; sat = .7;
    const W0 = C.warp, pre = ss((f - W0) / 10), brake = C.earth - 16;
    let shift = 0;
    for (let k = W0; k < f; k++) shift += k < W0 + 10 ? -5 * ss((k - W0) / 10) : k < W0 + 15 ? 300 * ((k - W0 - 10) / 5) ** 1.5 : k < brake ? 300 : 300 * (1 - ss((k - brake) / 16));
    const v = f < W0 ? 0 : f < W0 + 10 ? 0 : f < W0 + 15 ? 300 * ((f - W0 - 10) / 5) ** 1.5 : f < brake ? 300 : 300 * (1 - ss((f - brake) / 16));
    const hold = clamp((f - C.c3) / (W0 - C.c3)), drift: [number, number] = [-90 * ss(hold), 16 * Math.sin(f / 70)];
    const tx = f < W0 ? 960 : 960 - shift * 1.3 + 30 * pre;
    const ex = 960 + 2200 * (1 - ss((f - (brake - 4)) / 18)) ** 2;
    body = (
      <CutLayer t={t}>
        <AbsoluteFill style={{background: SPACE}}>
          <Stars shift={shift} len={Math.max(0, v * 1.4)} f={f} drift={drift} />
          {tx > -1200 && <Planet n="teyvat" x={tx} k={(1 + .02 * hold) * (1 - .04 * pre)} rot={-1.5 * hold} />}
          {f > brake - 10 && <Planet n="earth" x={ex} />}
          {/* 跃迁时一道横的光（镜头光晕） */}
          {v > 20 && <AbsoluteFill style={{background: `linear-gradient(180deg, transparent 44%, ${V.cream}${Math.round(40 * Math.min(1, v / 300)).toString(16).padStart(2, '0')} 50%, transparent 56%)`}} />}
        </AbsoluteFill>
      </CutLayer>
    );
  } else if (f < C.c4) {
    t = f - C.earth; tint = 'green'; sat = .8;
    body = <CutLayer t={t} zoom={1 + .025 * ((f - C.earth) / (C.c4 - C.earth))}><AbsoluteFill style={{background: SPACE}}><Stars shift={0} len={0} f={f} drift={[0, 0]} /><Planet n="earth" x={960} /></AbsoluteFill></CutLayer>;
  } else if (f < C.c5) {
    // 穿云：高空的云层盖在华北上，镜头往下穿（云放大、散开），露出华北
    t = f - C.c4; tint = 'green'; sat = .9;
    const u = (f - C.c4) / (C.c5 - C.c4), cl = ss(t / 30);
    body = (
      <CutLayer t={t} zoom={1.02 + .02 * u}>
        <Pic n="huabei" />
        <div style={{position: 'absolute', inset: 0, transformOrigin: '960px 600px', transform: `scale(${1 + 1.8 * cl})`, opacity: 1 - ss((t - 10) / 22)}}><Pic n="clouds_high" /></div>
      </CutLayer>
    );
  } else {
    // 北京：薄云两层往两边慢慢漂（视差），停住；锚点的光柱从上面落下来，白光盖满
    t = f - C.c5; tint = 'green'; sat = 1;
    const u = (f - C.c5) / (C.white - C.c5);
    body = (
      <CutLayer t={t} zoom={1.02 + .015 * u}>
        <Pic n="beijing" />
        <Clouds u={u} />
      </CutLayer>
    );
  }
  // 冷色调 / 纳西妲的绿 + 暗角（整段压着）。第十轮：插画换成扁平版以后冷色调减半（.32 → .16），不然扁平的绿被压成灰蓝、不像我们的画面
  const tintEl = tint === 'cold' ? <AbsoluteFill style={{background: '#5b7f86', mixBlendMode: 'color', opacity: .16}} /> : tint === 'green' ? <AbsoluteFill style={{background: V.g, mixBlendMode: 'color', opacity: .22 * ss((f - C.earth) / 30)}} /> : null;
  const flash = Math.max(cutFx(f - C.c1).flash, cutFx(f - C.c2).flash, cutFx(f - C.c3).flash, cutFx(f - C.earth).flash * .7, cutFx(f - C.c4).flash, cutFx(f - C.c5).flash);
  // 结尾：锚点的光柱（和锚点自己的光柱同一个画法：两边渐隐的宽光带 + 实心的芯）从画面上方落到什刹海，落地一圈光往外推，光柱变宽，白光铺满
  const beamT = f - C.beam, landAt = 14, z = 1.02 + .015 * clamp((f - C.c5) / (C.white - C.c5));
  const LX = 960 + (BJ_LAND.x - 960) * z, LY = 540 + (BJ_LAND.y - 540) * z;
  const front = beamT < 0 ? -60 : -60 + (LY + 60) * Math.pow(clamp(beamT / landAt), 2);
  const hit = beamT - landAt, bw = hit < 0 ? 1 : 1 + 2.4 * ss(hit / 26);
  const white = hit < 0 ? 0 : ss(hit / (C.white - C.beam - landAt));
  const mark = clamp((beamT + 14) / 14) * (hit < 0 ? 1 : 1 - ss(hit / 8));
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      <AbsoluteFill style={{filter: sat < 1 ? `saturate(${sat})` : undefined}}>{body}</AbsoluteFill>
      {tintEl}
      <AbsoluteFill style={{background: 'radial-gradient(ellipse 75% 70% at 50% 50%, transparent 55%, rgba(8,14,0,.55) 100%)'}} />
      {flash > 0 && <AbsoluteFill style={{background: V.paper, opacity: flash}} />}
      {beamT >= -14 && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
          <defs>
            <linearGradient id="s8-beam" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" stopColor={BEAM} stopOpacity={0} /><stop offset=".3" stopColor={BEAM} stopOpacity={.55} /><stop offset=".5" stopColor={BEAM} stopOpacity={1} />
              <stop offset=".7" stopColor={BEAM} stopOpacity={.55} /><stop offset="1" stopColor={BEAM} stopOpacity={0} />
            </linearGradient>
            <radialGradient id="s8-hit"><stop offset="0" stopColor={BEAM} stopOpacity={1} /><stop offset=".45" stopColor={BEAM} stopOpacity={.6} /><stop offset="1" stopColor={BEAM} stopOpacity={0} /></radialGradient>
          </defs>
          {/* 落点先亮一下：光柱要落在这里 */}
          {mark > 0 && <circle cx={LX} cy={LY} r={10 + 26 * mark + 6 * Math.sin(f / 3)} fill="url(#s8-hit)" opacity={.85 * mark} />}
          {beamT >= 0 && (
            <g>
              <rect x={LX - 70 * bw} y={-60} width={140 * bw} height={front + 60} fill="url(#s8-beam)" style={{filter: 'blur(6px)'}} />
              <rect x={LX - 16 * bw} y={-60} width={32 * bw} height={front + 60} fill={BEAM} />
            </g>
          )}
          {hit >= 0 && (
            <g>
              <ellipse cx={LX} cy={LY} rx={140 + 1100 * ss(hit / 30)} ry={(140 + 1100 * ss(hit / 30)) * .82} fill="url(#s8-hit)" opacity={.9} />
              {[0, 6, 12].map((d) => { const u = clamp((hit - d) / 26); return u > 0 && u < 1 && <ellipse key={d} cx={LX} cy={LY} rx={60 + 900 * ss(u)} ry={(60 + 900 * ss(u)) * .82} fill="none" stroke={BEAM} strokeWidth={10 * (1 - u)} opacity={1 - u} />; })}
              {Array.from({length: 22}, (_, i) => {
                const t0 = rand(i + 80) * 14, a2 = hit - t0;
                if (a2 < 0) return null;
                const yy = LY - 20 - a2 * a2 * (1.6 + rand(i + 100) * 2.4), xx = LX + (rand(i + 120) - .5) * 260;
                return <circle key={i} cx={xx} cy={yy} r={3 + rand(i + 140) * 4} fill={BEAM} opacity={Math.max(0, 1 - a2 / 34)} />;
              })}
            </g>
          )}
        </svg>
      )}
      {white > 0 && <AbsoluteFill style={{background: V.paper, opacity: white}} />}
    </AbsoluteFill>
  );
};
