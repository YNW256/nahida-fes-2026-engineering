// 视觉语言 v3「旅行证件」的部件：颜色、字、线宽都照线下物料（杯套、集章卡、双面小卡、工作证）。
// 平面简单，精力放在动效：每个部件都带自己的入场和待机。单位是像素（1920 × 1080）。
import React from 'react';
import {Img, interpolate, staticFile} from 'remotion';
import {EASE, kf, prog, rand} from '../lib/motion';
import shapes from '../../public/travel/shapes.json';
import ean from '../../public/travel/ean.json';
import signature from '../../public/travel/signature.json';
import wordmark from '../../public/travel/wordmark.json';

export const tv = (f: string) => staticFile('travel/' + f);

// 线下物料的三档绿 + 奶白（kit.py / make_cards.py 里的值）
export const V = {
  g: '#84b403', gd: '#7bae02', deep: '#539108', light: '#e2ecc6', cream: '#f7fce8', crd: '#f0f7de', ink: '#4a6301', mid: '#c9de93', shadow: '#b7d27a', paper: '#fbfdf3',
};

export const FY = (w = 700): React.CSSProperties => ({
  fontFamily: '"FangYuan", "PingFang SC", sans-serif', fontWeight: w, fontVariationSettings: `"wght" ${w}, "BEVL" 100`,
});

// ───────── 底：葫芦菱格 ─────────
/** 一块底色 + 同色深浅的葫芦菱格。cell = 菱格宽（线下是 7 mm，这里 70 px）。dx/dy 让纹样缓慢漂移 */
export const Ogee: React.FC<{w: number; h: number; ground: string; line: string; cell?: number; dx?: number; dy?: number; id: string; style?: React.CSSProperties}> = ({
  w, h, ground, line, cell = 70, dx = 0, dy = 0, id, style,
}) => {
  const ch = cell / 0.776;
  return (
    <svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0, ...style}}>
      <defs>
        <pattern id={id} width={cell} height={ch} patternUnits="userSpaceOnUse" x={dx % cell} y={dy % ch}>
          <rect width={cell} height={ch} fill={ground} />
          <path d={shapes.ogee} transform={`scale(${cell})`} fill={line} />
        </pattern>
      </defs>
      <rect width={w} height={h} fill={`url(#${id})`} />
    </svg>
  );
};

/** 色带下沿：左右平、中段往上拱（杯套）。peak = 拱顶比下沿高多少，xa/xb = 拱的两脚 */
export const bandEdge = (yb: number, peak: number, xa: number, xb: number, W = 1920) => {
  const yp = yb - peak, xm = (xa + xb) / 2, k = (xb - xa) / 2;
  return `M-20,${yb} H${xa} C${xa + k * .36},${yb} ${xa + k * .52},${yp} ${xm},${yp} C${xb - k * .52},${yp} ${xb - k * .36},${yb} ${xb},${yb} H${W + 20}`;
};

/** 主绿色带 + 奶白细缝 + 细绿线收边。progress 0→1 时色带从上往下落到位 */
export const Band: React.FC<{yb: number; peak?: number; xa?: number; xb?: number; drift?: number; id: string; children?: React.ReactNode}> = ({
  yb, peak = 0, xa = 760, xb = 1760, drift = 0, id, children,
}) => {
  const edge = bandEdge(yb, peak, xa, xb);
  return (
    <>
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <defs>
          <clipPath id={`bc-${id}`}><path d={`${edge} V-20 H-20 Z`} /></clipPath>
          <pattern id={`bp-${id}`} width={70} height={70 / 0.776} patternUnits="userSpaceOnUse" x={drift % 70}>
            <rect width={70} height={70 / 0.776} fill={V.g} />
            <path d={shapes.ogee} transform="scale(70)" fill={V.gd} />
          </pattern>
        </defs>
        <rect width={1920} height={1080} fill={`url(#bp-${id})`} clipPath={`url(#bc-${id})`} />
        <path d={edge} fill="none" stroke={V.cream} strokeWidth={10} transform="translate(0 9)" />
        <path d={edge} fill="none" stroke={V.g} strokeWidth={5.5} transform="translate(0 20)" />
      </svg>
      {children}
    </>
  );
};

