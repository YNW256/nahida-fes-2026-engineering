// 片尾背景：学长沙大屏 v5 的 BgType（用户给的绝区零、异环角色界面录屏）——暗底衬主体，字都低对比，只有一条饱和的半透明强调带。
//   整屏不要太绿：底是近黑的墨色（只带一点点绿），绿只出现在那条强调带上。
//   ① 幽灵大字：三行超大斜体，只比底亮一点，慢慢左右交替滚，被画面边切掉
//   （几条带的高度错开右半边的画面框和大字：金带走右上、细黑带走画面框上沿、强调带从打印机后面穿到画面框下面）
//   ② 强调带：一条斜穿的半透明叶绿长带，带里挖出镂空的段落名（STAFF ✦ 生日会制作组 ……），换段落时旧带往右甩出、新带从左边滑进
//   ③ 细黑带：拉得很开的小字（车次彩蛋），滚得最快
//   ④ 金色细带：HAPPY BIRTHDAY 一行（全片唯一的暖色在这里）
//   ⑤ 技术小装饰：十字、条码、编号，低透明度跟着漂
//   换段落时所有滚动一起加速一把再慢下来。第 0 帧所有东西停在原位（结尾引导最后一帧冻的就是它）。
// 第十轮（用户 61：「背景需要优化，增加设计细节丰富度哦，看起来更帅一些」）：加几层低对比的细节，名单和画面框照旧是主角——
//   ⑥ 底纹：一层极淡的网格 + 左下、右上两角的半调网点（往中间渐隐）；
//   ⑦ 表盘：绕着右边画面框的一圈刻度环（每 2° 一刻、30° 一个读数）、内圈虚线环反着转、外圈几段弧；换段落时一道叶绿亮弧扫过去；
//   ⑧ 光：强调带后面一层叶绿柔光，隔几秒一道扫光沿着几条带滑过去；
//   ⑨ 路线进度轨：画面底部一条细线串起五站（北京 → 重庆 → 上海 → 成都 → 黄山），一颗亮点跟着片尾进度往前走，右端走时间码；
//   ⑩ 四角取景框的细角线；最上面一层静止的胶片颗粒（不闪）
import React from 'react';
import {Easing, staticFile} from 'remotion';
import {Section} from './roster';
import {SECTIONS} from './roster';
import {CREDITS_FRAMES} from './layout';

const FONT = '"FangYuan", "PingFang SC", sans-serif';
const heavy: React.CSSProperties = {fontFamily: FONT, fontWeight: 900, fontVariationSettings: '"wght" 900, "BEVL" 100'};
export const BG = {base0: '#1c241f', base1: '#121814', base2: '#0a0d0b', ghost: '#232c26', band: '#84b403', gold: '#f2d16b', strip: '#060807', cream: '#efeadb'};
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const W = 1920, H = 1080;

/** 滚动的路程：速度 × 时间，换段落后的 70 帧多走一段（加速一把再慢下来）；第 0 帧为 0，起步缓入 */
const travel = (f: number, v: number, kicks: number[]) => {
  const ramp = 40;
  let d = f < ramp ? v * f * f / (2 * ramp) : v * (ramp / 2 + f - ramp);
  for (const k of kicks) if (f > k) d += v * 26 * Easing.bezier(.3, 0, .2, 1)(clamp((f - k) / 70));
  return d;
};

// 不取模循环（取模估不准字宽会跳一下）：直接排一条够长的字，整段片尾都走不到头
const Line: React.FC<{txt: string; size: number; off: number; color: string; n?: number; style?: React.CSSProperties}> = ({txt, size, off, color, n = 10, style}) => (
  <div style={{position: 'absolute', left: 0, top: 0, whiteSpace: 'nowrap', ...heavy, fontSize: size, lineHeight: `${size * 1.02}px`, color,
    transform: `translateX(-50%) translateX(${off}px) skewX(-14deg)`, ...style}}>{txt.repeat(n)}</div>
);

/** 镂空字的长带（SVG mask）；txt 一节的宽度按字数估，保证无缝循环 */
const Band: React.FC<{id: string; txt: string; h: number; fs: number; off: number; col: string; op: number; x: number; y: number}> = ({id, txt, h, fs, off, col, op, x, y}) => {
  const BW = W * 3.4;
  const unit = [...txt].reduce((a, ch) => a + (/[\u0000-ÿ]/.test(ch) ? .62 : 1.04), 0) * fs;
  const reps = Math.ceil((BW + 48000) / unit) + 2;
  return (
    <svg width={BW} height={h} style={{position: 'absolute', left: -BW / 2 + x, top: y - h / 2, overflow: 'visible'}}>
      <defs><mask id={id} maskUnits="userSpaceOnUse" x={0} y={0} width={BW} height={h}>
        <rect x={0} y={0} width={BW} height={h} fill="#fff" />
        <text x={-16000 - off} y={h / 2 + fs * .36} fill="#000" transform="skewX(-14)" style={{...heavy, fontSize: fs, letterSpacing: fs * .04}}>{txt.repeat(reps)}</text>
      </mask></defs>
      <rect x={0} y={0} width={BW} height={h} fill={col} opacity={op} mask={`url(#${id})`} />
    </svg>
  );
};