// ───────── 字 ─────────
export const Txt: React.FC<{children: React.ReactNode; size: number; color?: string; w?: number; ls?: number; style?: React.CSSProperties}> = ({
  children, size, color = V.g, w = 700, ls = 0, style,
}) => (
  <div style={{...FY(w), fontSize: size, lineHeight: 1, color, letterSpacing: `${ls}em`, whiteSpace: 'nowrap', ...style}}>{children}</div>
);

/** 标签行：小号、拉开字距、中英文（"持证人 HOLDER"） */
export const Cap: React.FC<{children: React.ReactNode; color?: string; size?: number; style?: React.CSSProperties}> = ({children, color = V.g, size = 24, style}) => (
  <Txt size={size} color={color} w={600} ls={0.18} style={style}>{children}</Txt>
);

/** 杯套「纳西妲生日快乐」那种贴纸字：绿字 + 奶白粗边 + 浅绿外圈。chars 逐字弹出：pop(i) 返回 0→1 */
export const StickerText: React.FC<{text: string; size: number; pop?: (i: number) => number; rot?: number; fill?: string; ring?: string; outer?: string}> = ({
  text, size, pop, rot = 0, fill = V.g, ring = V.cream, outer = V.mid,
}) => {
  const rw = size * 0.13;
  const layer = (style: React.CSSProperties) => (
    <div style={{position: 'absolute', inset: 0, display: 'flex', ...FY(700), fontSize: size, lineHeight: 1.15, paintOrder: 'stroke', ...style}}>
      {[...text].map((ch, i) => {
        const s = pop ? pop(i) : 1;
        return <span key={i} style={{display: 'inline-block', transform: `scale(${s}) translateY(${(1 - Math.min(1, s)) * size * .3}px)`, transformOrigin: '50% 90%', opacity: Math.min(1, s * 3)}}>{ch}</span>;
      })}
    </div>
  );
  return (
    <div style={{position: 'relative', display: 'inline-block', transform: `rotate(${rot}deg)`}}>
      <div style={{visibility: 'hidden', ...FY(700), fontSize: size, lineHeight: 1.15, whiteSpace: 'nowrap', padding: `0 ${rw * 2}px`}}>{text}</div>
      <div style={{position: 'absolute', inset: 0, padding: `0 ${rw * 2}px`}}>
        {layer({color: outer, WebkitTextStroke: `${2 * (rw + size * .07)}px ${outer}`})}
        {layer({color: ring, WebkitTextStroke: `${2 * rw}px ${ring}`})}
        {layer({color: fill})}
      </div>
    </div>
  );
};

/** 打字：每帧出一个字，每个字 5 帧淡入并从 +0.5em 字距收紧（C1-05） */
export const Typed: React.FC<{text: string; f: number; start: number; rate?: number; size: number; color?: string; w?: number; ls?: number; style?: React.CSSProperties}> = ({
  text, f, start, rate = 1, size, color = V.g, w = 700, ls = 0, style,
}) => (
  <div style={{...FY(w), fontSize: size, lineHeight: 1, color, whiteSpace: 'nowrap', display: 'flex', ...style}}>
    {[...text].map((ch, i) => {
      const t = prog(f, start + i * rate, 6, EASE.outExpo);
      return <span key={i} style={{opacity: t, marginRight: `${ls + (1 - t) * .5}em`}}>{ch === ' ' ? ' ' : ch}</span>;
    })}
  </div>
);

// ───────── 小件 ─────────
/** 叶子（航线上的"飞机"）：长 L，朝右，中间一道叶脉 */
export const Leaf: React.FC<{L: number; color?: string; vein?: string; style?: React.CSSProperties}> = ({L, color = V.cream, vein = V.g, style}) => (
  <svg width={L} height={L * .5} viewBox="-.5 -.25 1 .5" style={{overflow: 'visible', ...style}}>
    <path d={shapes.leaf} fill={color} />
    <path d="M-.28,0 H.36" stroke={vein} strokeWidth={.028} strokeLinecap="round" />
  </svg>
);

export const Plane: React.FC<{w: number; color?: string; rot?: number; style?: React.CSSProperties}> = ({w, color = V.cream, rot = 0, style}) => (
  <div style={{width: w, height: w * 181.253 / 200.744, background: color, transform: `rotate(${rot}deg)`,
    WebkitMaskImage: `url(${tv('plane.svg')})`, WebkitMaskSize: 'contain', WebkitMaskRepeat: 'no-repeat', ...style}} />
);

export const Clover: React.FC<{s: number; color?: string; rot?: number; style?: React.CSSProperties}> = ({s, color = V.g, rot = 0, style}) => (
  <div style={{width: s, height: s, background: color, transform: `rotate(${rot}deg)`,
    WebkitMaskImage: `url(${tv('clover.svg')})`, WebkitMaskSize: 'contain', WebkitMaskRepeat: 'no-repeat', ...style}} />
);

/** ××××× 一行 */
export const Xs: React.FC<{n?: number; s?: number; color?: string; on?: number}> = ({n = 5, s = 16, color = V.mid, on = 1}) => (
  <svg width={n * s * 1.5} height={s} style={{overflow: 'visible'}}>
    {Array.from({length: n}, (_, i) => {
      const o = Math.max(0, Math.min(1, on * n - i));
      const x = i * s * 1.5;
      return <path key={i} opacity={o} d={`M${x + 2} 2 L${x + s - 2} ${s - 2} M${x + s - 2} 2 L${x + 2} ${s - 2}`} stroke={color} strokeWidth={3.2} strokeLinecap="round" />;
    })}
  </svg>
);

/** 签名 Nahida：可以"写出来"（描边动画）。draw 0→1 */
export const Signature: React.FC<{w: number; color?: string; draw?: number; rot?: number}> = ({w, color = V.cream, draw = 1, rot = 0}) => {
  const k = w / signature.w;
  return (
    <svg width={w} height={signature.h * k} viewBox={`0 0 ${signature.w} ${signature.h}`} style={{overflow: 'visible', transform: `rotate(${rot}deg)`}}>
      <defs>
        <clipPath id="sigclip"><rect x={-20} y={-20} width={(signature.w + 40) * draw} height={signature.h + 40} /></clipPath>
      </defs>
      <path d={signature.d} fill={color} fillRule="evenodd" clipPath="url(#sigclip)" />
    </svg>
  );
};

export const Wordmark: React.FC<{w: number; color?: string; ring?: string; ringW?: number}> = ({w, color = V.cream, ring, ringW = 0}) => {
  const k = w / wordmark.w;
  return (
    <svg width={w} height={wordmark.h * k} viewBox={`0 0 ${wordmark.w} ${wordmark.h}`} style={{overflow: 'visible'}}>
      {ring && <path d={wordmark.d} fill="none" stroke={ring} strokeWidth={ringW / k} strokeLinejoin="round" />}
      <path d={wordmark.d} fill={color} fillRule="evenodd" />
    </svg>
  );
};

/** 条码（EAN-13）+ 扫描：scan 0→1 时一道亮条从左扫到右，扫过的地方闪一下 */
export const Barcode: React.FC<{w: number; h: number; color?: string; scan?: number; reveal?: number}> = ({w, h, color = V.g, scan = -1, reveal = 1}) => {
  const bits = ean.bits as string; const mod = w / bits.length;
  const rects: React.ReactNode[] = [];
  for (let i = 0; i < bits.length;) {
    if (bits[i] === '1') { let j = i; while (j < bits.length && bits[j] === '1') j++; rects.push(<rect key={i} x={i * mod} y={0} width={(j - i) * mod} height={h} />); i = j; } else i++;
  }
  const sx = scan * (w + 40) - 20;
  return (
    <svg width={w} height={h} style={{overflow: 'visible'}}>
      <defs><clipPath id={`bcr${w}`}><rect x={0} y={0} width={w * reveal} height={h} /></clipPath></defs>
      <g fill={color} clipPath={`url(#bcr${w})`}>{rects}</g>
      {scan >= 0 && scan <= 1 && (
        <>
          <rect x={sx - 3} y={-10} width={6} height={h + 20} fill="#ff6a5a" opacity={0.85} rx={3} />
          <rect x={sx - 18} y={-10} width={36} height={h + 20} fill="#ff6a5a" opacity={0.18} rx={10} />
        </>
      )}
    </svg>
  );
};