/** ⑦ 表盘（中心 = 右边画面框的中心 1352, 500）：a = 转了多少度，hot = 换段落那道亮弧（0 → 1 扫过去） */
const DIAL = {x: 1352, y: 470};
const arc = (r: number, a0: number, a1: number) => {
  const p = (a: number) => [r * Math.cos((a * Math.PI) / 180), r * Math.sin((a * Math.PI) / 180)];
  const [x0, y0] = p(a0), [x1, y1] = p(a1);
  return `M${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(1)},${y1.toFixed(1)}`;
};
const Dial: React.FC<{a: number; hot: number}> = ({a, hot}) => {
  const R = 500;
  const ticks: React.ReactNode[] = [];
  for (let k = 0; k < 180; k++) {
    const ang = k * 2, len = k % 15 === 0 ? 34 : k % 5 === 0 ? 20 : 9, rad = (ang * Math.PI) / 180;
    ticks.push(<line key={k} x1={R * Math.cos(rad)} y1={R * Math.sin(rad)} x2={(R - len) * Math.cos(rad)} y2={(R - len) * Math.sin(rad)} stroke={BG.cream} strokeWidth={k % 15 === 0 ? 3 : 1.6} opacity={k % 15 === 0 ? .26 : .14} />);
  }
  const labels = Array.from({length: 12}, (_, k) => {
    const rad = (k * 30 * Math.PI) / 180, r = R - 58;
    return <text key={k} x={r * Math.cos(rad)} y={r * Math.sin(rad) + 6} textAnchor="middle" fill={BG.cream} opacity={.2} transform={`rotate(${k * 30 + 90} ${r * Math.cos(rad)} ${r * Math.sin(rad)})`}
      style={{...heavy, fontWeight: 800, fontVariationSettings: '"wght" 800, "BEVL" 100', fontSize: 17, letterSpacing: 2}}>{String(k * 30).padStart(3, '0')}</text>;
  });
  const hs = 200 + 150 * Easing.bezier(.3, 0, .2, 1)(clamp(hot)), ho = hot > 0 && hot < 1.6 ? Math.min(1, hot * 4) * (1 - clamp((hot - 1) / .6)) : 0;
  return (
    <svg width={1400} height={1400} viewBox="-700 -700 1400 1400" style={{position: 'absolute', left: DIAL.x - 700, top: DIAL.y - 700, overflow: 'visible'}}>
      <g transform={`rotate(${a})`}>{ticks}{labels}<circle r={R + 10} fill="none" stroke={BG.cream} strokeWidth={1.2} opacity={.1} /></g>
      <circle r={R - 92} fill="none" stroke={BG.cream} strokeWidth={2} strokeDasharray="2 16" opacity={.16} transform={`rotate(${-a * 1.7})`} />
      <g transform={`rotate(${a * .55 + 20})`} fill="none" stroke={BG.cream} strokeLinecap="round">
        <path d={arc(R + 46, 0, 38)} strokeWidth={3} opacity={.16} /><path d={arc(R + 46, 52, 60)} strokeWidth={3} opacity={.16} />
        <path d={arc(R + 46, 150, 222)} strokeWidth={3} opacity={.12} /><path d={arc(R + 64, 160, 178)} strokeWidth={8} opacity={.08} />
      </g>
      {ho > 0 && <path d={arc(R + 28, hs - 44, hs)} fill="none" stroke={BG.band} strokeWidth={7} strokeLinecap="round" opacity={.75 * ho} />}
    </svg>
  );
};
/** ⑨ 路线进度轨：五站等距，亮点跟着进度 u（0 → 1）走；右端时间码 */
const STOPS = ['北京', '重庆', '上海', '成都', '黄山'];
const Rail: React.FC<{u: number; f: number}> = ({u, f}) => {
  const X0 = 1010, X1 = 1680, Y = 1028, n = STOPS.length;   // 左端让开打印机
  const sx = (i: number) => X0 + ((X1 - X0) * (i + .5)) / n, mx = X0 + (X1 - X0) * clamp(u);
  const s = Math.floor(f / 60), tc = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}:${String(f % 60).padStart(2, '0')}`;
  const txt: React.CSSProperties = {position: 'absolute', ...heavy, fontWeight: 800, fontVariationSettings: '"wght" 800, "BEVL" 100', whiteSpace: 'nowrap', color: BG.cream};
  return (
    <>
      <div style={{position: 'absolute', left: X0, top: Y, width: X1 - X0, height: 2, background: `repeating-linear-gradient(90deg, ${BG.cream} 0 6px, rgba(0,0,0,0) 6px 14px)`, opacity: .22}} />
      <div style={{position: 'absolute', left: X0, top: Y - 1, width: mx - X0, height: 4, borderRadius: 2, background: BG.band, opacity: .7}} />
      {STOPS.map((nm, i) => {
        const on = mx >= sx(i);
        return (
          <React.Fragment key={nm}>
            <div style={{position: 'absolute', left: sx(i) - 6, top: Y - 5, width: 12, height: 12, borderRadius: 6, boxSizing: 'border-box', border: `2px solid ${on ? BG.band : 'rgba(239,234,219,.35)'}`, background: on ? BG.band : BG.base2}} />
            <div style={{...txt, left: sx(i) - 40, width: 80, textAlign: 'center', top: Y - 34, fontSize: 18, letterSpacing: 2, opacity: on ? .62 : .26}}>{nm}</div>
          </React.Fragment>
        );
      })}
      <div style={{position: 'absolute', left: mx - 16, top: Y - 15, width: 32, height: 32, borderRadius: 16, background: `radial-gradient(closest-side, ${BG.band}, rgba(132,180,3,0))`, opacity: .9}} />
      <div style={{position: 'absolute', left: mx - 4, top: Y - 3, width: 8, height: 8, borderRadius: 4, background: BG.cream}} />
      <div style={{...txt, left: X1 + 22, top: Y - 11, fontSize: 18, letterSpacing: 2, opacity: .34, fontVariantNumeric: 'tabular-nums'}}>TC {tc}</div>
    </>
  );
};

export type BgState = {f: number; sec: Section; secSince: number; kicks: number[]; prevSec?: Section; cam: {x: number; y: number}; calm?: number; dim?: number};

export const BgType: React.FC<BgState> = ({f, sec, secSince, kicks, prevSec, cam, calm = 0, dim = 0}) => {
  const mv = 1 - calm;                                   // 结束卡时慢下来
  const tr = (v: number) => travel(f, v * mv, kicks);
  // 强调带换字：旧带 18 帧往右甩出（加速），新带晚 8 帧从左边 26 帧滑进来停住
  const u = f - secSince;
  const outE = Easing.bezier(.6, 0, 1, .6)(clamp(u / 18));
  const inE = Easing.bezier(.16, .9, .3, 1)(clamp((u - 8) / 26));
  const label = (s: Section) => `${SECTIONS[s].en} ✦ ${SECTIONS[s].cn} ✦ `;
  const showOld = prevSec && u < 18;
  // 整组的倾斜角跟着段落轻轻换（-11° ↔ -13°），弹簧过冲小于 8%
  const rotOf = (s: Section) => (SECTIONS[s].tilt > 0 ? -12.6 : -11.2);
  const rk = prevSec ? Easing.bezier(.3, 1.25, .5, 1)(clamp(u / 40)) : 1;
  const rot = prevSec ? rotOf(prevSec) + (rotOf(sec) - rotOf(prevSec)) * rk : rotOf(sec);
  const flash = prevSec ? Math.max(0, 1 - Math.abs(u - 6) / 10) : 0;   // 换段落时细黑带的字先闪一下（绝区零的转场）
  const p = (k: number) => `translate(${cam.x * k}px, ${cam.y * k}px)`;
  const marks: React.ReactNode[] = [];
  const rnd = (k: number) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  for (let k = 0; k < 14; k++) {
    const kind = k % 4;
    // 带字的小装饰守上下 120 边距；漂进右边画面框 / 大字那一块（940–1840 × 220–800）时淡掉，别和字打架
    const x = (rnd(k) * 1.1 - .05) * W, y = kind === 2 ? 130 + rnd(k + 50) * (H - 290) : rnd(k + 50) * H, dx = -tr(.08 + rnd(k + 90) * .1);
    const lx = ((x + dx) % (W + 200) + W + 200) % (W + 200) - 100;
    const away = 1 - clamp(Math.min(lx + 150 - 940, 1840 - lx) / 80) * clamp(Math.min(y + 40 - 220, 800 - y) / 80);
    const st: React.CSSProperties = {position: 'absolute', left: 0, top: y, transform: `translateX(${lx}px)`, opacity: .26 * away, color: BG.cream, ...heavy, fontWeight: 800, fontSize: 24, letterSpacing: 2, whiteSpace: 'nowrap'};
    if (kind === 0) marks.push(<div key={k} style={{...st, fontSize: 48, lineHeight: 1}}>+</div>);
    else if (kind === 1) marks.push(<div key={k} style={{...st, display: 'flex', gap: 4}}>{Array.from({length: 14}).map((_, j) => <div key={j} style={{width: j % 3 ? 3 : 7, height: 34, background: BG.cream}} />)}</div>);
    else if (kind === 2) marks.push(<div key={k} style={st}>{['NO.1027', 'SMR→ERT', 'G1027', 'K27·NH05', '旅叶知微号', '1027路'][k % 6]}</div>);
    else marks.push(<div key={k} style={{...st, width: 150, height: 14, backgroundImage: `repeating-linear-gradient(90deg, ${BG.cream} 0 3px, rgba(0,0,0,0) 3px 16px)`}} />);
  }
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, overflow: 'hidden', background: `radial-gradient(80% 70% at 60% 46%, ${BG.base0} 0%, ${BG.base1} 58%, ${BG.base2} 100%)`}}>
      {/* ⑥ 底纹：网格 + 两角半调网点 */}
      <div style={{position: 'absolute', left: -100, top: -100, width: W + 200, height: H + 200, transform: p(.2),
        backgroundImage: 'linear-gradient(rgba(239,234,219,.03) 1px, rgba(0,0,0,0) 1px), linear-gradient(90deg, rgba(239,234,219,.03) 1px, rgba(0,0,0,0) 1px)', backgroundSize: '96px 96px', backgroundPosition: '-2px -2px'}} />
      {([['0% 100%', 0, H * .45], ['100% 0%', W * .5, -40]] as [string, number, number][]).map(([at, x, y]) => (
        <div key={at} style={{position: 'absolute', left: x, top: y, width: W * .5, height: H * .6, transform: p(.26),
          backgroundImage: 'radial-gradient(circle, rgba(239,234,219,.13) 1.7px, rgba(0,0,0,0) 2.3px)', backgroundSize: '20px 20px',
          WebkitMaskImage: `radial-gradient(70% 80% at ${at}, #000 0%, rgba(0,0,0,.35) 45%, rgba(0,0,0,0) 80%)`, maskImage: `radial-gradient(70% 80% at ${at}, #000 0%, rgba(0,0,0,.35) 45%, rgba(0,0,0,0) 80%)`}} />
      ))}
      {/* ⑪ 填缝的淡字（用户 10-26：条带没把背景铺满）：比幽灵大字更淡，排在幽灵大字之间的空档里，和相邻那行反着走；
            右边画面框那块挖空（右边只放视频和图片） */}
      <div style={{position: 'absolute', inset: 0, transform: p(.26),
        WebkitMaskImage: 'radial-gradient(640px 430px at 1352px 490px, rgba(0,0,0,0) 62%, #000 100%)', maskImage: 'radial-gradient(640px 430px at 1352px 490px, rgba(0,0,0,0) 62%, #000 100%)'}}>
        <div style={{position: 'absolute', left: W / 2, top: H / 2, width: 0, height: 0, transform: `rotate(${rot}deg)`}}>
          {([[-880, 200, '生日快乐 ✦ HAPPY BIRTHDAY ✦ ', -.32], [-405, 170, '须弥 ✦ SUMERU ✦ 2026.10.27 ✦ ', -.3],
            [78, 236, 'THANK YOU FOR TRAVELING ✦ 一路同行 ✦ ', .36], [590, 220, '纳西妲 ✦ NAHIDA ✦ 生日快乐 ✦ ', -.3]] as [number, number, string, number][]).map(([y, size, txt, v]) => (
            <div key={y} style={{position: 'absolute', left: 0, top: y}}><Line txt={txt} size={size} off={tr(v)} color="rgba(239,234,219,.05)" /></div>
          ))}
        </div>
      </div>
      <div style={{position: 'absolute', inset: 0, transform: p(.34)}}>
        <div style={{position: 'absolute', left: W / 2, top: H / 2, width: 0, height: 0, transform: `rotate(${rot}deg)`}}>
          {/* ① 幽灵大字 */}
          <div style={{position: 'absolute', left: 0, top: -H * .62}}><Line txt="THANK YOU ✦ NAHIDA FES 2026 ✦ " size={250} off={tr(.55)} color={BG.ghost} /></div>
          <div style={{position: 'absolute', left: 0, top: -H * .17}}><Line txt="旅叶知微 ✦ 第四届纳西妲生日会 ✦ " size={230} off={-tr(.42)} color={BG.ghost} /></div>
          <div style={{position: 'absolute', left: 0, top: H * .3}}><Line txt="SUMERU → EARTH ✦ 10.27 ✦ " size={250} off={tr(.5)} color={BG.ghost} /></div>
        </div>
      </div>
      {/* ⑦ 表盘 */}
      <div style={{position: 'absolute', inset: 0, transform: p(.62)}}><Dial a={tr(.011)} hot={prevSec ? u / 60 : 9} /></div>
      <div style={{position: 'absolute', inset: 0, transform: p(.55)}}>
        <div style={{position: 'absolute', left: W / 2, top: H / 2, width: 0, height: 0, transform: `rotate(${rot}deg)`}}>
          {/* ⑧ 强调带后面的柔光、金带后面一丝暖光 */}
          <div style={{position: 'absolute', left: -W * 1.5, top: H * .36 - 190, width: W * 3, height: 380, background: 'radial-gradient(50% 50% at 50% 50%, rgba(132,180,3,.2), rgba(132,180,3,0))'}} />
          <div style={{position: 'absolute', left: -W * 1.5, top: -H * .34 - 90, width: W * 3, height: 180, background: 'radial-gradient(50% 50% at 50% 50%, rgba(242,209,107,.08), rgba(242,209,107,0))'}} />
          {/* ④ 金色细带 */}
          <Band id="cgold" txt="HAPPY BIRTHDAY NAHIDA ✦ 生日快乐 ✦ " h={50} fs={30} off={tr(-1.3)} col={BG.gold} op={.88} x={0} y={-H * .34} />
          {/* ② 强调带（段落名） */}
          {showOld && <Band id="cbandO" txt={label(prevSec!)} h={136} fs={96} off={tr(2.2)} col={BG.band} op={.5} x={outE * W * 2.6} y={H * .36} />}
          <Band id="cband" txt={label(sec)} h={136} fs={96} off={tr(2.2)} col={BG.band} op={.5} x={prevSec ? -(1 - inE) * W * 2.6 : 0} y={H * .36} />
          {/* ⑧ 扫光：每 300 帧一道斜的亮条沿着带子从左滑到右（只亮带子那几条高度） */}
          {[[-H * .34, 50], [H * .36, 136]].map(([y, hh]) => {
            const t = ((f + 120) % 300) / 300, sx0 = -W * 1.1 + t * W * 2.2;
            return <div key={y} style={{position: 'absolute', left: -160, top: y - hh / 2, width: 320, height: hh, mixBlendMode: 'screen', opacity: .55 * Math.sin(Math.PI * t),
              background: 'linear-gradient(90deg, rgba(255,255,240,0), rgba(255,255,240,.32) 50%, rgba(255,255,240,0))', transform: `translateX(${sx0}px) skewX(-24deg)`}} />;
          })}
          {/* ③ 细黑带 + 拉开的小字 */}
          <div style={{position: 'absolute', left: -W * 1.5, top: -H * .2, width: W * 3, height: 40, background: BG.strip, opacity: .9, overflow: 'hidden'}}>
            <div style={{position: 'absolute', left: 0, top: 8, opacity: .8 + .2 * flash}}>
              <Line txt="S U M E R U  →  E A R T H     ✦     G 1 0 2 7     ✦     旅 叶 知 微 号     ✦     K 2 7     ✦     N H 0 5     ✦     1 0 2 7 路     ✦     " size={24} off={-tr(3.4)} n={100}
                color={flash > .5 ? BG.gold : BG.cream} style={{fontWeight: 800, fontVariationSettings: '"wght" 800, "BEVL" 100', letterSpacing: 2}} />
            </div>
          </div>
        </div>
      </div>
      {/* ⑤ 小装饰 */}
      <div style={{position: 'absolute', inset: 0, transform: p(.46)}}>{marks}</div>
      {/* ⑨ 路线进度轨 */}
      <div style={{position: 'absolute', inset: 0, transform: p(.3)}}><Rail u={f / CREDITS_FRAMES} f={f} /></div>
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(75% 60% at 50% 50%, rgba(0,0,0,0) 40%, rgba(0,0,0,.42) 100%)'}} />
      {/* ⑩ 四角取景框 + 胶片颗粒 */}
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
        {[[40, 40, 1, 1], [W - 40, 40, -1, 1], [40, H - 40, 1, -1], [W - 40, H - 40, -1, -1]].map(([x, y, sx, sy]) => (
          <path key={`${x}-${y}`} d={`M${x},${y + sy * 46} L${x},${y} L${x + sx * 46},${y}`} fill="none" stroke={BG.cream} strokeWidth={3} opacity={.3} />
        ))}
      </svg>
      <div style={{position: 'absolute', inset: 0, backgroundImage: `url(${staticFile('v3x/credits/grain.png')})`, backgroundSize: '256px 256px', mixBlendMode: 'overlay', opacity: .4}} />
      {dim > 0 && <div style={{position: 'absolute', inset: 0, background: '#000', opacity: dim}} />}
    </div>
  );
};