/** 邮戳：两道圆 + 日期 + 沿下半圈的地名 + 右侧波浪线。slam 0→1：从 1.5 倍大、透明，6 帧砸下来，墨色略溢出再收 */
export const Postmark: React.FC<{r: number; date?: string; place: string; color?: string; slam?: number; rot?: number; waves?: boolean}> = ({
  r, date = '10.27', place, color = V.g, slam = 1, rot = 0, waves = true,
}) => {
  const ri = r * .638, sw = r * .036, band = r - ri, rm = (r + ri) / 2, cap = band * .5;
  const s = slam >= 1 ? 1 : 1 + (1 - slam) * .5;
  const o = Math.min(1, slam * 2.5) * .88;
  const k = 2 * r * .94 / 320;
  return (
    <svg width={r * 4.4} height={r * 2.4} viewBox={`${-r * 1.2} ${-r * 1.2} ${r * 4.4} ${r * 2.4}`} style={{overflow: 'visible', opacity: o, transform: `rotate(${rot}deg) scale(${s})`}}>
      <defs><path id={`pm-${place}-${r}`} d={`M${-(rm + cap / 2)},0 A${rm + cap / 2},${rm + cap / 2} 0 0 0 ${rm + cap / 2},0`} /></defs>
      <circle r={r} fill="none" stroke={color} strokeWidth={sw} />
      <circle r={ri} fill="none" stroke={color} strokeWidth={sw} />
      <text textAnchor="middle" dominantBaseline="central" style={{...FY(700), fontSize: ri * .62, fill: color} as React.CSSProperties}>{date}</text>
      <text style={{...FY(600), fontSize: cap / .7, letterSpacing: cap * .2, fill: color} as React.CSSProperties}>
        <textPath href={`#pm-${place}-${r}`} startOffset="50%" textAnchor="middle">{place}</textPath>
      </text>
      {[-28, 0, 28].map((a) => <circle key={a} cx={rm * Math.sin(a * Math.PI / 180)} cy={-rm * Math.cos(a * Math.PI / 180)} r={band * (a ? .09 : .13)} fill={color} />)}
      {waves && <image href={tv('postmark-waves.svg')} x={r * 1.05} y={-r * .55} width={324.877 * k} height={216.307 * k} style={{filter: 'none'}} />}
    </svg>
  );
};

/** 出入境章（方的，双线圆角框）：地名 / 三字码 / 日期三行 */
export const EntryStamp: React.FC<{w: number; place: string; code: string; date?: string; color?: string; slam?: number; rot?: number; kind?: string}> = ({
  w, place, code, date = '2026.10.27', color = V.g, slam = 1, rot = 0, kind = 'ENTRY 入境',
}) => {
  const s = slam >= 1 ? 1 : 1 + (1 - slam) * .55;
  const o = Math.min(1, slam * 2.5) * .9;
  const lw = w * .03;
  return (
    <div style={{position: 'relative', width: w, padding: `${w * .08}px ${w * .1}px`, border: `${lw}px solid ${color}`, borderRadius: w * .07, opacity: o,
      transform: `rotate(${rot}deg) scale(${s})`, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: w * .045, boxSizing: 'border-box'}}>
      <div style={{position: 'absolute', inset: w * .04, border: `${lw * .45}px solid ${color}`, borderRadius: w * .035}} />
      <Txt size={w * .085} color={color} w={600} ls={.12}>{kind}</Txt>
      <div style={{display: 'flex', alignItems: 'center', gap: w * .05}}>
        <div style={{width: w * .12, height: lw * .8, background: color, borderRadius: 9}} />
        <Txt size={w * .26} color={color} ls={.04}>{code}</Txt>
        <div style={{width: w * .12, height: lw * .8, background: color, borderRadius: 9}} />
      </div>
      <Txt size={w * .09} color={color} w={600} ls={.1}>{place}</Txt>
      <Txt size={w * .085} color={color} ls={.08}>{date}</Txt>
    </div>
  );
};

/** 妲猫猫（白色粗描边版，素材库矢量）。pose 见 public/travel/cat-*.svg；h = 高 */
export const Cat: React.FC<{pose: string; h: number; style?: React.CSSProperties}> = ({pose, h, style}) => (
  <Img src={tv(`cat-${pose}.svg`)} style={{height: h, ...style}} />
);

/** 标签条（色条上一行字，带平涂错位影子） */
export const Tag: React.FC<{children: React.ReactNode; size?: number; fill?: string; ink?: string; style?: React.CSSProperties}> = ({children, size = 30, fill = V.g, ink = V.cream, style}) => (
  <div style={{position: 'relative', display: 'inline-block', ...style}}>
    <div style={{position: 'absolute', inset: 0, background: V.shadow, borderRadius: 3, transform: 'translate(-4px, 4px)'}} />
    <div style={{position: 'relative', background: fill, borderRadius: 3, padding: `${size * .38}px ${size * .8}px ${size * .42}px`}}>
      <Txt size={size} color={ink} w={600} ls={.1}>{children}</Txt>
    </div>
  </div>
);

/** 航空信斜纹纸胶带 */
export const Tape: React.FC<{w: number; h: number; rot?: number; style?: React.CSSProperties}> = ({w, h, rot = 0, style}) => (
  <div style={{width: w, height: h, transform: `rotate(${rot}deg)`, opacity: .92,
    background: `repeating-linear-gradient(-45deg, #a9c95a 0 ${h * .17}px, #f3f9e0 ${h * .17}px ${h * .4}px)`, ...style}} />
);

/** 一个弹出缩放：0 → 1.12 → 1（约 10% 回弹） */
export const pop = (f: number, start: number, dur = 12) => {
  const t = (f - start) / dur;
  if (t <= 0) return 0;
  if (t >= 1) return 1;
  return t < .6 ? EASE.outExpo(t / .6) * 1.12 : 1.12 - EASE.sineInOut((t - .6) / .4) * .12;
};

/** 砸下来（章、邮戳）：0→1 用 6 帧，带一点缓入加速 */
export const slamT = (f: number, start: number, dur = 7) => prog(f, start, dur, EASE.inAccel);

/** 屏幕被章砸到时的小抖动（3 帧内衰减），返回位移 px */
export const shake = (f: number, at: number, amp = 6) => {
  const t = f - at;
  if (t < 0 || t > 10) return 0;
  return Math.sin(t * 2.4) * amp * Math.exp(-t * .45);
};

export {kf, prog, rand, interpolate, EASE};

// ───────── 防伪纹（护照、签证页上的 guilloche）─────────
/** 团花：几圈正弦花环，每圈若干条相位错开的闭合曲线叠出交织的网；细线、低对比，放在字和章后面。
 *  draw 0→1 时沿线描出来；rot 是整体角度（待机时慢慢转） */
export const Rosette: React.FC<{r: number; color?: string; draw?: number; rot?: number; sw?: number; style?: React.CSSProperties}> = ({
  r, color = V.mid, draw = 1, rot = 0, sw = 1.6, style,
}) => {
  // 两圈宽花环互相叠进去（交叠处织成网），外圈一道细花边
  const bands = [
    {r0: .46, a: .3, p: 7, n: 12},
    {r0: .78, a: .16, p: 15, n: 9},
  ];
  const curve = (f: (t: number) => number) => {
    let d = '';
    for (let i = 0; i <= 480; i++) {
      const t = (i / 480) * Math.PI * 2; const rr = r * f(t);
      d += `${i ? 'L' : 'M'}${(rr * Math.cos(t)).toFixed(1)},${(rr * Math.sin(t)).toFixed(1)}`;
    }
    return d + 'Z';
  };
  const paths: string[] = [];
  bands.forEach((b) => {
    for (let c = 0; c < b.n; c++) paths.push(curve((t) => b.r0 + b.a * Math.sin(b.p * t + (c / b.n) * Math.PI * 2)));
  });
  paths.push(curve((t) => .955 + .025 * Math.sin(36 * t)));
  paths.push(curve((t) => .955 - .025 * Math.sin(36 * t)));
  return (
    <svg width={r * 2 + 8} height={r * 2 + 8} viewBox={`${-r - 4} ${-r - 4} ${r * 2 + 8} ${r * 2 + 8}`} style={{overflow: 'visible', ...style}}>
      <g transform={`rotate(${rot})`} fill="none" stroke={color} strokeWidth={sw}>
        {paths.map((d, i) => <path key={i} d={d} pathLength={1} strokeDasharray={`${draw} 1`} />)}
        <circle r={r * .985} strokeWidth={sw * 1.4} pathLength={1} strokeDasharray={`${draw} 1`} />
      </g>
    </svg>
  );
};

/** 波纹带：一组相位错开的正弦细线横铺（机读码区、色带底边的防伪底纹）。phase 让它缓慢流动 */
export const WaveLines: React.FC<{w: number; h: number; n?: number; amp?: number; period?: number; color?: string; sw?: number; phase?: number; reveal?: number}> = ({
  w, h, n = 6, amp, period = 160, color = V.mid, sw = 1.4, phase = 0, reveal = 1,
}) => {
  const A = amp ?? h / 3;
  const lines = Array.from({length: n}, (_, k) => {
    const ph = phase + (k / n) * Math.PI * 2;
    let d = '';
    for (let x = 0; x <= w; x += 8) d += `${x ? 'L' : 'M'}${x},${(h / 2 + A * Math.sin((x / period) * Math.PI * 2 + ph)).toFixed(1)}`;
    return d;
  });
  return (
    <svg width={w} height={h} style={{overflow: 'visible'}}>
      <defs><clipPath id={`wl-${w}-${h}-${n}`}><rect x={0} y={-h} width={w * reveal} height={h * 3} /></clipPath></defs>
      <g fill="none" stroke={color} strokeWidth={sw} clipPath={`url(#wl-${w}-${h}-${n})`}>{lines.map((d, i) => <path key={i} d={d} />)}</g>
    </svg>
  );
};

// ───────── 四角闪星（手幅背面、杯套上的 ✦）─────────
/** 一颗四角星：凹边菱形。twinkle 时先弹出（pop）再按自己的节奏一明一暗、轻轻摆 */
export const Sparkle: React.FC<{s: number; color?: string; f: number; at: number; period?: number; phase?: number; style?: React.CSSProperties}> = ({
  s, color = V.cream, f, at, period = 90, phase = 0, style,
}) => {
  const p = pop(f, at, 14);
  if (p <= 0) return null;
  const tw = .78 + .22 * Math.cos(((f - at) / period) * Math.PI * 2 + phase);          // 一明一暗
  const k = .22;          // 腰的粗细
  const d = `M0,-1 C${k},-${k} ${k},-${k} 1,0 C${k},${k} ${k},${k} 0,1 C-${k},${k} -${k},${k} -1,0 C-${k},-${k} -${k},-${k} 0,-1Z`;
  return (
    <svg width={s} height={s} viewBox="-1.1 -1.1 2.2 2.2" style={{overflow: 'visible', transform: `scale(${p * tw}) rotate(${Math.sin((f - at) / period * Math.PI * 2 + phase) * 10}deg)`, ...style}}>
      <path d={d} fill={color} />
    </svg>
  );
};

// ───────── 镭射扫光（护照覆膜的反光）─────────
/** 盖在一块卡面上：每 every 帧一道斜向高光从左扫到右（一宽一窄两条平涂亮带），dur 帧扫完。放在要反光的元素里、最上层 */
export const Sheen: React.FC<{f: number; every?: number; offset?: number; dur?: number; radius?: number; strength?: number}> = ({
  f, every = 240, offset = 0, dur = 34, radius = 0, strength = 1,
}) => {
  const e = f - offset;
  if (e < 0) return null;
  const t = (e % every) / dur;
  if (t > 1) return null;
  const x = EASE.wipeIn(t) * 140 - 20;          // 亮带左缘的位置（% 宽）
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', borderRadius: radius, pointerEvents: 'none'}}>
      <div style={{position: 'absolute', top: '-30%', bottom: '-30%', left: `${x - 22}%`, width: '16%', background: '#ffffff', opacity: .22 * strength, transform: 'skewX(-22deg)'}} />
      <div style={{position: 'absolute', top: '-30%', bottom: '-30%', left: `${x}%`, width: '3.5%', background: '#ffffff', opacity: .34 * strength, transform: 'skewX(-22deg)'}} />
    </div>
  );
};

/** 位图贴纸（表情包、圆形妲猫猫，已带奶白描边）：弹出 + 平涂错位影子 + 轻轻摆 */
export const Sticker: React.FC<{src: string; h: number; f: number; at: number; rot?: number; sway?: number; style?: React.CSSProperties}> = ({src, h, f, at, rot = 0, sway = 2.5, style}) => {
  const p = pop(f, at, 16);
  if (p <= 0) return null;
  const r = rot + (1 - Math.min(1, p)) * -14 + Math.sin((f - at) / 46) * sway;
  return (
    <Img src={tv(src)} style={{height: h, transform: `rotate(${r}deg) scale(${p})`, transformOrigin: '50% 80%', filter: `drop-shadow(-6px 8px 0 ${V.shadow})`, ...style}} />
  );
};
