// 来信卡 ×5（10-25 检查点 5 从纸与章接手，paper 的 Laixin.tsx 只读参考、不改）。
// 设定（用户 10-25）：纳西妲在旅途中的咖啡馆读信。来信视频（叶间来信）每段一开场是咖啡馆侧上方机位，桌上一叠信。
// 这一卡倒过来做：这座城的夜空里两颗星亮起来 → 各自化成一封航空信、落到大家面前（每站两封，信封上写来信人的名字）
//   → 转寄章盖下（信寄到须弥，她在旅行，信被转寄到这一站）→ 第二封让开，第一封移到正中、信纸从信封口抽出来、信封落下
//   → 三折的信纸展开，停成来信视频里那张米白信纸（左上「来自 xx 的信」，同位置同大小）
//   → 镜头穿过信纸：对着信纸推近，信纸盖满整屏后像被背后的灯照透、慢慢透明，露出后面的咖啡馆，最后一帧就是来信视频第一帧。
//   （检查点 6 改：原来的叶形遮罩去掉；左上、右下的须弥阔叶近景换成咖啡馆露台的遮阳棚和小圆桌；来信 5 换 svg 的 HuangshanNight；邮票日戳去掉小于 24 的字）
// 航空信照中国标准航空信封（1978 版标准图）和实寄封做：四边红蓝斜纹、左上六个红色邮编框、右上两枚齿孔邮票 + 销票日戳和机盖波浪线、
//   左下蓝底「航空 PAR AVION」签条；转寄照实寄封的改址：原地址划两道线，旁边盖「转寄」章写这一站。参考图在 打磨/anchor/检查点5/参考/。
// 统一做法：卡片入场 perspective 2000、rotateY 约 16°、rotateX 约 -9° 转到 ≤ 2°，弹簧过冲 ≤ 8%，停稳后极轻呼吸；对角近景左上、右下。
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {EASE, FY, V, kf, prog, rand} from '../../travel/kit';
import {SIL} from '../paper/stamps';
import {StarField} from './Open';
import {WARM, mixc} from './scene';
import {BJ_WINDOWS, BeijingBg} from '../svg/BeijingBg';
import {ChongqingBg} from '../svg/ChongqingBg';
import {ShanghaiBg} from '../svg/ShanghaiBg';
import {ChengduBg} from '../svg/ChengduBg';
import {HuangshanNight} from '../svg/HuangshanNight';
import {CafeCanopy} from '../svg/CafeCanopy';
import {CoffeeCup, cupGeom} from '../svg/CoffeeCup';

// ───────── 数据：每站两封（检查点 5 来信数据表；标题、页数照预览里信纸左上和右下的字） ─────────
type LetterRow = {from: string; title: string; pages: number};
export type LetterStation = {n: number; city: string; code: string; letters: [LetterRow, LetterRow]};
const row = (from: string, pages = 1, title = `来自 ${from} 的信`): LetterRow => ({from, title, pages});
export const LETTER_STATIONS: LetterStation[] = [
  {n: 1, city: '北京', code: 'PEK', letters: [row('来信读者A', 1, '来自来信读者A的祝福'), row('来信读者B', 2)]},
  {n: 2, city: '重庆', code: 'CKG', letters: [row('单品作者K'), row('来信读者D', 2)]},
  {n: 3, city: '上海', code: 'SHA', letters: [row('单品作者B'), row('单品作者C', 2)]},
  {n: 4, city: '成都', code: 'CTU', letters: [row('来信读者F'), row('来信读者G', 2)]},
  {n: 5, city: '黄山', code: 'TXN', letters: [row('来信读者H'), row('来信读者J', 2)]},
];
const CN = ['零', '一', '二', '三', '四', '五'];

export const LETTERS_FRAMES = 480;

// ───────── 配色：real = 航空信本色（红蓝斜纹、红邮编框、蓝签条）；green = 三档绿版（照巴西航空信绿黄斜纹的路子） ─────────
export type LetterTone = 'real' | 'green';
const RED = '#c94a3b', BLUE = '#2f58a3';
const TONE: Record<LetterTone, {a: string; b: string; label: string; zip: string; fwd: string; mark: string}> = {
  real: {a: RED, b: BLUE, label: BLUE, zip: RED, fwd: RED, mark: '#3e4a30'},
  green: {a: V.g, b: '#e6c24a', label: V.deep, zip: V.g, fwd: V.deep, mark: V.ink},
};

// ───────── 邮票和日戳（检查点 6：小于 24 的字全去掉，邮票只留齿孔、画面和面值，日戳只留双圈、横栏和日期） ─────────
// 信封停稳时缩放 .86，所以信封坐标里的字至少 28（屏上 ≥ 24）。画面是这一站的地标章剪影（paper 的 SIL，只读引用）
export const AirStamp: React.FC<{code: string; w: number; id: string; value: string; ground: string}> = ({code, w, id, value, ground}) => {
  const h = w * 1.2, r = w * .03, pitch = r * 2.6;
  const holes = (len: number) => Array.from({length: Math.floor(len / pitch)}, (_, i) => (len - Math.floor(len / pitch) * pitch) / 2 + pitch * (i + .5));
  const m = w * .085, iw = w - m * 2, ih = h - m * 2;
  return (
    <svg width={w} height={h} style={{overflow: 'visible', display: 'block'}}>
      <defs>
        <mask id={`${id}-perf`} maskUnits="userSpaceOnUse" x={-5} y={-5} width={w + 10} height={h + 10}>
          <rect width={w} height={h} fill="white" />
          {holes(w).map((x) => <React.Fragment key={x}><circle cx={x} cy={0} r={r} fill="black" /><circle cx={x} cy={h} r={r} fill="black" /></React.Fragment>)}
          {holes(h).map((y) => <React.Fragment key={y}><circle cx={0} cy={y} r={r} fill="black" /><circle cx={w} cy={y} r={r} fill="black" /></React.Fragment>)}
        </mask>
        <mask id={`${id}-sil`} maskUnits="userSpaceOnUse" x={m} y={m} width={iw} height={ih}>
          <rect x={m} y={m} width={iw} height={ih} fill="black" />
          <g transform={`translate(${m + iw * .12} ${m + ih * .3}) scale(${(iw * .76) / 200})`}>{SIL[code].body}</g>
        </mask>
      </defs>
      <g mask={`url(#${id}-perf)`}>
        <rect width={w} height={h} fill={V.paper} />
        <rect x={m} y={m} width={iw} height={ih} fill={ground} />
        <rect x={m} y={m} width={iw} height={ih} fill={V.cream} mask={`url(#${id}-sil)`} />
        <text x={m + w * .07} y={m + 31} fill={V.cream} style={{...FY(700), fontSize: 30} as React.CSSProperties}>{value}</text>
      </g>
    </svg>
  );
};
/** 销票日戳：外圈粗、内圈细，中间一道横栏写日期（只写 10.27，够 28） */
export const PostMark: React.FC<{d: number; color: string; date: string}> = ({d, color, date}) => {
  const R = d / 2, band = 22;
  const yc = (y: number) => Math.sqrt(Math.max(0, (R - 9) ** 2 - y * y));
  return (
    <svg width={d} height={d} style={{overflow: 'visible', display: 'block'}}>
      <circle cx={R} cy={R} r={R - 2} fill="none" stroke={color} strokeWidth={3.6} />
      <circle cx={R} cy={R} r={R - 9} fill="none" stroke={color} strokeWidth={1.8} />
      {[-band, band].map((y) => <line key={y} x1={R - yc(y)} x2={R + yc(y)} y1={R + y} y2={R + y} stroke={color} strokeWidth={2.2} />)}
      {/* 上下两格各一颗四角星（日戳上原本写地名的地方，换成图案） */}
      {[-1, 1].map((s) => {
        const y = R + s * (band + (R - 9 - band) / 2), z = 9;
        return <path key={s} d={`M${R},${y - z} Q${R},${y} ${R + z * .62},${y} Q${R},${y} ${R},${y + z} Q${R},${y} ${R - z * .62},${y} Q${R},${y} ${R},${y - z} Z`} fill={color} />;
      })}
      <text x={R} y={R + 11} textAnchor="middle" fill={color} style={{...FY(700), fontSize: 30, letterSpacing: '.02em'} as React.CSSProperties}>{date}</text>
    </svg>
  );
};

// ───────── 航空信（信封坐标 900 × 450，约 220 × 110 mm 的 4 倍） ─────────
const EW = 900, EH = 450, BAND = 22;
const ZIP = '102700';                          // 邮编：10 月 27 日
/** 一封航空信的正面。fwd = 转寄章的状态（{s, o}，null 是还没盖），strike = 原地址的两道划线画到哪（0–1） */
const Airmail: React.FC<{st: LetterStation; i: 0 | 1; tone: LetterTone; fwd: {s: number; o: number} | null; strike: number; id: string}> = ({st, i, tone, fwd, strike, id}) => {
  const T = TONE[tone], L = st.letters[i];
  const s = 15;                                // 斜纹宽（沿 45° 量）
  const r = (k: number) => rand(st.n * 31 + i * 7 + k * 3);
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: EW, height: EH}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: 6, overflow: 'hidden', background: V.paper}}>
        <svg width={EW} height={EH} style={{position: 'absolute', inset: 0}}>
          <defs>
            <pattern id={`${id}-st`} width={s * 4} height={s * 4} patternUnits="userSpaceOnUse" patternTransform={`rotate(45) translate(${i * s} 0)`}>
              <rect width={s * 4} height={s * 4} fill={V.paper} />
              <rect x={0} width={s} height={s * 4} fill={T.a} /><rect x={s * 2} width={s} height={s * 4} fill={T.b} />
            </pattern>
            <mask id={`${id}-m`}><rect width={EW} height={EH} fill="white" /><rect x={BAND} y={BAND} width={EW - BAND * 2} height={EH - BAND * 2} fill="black" /></mask>
          </defs>
          <rect width={EW} height={EH} fill={`url(#${id}-st)`} mask={`url(#${id}-m)`} />
          {/* 左上六个邮编框（红），手写 102700 */}
          {Array.from({length: 6}, (_, k) => (
            <g key={k} transform={`translate(${50 + k * 48} 50)`}>
              <rect width={40} height={46} fill="none" stroke={T.zip} strokeWidth={2.6} />
              <text x={20 + (r(k) - .5) * 4} y={36 + (r(k + 9) - .5) * 3} textAnchor="middle" fill={V.ink} transform={`rotate(${(r(k + 20) - .5) * 8} 20 24)`} style={{...FY(700), fontSize: 32} as React.CSSProperties}>{ZIP[k]}</text>
            </g>
          ))}
        </svg>
        {/* 右上两枚邮票：这一站的城市票 + 须弥票（面值 80 摩拉，只写数字） */}
        {[st.code, 'SMR'].map((c, k) => (
          <div key={c} style={{position: 'absolute', left: [664, 774][k], top: [42, 38][k], transform: `rotate(${[-2.2, 2.4][k] + (r(30 + k) - .5) * 1.5}deg)`, filter: `drop-shadow(-2px 3px 0 ${mixc(V.shadow, V.paper, .3)})`}}>
            <AirStamp code={c} w={100} id={`${id}-ps${k}`} value="80" ground={k ? V.deep : V.g} />
          </div>
        ))}
        {/* 销票：日戳压在第一枚邮票左沿，机盖波浪线往右扫过两枚邮票 */}
        <div style={{position: 'absolute', left: 562, top: 62, opacity: .82, transform: `rotate(${-8 + r(40) * 6}deg)`}}>
          <PostMark d={140} color={T.mark} date="10.27" />
        </div>
        <svg width={EW} height={EH} style={{position: 'absolute', inset: 0, opacity: .72}}>
          {Array.from({length: 4}, (_, j) => {
            let d = '';
            for (let x = 708; x <= 884; x += 6) d += `${x === 708 ? 'M' : 'L'}${x},${88 + j * 22 + Math.sin(((x - 708) / 58) * Math.PI * 2) * 5.5}`;
            return <path key={j} d={d} fill="none" stroke={T.mark} strokeWidth={3.2} strokeLinecap="round" />;
          })}
        </svg>
        {/* 收信人：原地址（转寄时划掉）+ 纳西妲 收 */}
        <div style={{position: 'absolute', left: 64, top: 136, ...FY(700), fontSize: 32, color: V.ink, whiteSpace: 'nowrap'}}>须弥城·净善宫</div>
        <svg width={EW} height={EH} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          {[0, 1].map((j) => {
            const q = Math.max(0, Math.min(1, strike * 2 - j));
            if (q <= 0) return null;
            const x0 = 58, x1 = 58 + 222 * q, y = 156 + j * 9 + (r(50 + j) - .5) * 3;
            return <path key={j} d={`M${x0},${y + 2} Q${(x0 + x1) / 2},${y - 2} ${x1},${y + (j ? 1 : -1)}`} fill="none" stroke={T.fwd} strokeWidth={3.4} strokeLinecap="round" opacity={.9} />;
          })}
        </svg>
        <div style={{position: 'absolute', left: 64, top: 192, display: 'flex', alignItems: 'baseline', gap: 14, whiteSpace: 'nowrap'}}>
          <span style={{...FY(700), fontSize: 46, color: V.ink}}>纳西妲</span><span style={{...FY(700), fontSize: 32, color: V.ink}}>收</span>
        </div>
        {/* 转寄章：双线圆角框，转寄 + 这一站 */}
        {fwd && fwd.o > 0 && (
          <div style={{position: 'absolute', left: 312, top: 116, width: 214, height: 104, opacity: fwd.o, transform: `rotate(${-6 + (r(60) - .5) * 3}deg) scale(${fwd.s})`, transformOrigin: '50% 50%'}}>
            <div style={{position: 'absolute', inset: 0, border: `3.4px solid ${T.fwd}`, borderRadius: 12}} />
            <div style={{position: 'absolute', inset: 7, border: `1.8px solid ${T.fwd}`, borderRadius: 7}} />
            <div style={{position: 'absolute', left: 0, right: 0, top: 13, textAlign: 'center', ...FY(700), fontSize: 36, letterSpacing: '.3em', paddingLeft: '.3em', color: T.fwd}}>转寄</div>
            <div style={{position: 'absolute', left: 0, right: 0, top: 56, textAlign: 'center', ...FY(700), fontSize: 28, color: T.fwd, whiteSpace: 'nowrap'}}>{`第${CN[st.n]}站·${st.city}`}</div>
          </div>
        )}
        {/* 左下「航空 PAR AVION」签条 */}
        <div style={{position: 'absolute', left: 48, top: 314, width: 190, height: 90, borderRadius: 6, background: T.label}}>
          <div style={{position: 'absolute', left: 0, right: 0, top: 6, textAlign: 'center', ...FY(700), fontSize: 36, letterSpacing: '.5em', paddingLeft: '.5em', color: V.paper}}>航空</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 50, textAlign: 'center', ...FY(700), fontSize: 28, letterSpacing: '.06em', color: V.paper}}>PAR AVION</div>
        </div>
        {/* 右下寄信人：来信观众的名字（这张卡上最大的字） */}
        <div style={{position: 'absolute', right: 52, top: 282, textAlign: 'right', whiteSpace: 'nowrap'}}>
          <div style={{...FY(700), fontSize: 28, color: V.g}}>寄自</div>
          <div style={{...FY(700), fontSize: 54, color: V.ink, marginTop: 4, lineHeight: 1.1}}>{L.from}</div>
        </div>
      </div>
    </div>
  );
};

// ───────── 信纸（来信视频里那张：1080p 下 x 74–1384、y 66–980，米白，左上标题、一道分隔线、底下页脚） ─────────
const PAPER = {x: 74, y: 66, w: 1310, h: 914};
const PAPER_C = {bg: '#f6f2e5', back: '#ebe6d3', title: '#566652', rule: '#d9d6c1', foot: '#8f9a86'};
const H3 = PAPER.h / 3;
const PaperFace: React.FC<{L: LetterRow; bare?: boolean}> = ({L, bare}) => (
  <div style={{position: 'absolute', left: 0, top: 0, width: PAPER.w, height: PAPER.h, background: bare ? undefined : PAPER_C.bg}}>
    <div style={{position: 'absolute', left: 54, top: 36, ...FY(700), fontSize: 38, color: PAPER_C.title, whiteSpace: 'nowrap'}}>{L.title}</div>
    <div style={{position: 'absolute', left: 50, right: 50, top: 104, height: 2.5, background: PAPER_C.rule}} />
    <div style={{position: 'absolute', left: 54, top: PAPER.h - 74, ...FY(700), fontSize: 24, color: PAPER_C.foot}}>叶间来信 / 2026</div>
    <div style={{position: 'absolute', right: 54, top: PAPER.h - 74, ...FY(700), fontSize: 24, color: PAPER_C.foot}}>{`信纸 1 / ${L.pages}`}</div>
  </div>
);
/** 三折信纸：top = 上折页的角度（-180 折在前面 → 0 展开），bot = 下折页（180 → 0）。上下折页绕折线转，各自带透视；
 *  折到一半时折页侧对镜头、暗一点。背面是略深的米色 */
/** 第九轮：信纸里面 = 来信视频第一帧。图按「信纸放大到 KS、居中」时正好铺满 1920 × 1080 的位置贴在信纸上（上下各留一截纸边，最后在画外） */
const KS = Math.max(1920 / PAPER.w, 1080 / PAPER.h);
const InnerFace: React.FC<{L: LetterRow; src: string; veil: number}> = ({L, src, veil}) => (
  <div style={{position: 'absolute', left: 0, top: 0, width: PAPER.w, height: PAPER.h, background: PAPER_C.bg}}>
    <Img src={src} style={{position: 'absolute', left: PAPER.w / 2 - 960 / KS, top: PAPER.h / 2 - 540 / KS, width: 1920 / KS, height: 1080 / KS}} />
    <div style={{position: 'absolute', inset: 0, background: PAPER_C.bg, opacity: veil}} />
    <div style={{position: 'absolute', left: 54, top: 30, ...FY(700), fontSize: 38, color: PAPER_C.title, whiteSpace: 'nowrap'}}>{L.title}</div>
  </div>
);
const FoldedPaper: React.FC<{L: LetterRow; top: number; bot: number; inner?: {src: string; veil: number}}> = ({L, top, bot, inner}) => {
  const panel = (k: 0 | 1 | 2, ang: number) => {
    const back = Math.abs(ang) > 90;
    const shade = Math.abs(Math.sin((ang * Math.PI) / 180)) * .16;
    return (
      <div key={k} style={{position: 'absolute', left: 0, top: k * H3, width: PAPER.w, height: H3 + (k === 1 ? 0 : .5), overflow: 'hidden', borderRadius: k === 0 ? '16px 16px 0 0' : k === 2 ? '0 0 16px 16px' : 0,
        transformOrigin: k === 0 ? '50% 100%' : '50% 0%', transform: k === 1 ? undefined : `rotateX(${ang}deg)`, background: back ? PAPER_C.back : undefined}}>
        {!back && <div style={{position: 'absolute', left: 0, top: -k * H3}}>{inner ? <InnerFace L={L} src={inner.src} veil={inner.veil} /> : <PaperFace L={L} />}</div>}
        {back && <div style={{position: 'absolute', inset: 0, transform: 'scaleY(-1)'}} />}
        <div style={{position: 'absolute', inset: 0, background: '#5b5a3a', opacity: shade}} />
      </div>
    );
  };
  // 叠放次序：中间一页在最底；没展开的折页压在它前面，上折页在最外
  const order: (0 | 1 | 2)[] = [1, 2, 0];
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: PAPER.w, height: PAPER.h, perspective: 2400, perspectiveOrigin: `50% 50%`}}>
      {order.map((k) => panel(k, k === 0 ? top : k === 2 ? bot : 0))}
    </div>
  );
};

// ───────── 夜景：这一站的城市夜（背景库长卷只读引用），天、星星、月亮这里画 ─────────
// 检查点 6（协调审查：夜景太亮太绿，天坛、城楼剪影几乎看不见）：城市分前后两次画——远的一排（地标那排）提一点、像隔着夜雾，
// 近处的街区和水压暗到接近 ink，地标的剪影才压得出层次；灯（lights）最后单画、不压暗
type CityNight = {x: number; back: (f: number) => React.ReactNode; front: (f: number) => React.ReactNode; lights: (f: number) => React.ReactNode};
// 北京长卷检查点 7 起祈年殿的窗也亮（svg 把它做成第二屏的暖焦点）。来信卡里鼓楼、祈年殿同在一屏，又有露台的灯泡和烛火，
// 暖点太多、从信封旁边抢眼：祈年殿那几盏（qnd / qndm / qndt）压到四成，别的窗和 lights={.16} 时一样
const BJ_LETTER_LIGHTS = BJ_WINDOWS.map((w) => Math.max(0, Math.min(1, (.16 - w.t) / .14)) * (w.id.startsWith('qnd') ? .4 : 1));
const CITY_NIGHT: Record<string, CityNight> = {
  PEK: {x: 620,
    back: (f) => <BeijingBg night={1} moon={false} f={f} layers={['far', 'cbd']} id="a3bjb" />,
    front: (f) => <BeijingBg night={1} moon={false} f={f} layers={['city', 'water', 'mid']} id="a3bjf" />,
    lights: (f) => <BeijingBg night={1} lights={BJ_LETTER_LIGHTS} moon={false} f={f} layers={['lights']} id="a3bjl" />},
  CKG: {x: 0,
    back: (f) => <ChongqingBg night={1} moon={false} f={f} layers={['far', 'city']} id="a3cqb" />,
    front: (f) => <ChongqingBg night={1} moon={false} f={f} layers={['track', 'liziba', 'water', 'river']} id="a3cqf" />,
    lights: (f) => <ChongqingBg night={1} lights={.16} moon={false} f={f} layers={['lights']} id="a3cql" />},
  SHA: {x: 620,
    back: (f) => <ShanghaiBg night={1} moon={false} f={f} layers={['far', 'ljz']} id="a3shb" />,
    front: (f) => <ShanghaiBg night={1} moon={false} f={f} layers={['city', 'water', 'bank']} id="a3shf" />,
    lights: (f) => <ShanghaiBg night={1} lights={.12} moon={false} f={f} layers={['lights']} id="a3shl" />},
  CTU: {x: 140,
    back: (f) => <ChengduBg night={1} moon={false} f={f} layers={['far', 'city']} id="a3cdb" />,
    front: (f) => <ChengduBg night={1} moon={false} f={f} layers={['town', 'water', 'base']} id="a3cdf" />,
    lights: (f) => <ChengduBg night={1} lights={.16} moon={false} f={f} layers={['lights']} id="a3cdl" />},
  TXN: {x: 0, back: () => null, front: () => null, lights: () => null},   // 黄山用 svg 会话专门画的一屏夜景 HuangshanNight（自带天、月、星），见 NightBack
};
/** 第十轮（用户：「45 的背景很好看啊，为什么不改成白天用到……44？这样 45 还能无缝切换？」）：45 那幅成都夜景的白天版——
 *  同一套分层、同一个横移量和视差（远处 0.6 倍），给 44 收卡当背景。drift 照 45 的走法（每帧 0.12 px），44 最后一帧 drift = 0，
 *  正好是 45 第 0 帧；45 开头从 44 最后一帧「天黑下来」，就是同一幅画从白天暗成夜里 */
export const LetterCityDay: React.FC<{f: number; drift: number}> = ({f, drift}) => {
  const x = CITY_NIGHT.CTU.x;
  return (
    <>
      <div style={{position: 'absolute', left: 0, top: 0, transform: `translateX(${-x - drift * .6}px)`}}><ChengduBg day="green" moon={false} f={f} layers={['sky', 'far', 'city']} id="a3cdbD" /></div>
      <div style={{position: 'absolute', left: 0, top: 0, transform: `translateX(${-x - drift}px)`}}><ChengduBg day="green" moon={false} f={f} layers={['town', 'water', 'base']} id="a3cdfD" /></div>
      {/* 太阳挂在 45 月亮的位置：天黑下来时太阳的地方换成月亮 */}
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <defs><radialGradient id="a3-sun" cx={MOON.x} cy={MOON.y} r={300} gradientUnits="userSpaceOnUse"><stop offset=".2" stopColor={V.cream} stopOpacity={.3} /><stop offset="1" stopColor={V.cream} stopOpacity={0} /></radialGradient></defs>
        <circle cx={MOON.x} cy={MOON.y} r={300} fill="url(#a3-sun)" />
        <circle cx={MOON.x} cy={MOON.y} r={MOON.r} fill={WARM} />
      </svg>
    </>
  );
};
export const LETTER_DRIFT = .12;
const NIGHT = '#2c3b00';                       // 往下压的夜色（和 svg 会话黄山夜景同一个）
// 天照共用规范夜景：deep 往 gd 走一点点（比开场浅一档：近景叶子和城的剪影是 ink，要衬得出来）
const SKY_TOP = V.deep, SKY_LOW = mixc(V.deep, V.gd, .4);
const MOON = {x: 1790, y: 132, r: 64};          // 检查点 6：信封放大后往右上让
const NightBack: React.FC<{st: LetterStation; f: number; drift: number}> = ({st, f, drift}) => {
  const c = CITY_NIGHT[st.code];
  // 黄山：整屏用 HuangshanNight，各层按远近慢慢往左漂（视差），云海自己漂
  if (st.code === 'TXN') return <HuangshanNight f={f} lights={.9} id="a3hsn" shift={{far: -drift * .25, peaks: -drift * .5, clouds: -drift * .8, near: -drift * 1.3}} />;
  return (
    <>
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <defs>
          <linearGradient id="a3-sky" x1="0" x2="0" y1="0" y2="1">
            <stop offset=".04" stopColor={mixc(V.ink, NIGHT, .72)} /><stop offset=".5" stopColor={mixc(V.ink, NIGHT, .3)} /><stop offset=".86" stopColor={mixc(V.ink, V.deep, .42)} />
          </linearGradient>
          <radialGradient id="a3-moon" cx={MOON.x} cy={MOON.y} r={420} gradientUnits="userSpaceOnUse">
            <stop offset=".12" stopColor={V.mid} stopOpacity={.24} /><stop offset=".4" stopColor={V.mid} stopOpacity={.08} /><stop offset="1" stopColor={V.cream} stopOpacity={0} />
          </radialGradient>
        </defs>
        <rect width={1920} height={1080} fill="url(#a3-sky)" />
        <circle cx={MOON.x} cy={MOON.y} r={420} fill="url(#a3-moon)" />
        <StarField f={f} />
        <path d={`M${MOON.x},${MOON.y - MOON.r} A${MOON.r},${MOON.r} 0 1 1 ${MOON.x - MOON.r * .86},${MOON.y + MOON.r * .5} A${MOON.r * .92},${MOON.r * .92} 0 0 0 ${MOON.x},${MOON.y - MOON.r} Z`} fill={mixc(V.cream, V.mid, .55)} />
      </svg>
      <div style={{position: 'absolute', left: 0, top: 0, transform: `translateX(${-c.x - drift * .6}px)`, filter: 'brightness(.86) saturate(.85)'}}>{c.back(f)}</div>
      <div style={{position: 'absolute', left: 0, top: 0, transform: `translateX(${-c.x - drift}px)`, filter: 'brightness(.5) saturate(.9)'}}>{c.front(f)}</div>
      <div style={{position: 'absolute', left: 0, top: 0, transform: `translateX(${-c.x - drift}px)`}}>{c.lights(f)}</div>
    </>
  );
};

// ───────── 对角近景（检查点 6：须弥阔叶换成咖啡馆露台） ─────────
// 设定：纳西妲在这座城的咖啡馆读信，这一卡的机位就是坐在咖啡馆露台上往外看城市的夜。
//   左上：条纹遮阳棚的一角（底面 + 前沿一排荷叶边），荷叶边下挂一串小灯泡；右下：小圆桌的一角，一杯咖啡（热气）和一只玻璃烛杯。
// 夜里遮阳棚被自己的灯泡从底下照亮（比天亮一点、偏暖），桌子是剪影、只留一道桌沿亮边；暖色只有灯泡和烛火（共用规范的 #f2d16b）。
// 实物照现实的咖啡馆露台：荷叶边一个波对一条纹、两色相间，小灯泡挂在荷叶边下沿、每两个波一个挂点、中间垂一点。
const AWN_A = {x: 0, y: 300}, AWN_B = {x: 380, y: 0}, AWN_EXT = 90, AWN_N = 9, AWN_DROP = 46;
const AWN_C = {a: mixc(V.ink, V.deep, .3), b: mixc(V.ink, V.light, .2)};
const Awning: React.FC<{f: number}> = ({f}) => {
  const len = Math.hypot(AWN_B.x - AWN_A.x, AWN_B.y - AWN_A.y);
  const u = {x: (AWN_B.x - AWN_A.x) / len, y: (AWN_B.y - AWN_A.y) / len}, n = {x: -u.y, y: u.x};
  const L = len + AWN_EXT * 2, sw = L / AWN_N, bulge = sw * .36;
  const at = (s: number, d = 0) => ({x: AWN_A.x + u.x * (s - AWN_EXT) + n.x * d, y: AWN_A.y + u.y * (s - AWN_EXT) + n.y * d});
  const pt = (p: {x: number; y: number}) => `${p.x.toFixed(2)},${p.y.toFixed(2)}`;
  const flutter = (i: number) => 1.4 * Math.sin(f / 37 + i * .9);          // 荷叶边下沿极轻的起伏
  const under = (c: string) => mixc(mixc(c, V.ink, .55), '#1d2600', .18);   // 底面背着灯，比荷叶边暗一大截
  const stripes = Array.from({length: AWN_N}, (_, i) => {
    const p0 = at(i * sw), p1 = at((i + 1) * sw), q0 = at(i * sw, -900), q1 = at((i + 1) * sw, -900);
    const d0 = at(i * sw, AWN_DROP), d1 = at((i + 1) * sw, AWN_DROP), k = (bulge + flutter(i)) * 4 / 3;
    const scallop = `M${pt(p0)} L${pt(p1)} L${pt(d1)} C${pt({x: d1.x + n.x * k, y: d1.y + n.y * k})} ${pt({x: d0.x + n.x * k, y: d0.y + n.y * k})} ${pt(d0)} Z`;
    const c = i % 2 ? AWN_C.b : AWN_C.a;
    return {under: <path key={`u${i}`} d={`M${pt(p0)} L${pt(p1)} L${pt(q1)} L${pt(q0)} Z`} fill={under(c)} />, front: <path key={`f${i}`} d={scallop} fill={c} />, d0, d1};
  });
  // 灯泡：每两个波一个挂点（荷叶边下沿正中），挂点之间电线垂下来，垂得最低处再挂一颗
  const hooks = stripes.filter((_, i) => i % 2 === 1).map((s) => ({x: (s.d0.x + s.d1.x) / 2 + n.x * bulge, y: (s.d0.y + s.d1.y) / 2 + n.y * bulge}));
  const SAG = 30;
  const bulbs: {x: number; y: number; k: number}[] = [];
  let wire = '';
  hooks.forEach((h, i) => {
    bulbs.push({x: h.x, y: h.y + 10, k: i * 2});
    if (i < hooks.length - 1) {
      const g = hooks[i + 1], mx = (h.x + g.x) / 2, my = (h.y + g.y) / 2 + SAG * 2;
      wire += `M${pt(h)} Q${mx.toFixed(2)},${my.toFixed(2)} ${pt(g)} `;
      bulbs.push({x: mx, y: (h.y + g.y) / 2 + SAG + 10, k: i * 2 + 1});
    }
  });
  const glow = (k: number) => .82 + .18 * Math.sin(f / 23 + k * 1.9) * Math.sin(f / 9.7 + k);
  return (
    <g>
      <defs>
        <linearGradient id="a3-awn-deep" gradientUnits="userSpaceOnUse" x1={at(L / 2).x} y1={at(L / 2).y} x2={at(L / 2, -260).x} y2={at(L / 2, -260).y}>
          <stop offset="0" stopColor="#1d2600" stopOpacity={0} /><stop offset="1" stopColor="#1d2600" stopOpacity={.45} />
        </linearGradient>
        <radialGradient id="a3-bulb"><stop offset="0" stopColor={WARM} stopOpacity={.5} /><stop offset=".45" stopColor={WARM} stopOpacity={.14} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient>
      </defs>
      {stripes.map((s) => s.under)}
      {/* 底面越往里越暗 */}
      <path d={`M${pt(at(0, -4))} L${pt(at(L, -4))} L${pt(at(L, -900))} L${pt(at(0, -900))} Z`} fill="url(#a3-awn-deep)" />
      {stripes.map((s) => s.front)}
      {/* 荷叶边和底面的接缝：一道暗线 */}
      <path d={`M${pt(at(0))} L${pt(at(L))}`} stroke={mixc(V.ink, '#1d2600', .3)} strokeWidth={3} />
      {/* 荷叶边被灯泡从下面照亮：沿下沿一道暖光 */}
      {bulbs.map((b) => <circle key={`h${b.k}`} cx={b.x} cy={b.y - 26} r={70} fill="url(#a3-bulb)" opacity={.55 * glow(b.k)} />)}
      <path d={wire} fill="none" stroke={mixc(V.ink, V.deep, .1)} strokeWidth={2.4} />
      {bulbs.map((b) => (
        <g key={b.k} transform={`translate(${b.x} ${b.y})`}>
          <circle r={34} fill="url(#a3-bulb)" opacity={glow(b.k)} />
          <rect x={-3.5} y={-12} width={7} height={8} rx={1.5} fill={mixc(V.ink, V.deep, .1)} />
          <ellipse cx={0} cy={2} rx={7} ry={8.5} fill={WARM} opacity={.75 + .25 * glow(b.k)} />
          <ellipse cx={-2} cy={0} rx={2.4} ry={3.4} fill={V.cream} opacity={.8} />
        </g>
      ))}
    </g>
  );
};
/** 右下：小圆桌一角 + 一杯咖啡（热气往上飘）+ 玻璃烛杯（烛火轻轻跳） */
const TABLE = {cx: 1910, cy: 1150, rx: 300, ry: 130};
const CafeTable: React.FC<{f: number}> = ({f}) => {
  const ink = mixc(V.ink, '#1d2600', .55), cup = mixc(V.ink, V.light, .4), cupShade = mixc(V.ink, V.light, .22), rim = mixc(V.deep, V.g, .35);
  const C = {x: 1730, y: 1075};                       // 杯碟中心（碟子落在桌面上）
  const fl = .86 + .14 * Math.sin(f / 5.3) * Math.sin(f / 13.1 + 1);
  // 热气（第七轮，用户：「冒热气的效果太过敷衍了」）：三缕，每缕是一条两头尖、中间宽的带子（不是一根细线）。
  // 形状是往上走的波：x 的摆动 = 振幅(越往上越大) × sin(2π(s·圈数 − t·上升速度))，所以弯儿一节节往上爬；上面被气流往右带偏一点（s² 项）。
  // 每缕有自己的寿命（约 3–4 秒一轮）：从杯口长出来、往上伸、断开飘散、淡掉，三缕错开，所以总是断断续续、不会一直挂着。
  const steam = (x0: number, k: number) => {
    const T = 200 + k * 37, life = ((f + k * 71) % T) / T;            // 这一缕走到寿命的哪儿
    const on = Math.sin(Math.PI * life);                               // 长出来 → 最浓 → 散掉
    const reach = .35 + .65 * Math.min(1, life * 1.8);                 // 往上伸到多高（0–1）
    const cut = Math.max(0, life - .55) / .45;                         // 后半程底下先断开、往上散
    const H = 150, N = 30, L: [number, number][] = [], R: [number, number][] = [];
    for (let i = 0; i <= N; i++) {
      const sN = i / N, sH = cut * .6 + sN * (reach - cut * .6);       // 这一点在整缕上的高度（0 = 杯口）
      const amp = 3 + 24 * sH, ph = 2 * Math.PI * (sH * 1.3 - f / (95 + 11 * k)) + k * 2.1;
      const x = x0 + amp * Math.sin(ph) + 22 * sH * sH * (1 + .3 * Math.sin(f / 140 + k)), y = C.y - 70 - H * sH;
      const w = (1.2 + 6.5 * sH) * Math.sin(Math.PI * sN) ** .7;       // 两头尖
      const nx = Math.cos(ph) * amp * 2 * Math.PI * 1.3 / H;            // 沿着带子的斜率，宽度垂直于带子
      const len = Math.hypot(1, nx);
      L.push([x - w / len, y - w * nx / len]); R.push([x + w / len, y + w * nx / len]);
    }
    const d = `M${L.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')} L${R.reverse().map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')} Z`;
    return <path key={k} d={d} fill="url(#a3-steam)" opacity={.85 * on} filter="url(#a3-steam-blur)" />;
  };
  return (
    <g>
      <defs>
        {/* 杯口一截很淡（热气刚出来看不见），往上 1/4 处最浓，再往上散掉 */}
        <linearGradient id="a3-steam" gradientUnits="userSpaceOnUse" x1={0} x2={0} y1={C.y - 70} y2={C.y - 220}>
          <stop offset="0" stopColor={V.cream} stopOpacity={0} /><stop offset=".22" stopColor={V.cream} stopOpacity={.42} />
          <stop offset=".6" stopColor={V.cream} stopOpacity={.2} /><stop offset="1" stopColor={V.cream} stopOpacity={0} />
        </linearGradient>
        <filter id="a3-steam-blur" x="-50%" y="-20%" width="200%" height="140%"><feGaussianBlur stdDeviation={1.6} /></filter>
        <radialGradient id="a3-candle"><stop offset="0" stopColor={WARM} stopOpacity={.55} /><stop offset=".4" stopColor={WARM} stopOpacity={.16} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient>
      </defs>
      {/* 桌面：桌沿一道细亮边 */}
      <ellipse cx={TABLE.cx} cy={TABLE.cy - 4} rx={TABLE.rx} ry={TABLE.ry} fill={rim} />
      <ellipse cx={TABLE.cx} cy={TABLE.cy} rx={TABLE.rx} ry={TABLE.ry} fill={ink} />
      {/* 烛光照在桌面上 */}
      <ellipse cx={1852} cy={1056} rx={150} ry={46} fill="url(#a3-candle)" opacity={.7 * fl} />
      {/* 杯碟 */}
      <ellipse cx={C.x} cy={C.y + 2} rx={74} ry={17} fill={cupShade} />
      <ellipse cx={C.x} cy={C.y - 2} rx={74} ry={15} fill={cup} />
      <path d={`M${C.x + 42},${C.y - 54} C${C.x + 74},${C.y - 58} ${C.x + 72},${C.y - 22} ${C.x + 38},${C.y - 24}`} fill="none" stroke={cupShade} strokeWidth={8} strokeLinecap="round" />
      <path d={`M${C.x - 46},${C.y - 66} L${C.x - 36},${C.y - 10} Q${C.x},${C.y + 2} ${C.x + 36},${C.y - 10} L${C.x + 46},${C.y - 66} Z`} fill={cupShade} />
      {/* 杯身右边被烛光照亮（左边背光一条） */}
      <path d={`M${C.x - 18},${C.y - 66} L${C.x - 12},${C.y - 4} Q${C.x + 14},${C.y - 1} ${C.x + 36},${C.y - 10} L${C.x + 46},${C.y - 66} Z`} fill={cup} />
      <ellipse cx={C.x} cy={C.y - 66} rx={46} ry={11} fill={mixc(cup, V.light, .2)} />
      <ellipse cx={C.x} cy={C.y - 65} rx={40} ry={8.5} fill={mixc(V.ink, '#3a2a10', .35)} />
      {steam(C.x - 14, 0)}{steam(C.x + 6, 1)}{steam(C.x + 20, 2)}
      {/* 玻璃烛杯 */}
      <circle cx={1852} cy={1004} r={92} fill="url(#a3-candle)" opacity={fl} />
      <path d={`M1828,${1000} L1830,${1048} Q1852,${1056} 1874,${1048} L1876,${1000} Z`} fill={mixc(V.ink, WARM, .18)} opacity={.92} />
      <ellipse cx={1852} cy={1000} rx={24} ry={6} fill={mixc(V.ink, WARM, .3)} />
      <path d={`M1852,${1008 - 20 * fl} Q1858,${1004} 1852,${1012} Q1846,${1004} 1852,${1008 - 20 * fl} Z`} fill={WARM} />
    </g>
  );
};
/** 近景：push = 镜头推近时往画面外让（左上往左上、右下往右下，略放大） */
/** 第七轮（用户 09：遮阳棚「那一小个小三角，又有一些视角上的问题……可以稍微再更加大胆一点，表现出咖啡馆的那个顶棚」；「冒热气的效果太过敷衍了」）：
 *  顶棚换成 svg 会话照实拍画的条纹帆布顶棚（坐在棚下往外看，整个上沿都是棚，前沿一排垂边、一条串灯），杯子换成 svg 会话画的白瓷杯，
 *  热气从杯口（cupGeom 给的咖啡面中心）冒出来。推近穿过信纸时顶棚往上让、桌子往右下让。
 *  cup = 右下那张放咖啡的小圆桌要不要画（用户：黄山这张「就不要再展示咖啡了」「也许不需要每个都有咖啡啦」） */
const CUP = {x: 1585, y: 1010, s: 16};
// 第九轮（用户 09：「这个咖啡的设计甚至还不如上一个……新的咖啡冒热气的效果稍微好了一点，但是整个场景的效果真的不如以前」）：
// 换回第六轮那套（左上暗的荷叶边遮阳棚 + 串灯，右下小圆桌剪影上的杯子和玻璃烛杯），热气用第七轮的（CafeTable 里已经是新的）。第七轮的 CafeCanopy / CafeTable2 留着不删
export const CafeCorners: React.FC<{f: number; push: number; cup?: boolean; awning?: boolean; id: string}> = ({f, push, cup = true, awning = true}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
    {awning && <g transform={`translate(${-340 * push} ${-280 * push}) scale(${1 + .15 * push})`}><Awning f={f} /></g>}
    {cup && <g transform={`translate(${360 * push} ${300 * push})`}><CafeTable f={f} /></g>}
  </svg>
);
/** 右下：小圆桌的一角（桌沿一道亮边）+ 白瓷杯（svg）+ 玻璃烛杯 + 热气 */
const CafeTable2: React.FC<{f: number}> = ({f}) => {
  const g = cupGeom(CUP.x, CUP.y, CUP.s), ink = mixc(V.ink, '#1d2600', .55), rim = mixc(V.deep, V.g, .35);
  const fl = .86 + .14 * Math.sin(f / 5.3) * Math.sin(f / 13.1 + 1);
  const steam = (x0: number, k: number) => {
    const T = 200 + k * 37, life = ((f + k * 71) % T) / T, on = Math.sin(Math.PI * life);
    const reach = .35 + .65 * Math.min(1, life * 1.8), cut = Math.max(0, life - .55) / .45;
    const H = 170, N = 30, L: [number, number][] = [], R: [number, number][] = [];
    for (let i = 0; i <= N; i++) {
      const sN = i / N, sH = cut * .6 + sN * (reach - cut * .6);
      const amp = 3 + 26 * sH, ph = 2 * Math.PI * (sH * 1.3 - f / (95 + 11 * k)) + k * 2.1;
      const x = x0 + amp * Math.sin(ph) + 24 * sH * sH * (1 + .3 * Math.sin(f / 140 + k)), y = g.steam.y - 6 - H * sH;
      const w = (1.3 + 7 * sH) * Math.sin(Math.PI * sN) ** .7, nx = Math.cos(ph) * amp * 2 * Math.PI * 1.3 / H, len = Math.hypot(1, nx);
      L.push([x - w / len, y - w * nx / len]); R.push([x + w / len, y + w * nx / len]);
    }
    const d = `M${L.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')} L${R.reverse().map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')} Z`;
    return <path key={k} d={d} fill="url(#a3-steam2)" opacity={.85 * on} filter="url(#a3-steam-blur2)" />;
  };
  return (
    <g>
      <defs>
        <linearGradient id="a3-steam2" gradientUnits="userSpaceOnUse" x1={0} x2={0} y1={g.steam.y} y2={g.steam.y - 180}>
          <stop offset="0" stopColor={V.cream} stopOpacity={0} /><stop offset=".22" stopColor={V.cream} stopOpacity={.42} />
          <stop offset=".6" stopColor={V.cream} stopOpacity={.2} /><stop offset="1" stopColor={V.cream} stopOpacity={0} />
        </linearGradient>
        <filter id="a3-steam-blur2" x="-50%" y="-20%" width="200%" height="140%"><feGaussianBlur stdDeviation={1.6} /></filter>
        <radialGradient id="a3-candle2"><stop offset="0" stopColor={WARM} stopOpacity={.55} /><stop offset=".4" stopColor={WARM} stopOpacity={.16} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient>
      </defs>
      <ellipse cx={1760} cy={1146} rx={520} ry={150} fill={rim} />
      <ellipse cx={1760} cy={1152} rx={520} ry={150} fill={ink} />
      <ellipse cx={1830} cy={1052} rx={190} ry={50} fill="url(#a3-candle2)" opacity={.75 * fl} />
      <CoffeeCup x={CUP.x} y={CUP.y} s={CUP.s} night={1} warm={.8} />
      {steam(g.steam.x - g.steam.rx * .35, 0)}{steam(g.steam.x, 1)}{steam(g.steam.x + g.steam.rx * .35, 2)}
      <circle cx={1830} cy={1000} r={92} fill="url(#a3-candle2)" opacity={fl} />
      <path d="M1806,996 L1808,1044 Q1830,1052 1852,1044 L1854,996 Z" fill={mixc(V.ink, WARM, .18)} opacity={.92} />
      <ellipse cx={1830} cy={996} rx={24} ry={6} fill={mixc(V.ink, WARM, .3)} />
      <path d={`M1830,${1004 - 20 * fl} Q1836,1000 1830,1008 Q1824,1000 1830,${1004 - 20 * fl} Z`} fill={WARM} />
    </g>
  );
};

// ───────── 星光：一颗星亮起（四角星 + 软光晕），再往前飞成信 ─────────
const Glint: React.FC<{x: number; y: number; k: number; id: string}> = ({x, y, k, id}) => {
  if (k <= .001) return null;
  const z = 18 + 46 * k, w = .2;
  const d = `M0,-1 C${w},-${w} ${w},-${w} 1,0 C${w},${w} ${w},${w} 0,1 C-${w},${w} -${w},${w} -1,0 C-${w},-${w} -${w},-${w} 0,-1Z`;
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      <defs>
        <radialGradient id={`${id}-g`}><stop offset="0" stopColor={V.cream} stopOpacity={.55} /><stop offset=".35" stopColor={V.mid} stopOpacity={.16} /><stop offset="1" stopColor={V.mid} stopOpacity={0} /></radialGradient>
      </defs>
      <circle cx={x} cy={y} r={60 + 150 * k} fill={`url(#${id}-g)`} opacity={Math.min(1, k * 1.4)} />
      <path d={d} transform={`translate(${x} ${y}) scale(${z}) rotate(${k * 12})`} fill={V.cream} opacity={Math.min(1, .4 + k)} />
    </svg>
  );
};

// ───────── 时间轴（帧，60 fps，全长 480 = 8 秒） ─────────
// 第七轮：上沿整个是咖啡馆顶棚（前沿 y 250、垂边到 ~300），两颗星挪到顶棚下面露出来的那片夜空里
const STAR = [{x: 560, y: 380}, {x: 1330, y: 350}];
// 检查点 6（协调审查：两封停稳时只占画面约 40% 宽、小字偏小）：停稳时放大到 1.04（单封约 49% 宽），两封再错开一点，后面那封的转寄章不被挡
const SLOT = [{x: 630, y: 678, rot: -3.2, s: 1.04}, {x: 1240, y: 394, rot: 2.6, s: 1.04}];   // 后面那封的「纳西妲 收」整行露在前一封上沿之上
const IN0 = [24, 40], IN_D = 74;             // 两封信从星光里飞出来
const FWD = [128, 148];                       // 转寄章砸下的那一帧（悬 6 帧、落 4 帧）
// 第七轮（用户：「展开信纸之后，其实可以直接做转场，不要先展开信纸看到一个空白，然后再转场」）：
// 两道折页晚一点、快一点地展开（各 26 帧），下折页展平的那一帧（400）就是开始穿过信纸的那一帧，信纸一展平马上透出后面的咖啡馆，不停在空白信纸上
// 第九轮（用户：「展开信封的时候就直接铺满全屏，不要先展开信封让大家看到是一片白的东西，再去给它铺满全屏做转场」）：
// 信纸抽出来以后移到画面正中（折着、普通大小），两道折页展开的同时朝镜头放大，里面就是来信视频第一帧；
// 展开完（第 432 帧）再放大一点到 1.04 × KS 盖满整屏，之后极慢地缓到 1（第 479 帧正好 1:1 = 来信视频第 0 帧）。不再「穿过信纸」
// 折着的时候只放到 0.95（普通大小的一封折好的信，不是满屏一大片白），两道折页展开的同时朝镜头放大，里面的画面随着展开露出来
const T_ASIDE = 232, T_RISE = 272, T_DROP = 318, T_MOVE = 330, D_MV = 54, T_TOP = 392, T_BOT = 395, D_FOLD = 24, T_OPEN = T_BOT + D_FOLD;
const T_GROW0 = T_TOP - 4, T_GROW1 = T_OPEN + 8, S_FOLD = .95;
// 检查点 6：叶形遮罩换成「镜头穿过信纸」—— 信纸停稳，镜头对着信纸先极慢地推、再加速推近（信纸放大、移到正中，62 帧到 1.75 倍，约第 440 帧信纸盖满整屏），
// 信纸上的字先淡，接着信纸像被背后的灯照透一样慢慢变透明、露出后面的咖啡馆（咖啡馆 1:1 不动 = 来信视频第一帧），第 468 帧信纸完全透明
const T_THRU = 1e9, D_THRU = 62, Z_THRU = 1.75, T_VEIL = T_OPEN + 2, D_VEIL = 44;   // 第九轮起不穿过信纸（留着参数，T_THRU 推到画外）
const SCR = {x: 960, y: 540};
const CENTER = {x: 960, y: 648};
const LETTER_IN = .62;                        // 信纸折着在信封里时的缩放
const ZETA = .66, WN = (2 * Math.PI) / 50;     // 弹簧：过冲约 6%
const spring = (t: number) => {
  if (t <= 0) return 0;
  const wd = WN * Math.sqrt(1 - ZETA * ZETA);
  return 1 - Math.exp(-ZETA * WN * t) * (Math.cos(wd * t) + ((ZETA * WN) / wd) * Math.sin(wd * t));
};
const outE = bez(.16, .84, .3, 1), io = bez(.45, 0, .25, 1);

/** 一封信在画面上的样子：位置、缩放、三个转角、星光罩（1 = 全是光，0 = 纸） */
const envPose = (f: number, k: 0 | 1) => {
  const s0 = STAR[k], sl = SLOT[k], t0 = IN0[k];
  const p = prog(f, t0, IN_D, outE), q = spring(f - t0);
  // 从星往下落、带一点弧（两封往各自外侧弯）
  const cx = s0.x + (sl.x - s0.x) * p + Math.sin(Math.PI * p) * (k ? 60 : -80);
  const cy = s0.y + (sl.y - s0.y) * p;
  const breathe = f > t0 + IN_D ? 1 : prog(f, t0 + 30, IN_D - 30);
  const ry = (k ? -15 : 16) * (1 - q) + breathe * .45 * Math.sin(((f - t0) * 2 * Math.PI) / 260 + k);
  const rx = -9 * (1 - q) + breathe * .3 * Math.sin(((f - t0) * 2 * Math.PI) / 310 + 1 + k);
  const rz = sl.rot + (k ? 9 : -12) * (1 - q);
  const s = sl.s * (.05 + .95 * p);
  const light = kf(p, [0, .3, .72], [1, .85, 0]);
  return {x: cx, y: cy, s, rx, ry, rz, light, p};
};

/** 第九轮（用户：「19-20 是不是没做转场？（很多来信活动似乎都是？）」）：来信卡第 0 帧 = 前一段的最后一帧（收卡停在白天的城市长卷上），
 *  前 40 帧天黑下来（那一帧压暗、淡掉，露出夜里的咖啡馆露台），星光在天黑的过程中亮起来。收卡的最后一帧由 scripts/assemble 渲成 prev_<n>.jpg */
const PREV_LAST: Record<number, string> = {1: 'v3x/prog/item-shilihua_last.jpg', 2: 'v3x/anchor/laixin/prev_2.jpg', 3: 'v3x/anchor/laixin/prev_3.jpg', 4: 'v3x/anchor/laixin/prev_4.jpg', 5: 'v3x/prog/main-huangshan_last.jpg'};
const D_DUSK = 40;
/** 第十轮备选（用户 33→34：「衔接转场似乎还没有发挥出手帐本的感觉？能实现吗？做不到就算啦」）：手帐翻页——
 *  33 最后一帧那一页（左边是线圈装订条）沿线圈右边的竖线往左翻过去，翻起来的一面越翻越暗、背面是空白点阵纸，翻过去的地方露出夜里的来信卡；
 *  装订条最后往左滑出画面。合成 A3-Letters-3-Turn，已验收的 A3-Letters-3 不动 */
const TURN_D = 52, SPINE = 182;
const PageTurn: React.FC<{f: number; src: string}> = ({f, src}) => {
  const u = bez(.42, 0, .22, 1)(prog(f, 2, TURN_D)), a = -180 * u;
  const strip = bez(.5, 0, .3, 1)(prog(f, TURN_D - 6, 24));
  const shade = Math.sin(Math.PI * Math.min(1, u * 1.1));
  return (
    <>
      {/* 翻页投在下面那一页（夜景）上的影子：贴着书脊、翻到一半最重 */}
      <div style={{position: 'absolute', left: SPINE, top: 0, width: 520, height: 1080, opacity: .55 * shade * (1 - strip),
        background: 'linear-gradient(90deg, rgba(10,16,0,.85), rgba(10,16,0,0))'}} />
      {/* 装订条（线圈那一截）：不翻，最后往左滑出 */}
      <div style={{position: 'absolute', left: 0, top: 0, width: SPINE, height: 1080, overflow: 'hidden', transform: `translateX(${-260 * strip}px)`, opacity: 1 - strip}}>
        <Img src={src} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />
      </div>
      {u < 1 && (
        <div style={{position: 'absolute', left: SPINE, top: 0, width: 1920 - SPINE, height: 1080, transformOrigin: '0 50%', transformStyle: 'preserve-3d',
          transform: `perspective(7000px) rotateY(${a}deg)`}}>
          {/* 正面：这一页 */}
          <div style={{position: 'absolute', inset: 0, overflow: 'hidden', backfaceVisibility: 'hidden'}}>
            <Img src={src} style={{position: 'absolute', left: -SPINE, top: 0, width: 1920, height: 1080}} />
            <div style={{position: 'absolute', inset: 0, background: `linear-gradient(90deg, rgba(20,30,0,${.1 * shade}), rgba(20,30,0,${.45 * shade}))`}} />
          </div>
          {/* 背面：空白点阵纸 */}
          <div style={{position: 'absolute', inset: 0, backfaceVisibility: 'hidden', transform: 'rotateY(180deg)', background: mixc(V.paper, V.light, .35),
            backgroundImage: `radial-gradient(circle, ${V.mid}bb 2.6px, rgba(0,0,0,0) 3.2px)`, backgroundSize: '44px 44px'}}>
            <div style={{position: 'absolute', inset: 0, background: `linear-gradient(270deg, rgba(20,30,0,${.05 + .35 * (1 - u)}), rgba(20,30,0,${.25 * (1 - u)}))`}} />
          </div>
        </div>
      )}
    </>
  );
};
export const Letters: React.FC<{n: number; tone?: LetterTone; at?: number; turn?: boolean}> = ({n, tone = 'real', at, turn}) => {
  const cur = useCurrentFrame();
  const f = at ?? cur;
  const st = LETTER_STATIONS[n - 1];
  const L = st.letters[0];
  // 镜头：整段极慢推近；城市长卷极慢往左漂
  const cam = 1 + .035 * prog(f, 0, T_MOVE, bez(.4, 0, .6, 1));
  const drift = f * LETTER_DRIFT;
  const nearPush = prog(f, 296, 84, io);
  // 穿过信纸：th 0→1，镜头中心从画面中心移到信纸中心，缩放按对数走（每帧放大的比例匀）
  const th = prog(f, T_THRU, D_THRU, bez(.66, 0, .3, 1));   // 前 15 帧几乎是爬（读得清标题），然后加速
  const Z = Math.exp(Math.log(Z_THRU) * th);
  const PC = {x: PAPER.x + PAPER.w / 2, y: PAPER.y + PAPER.h / 2};
  const pc = {x: SCR.x + (PC.x - SCR.x) * (1 - th) * Z, y: SCR.y + (PC.y - SCR.y) * (1 - th) * Z};   // 信纸中心在屏上的位置
  const veil = 1 - prog(f, T_VEIL, D_VEIL, bez(.42, 0, .5, 1));
  const words = 1 - prog(f, T_THRU, 14, io);
  // 远景跟着推一点点（视差：缩放取 Z 的 0.3 次方、平移取三成）
  const Zb = Math.pow(Z, .3), cb = {x: SCR.x + (PC.x - SCR.x) * th * .3, y: SCR.y + (PC.y - SCR.y) * th * .3};
  const backT = `translate(${SCR.x}px, ${SCR.y}px) scale(${Zb}) translate(${-cb.x}px, ${-cb.y}px)`;
  // 两封信
  const P = [envPose(f, 0), envPose(f, 1)];
  // 两封停稳以后镜头再慢慢推近一点（协调审查：停稳时再推近；也让停着的这三秒一直在动），第二封让开时推近收回去
  const mvA = prog(f, T_ASIDE, 58, io);
  const envPush = 1 + .03 * prog(f, 110, 122, bez(.35, 0, .45, 1)) * (1 - mvA);   // 以两封的中点推，推到最大时四边仍留 ≥ 110 px
  P.forEach((e) => { e.x = 935 + (e.x - 935) * envPush; e.y = 536 + (e.y - 536) * envPush; e.s *= envPush; });
  // 第二封让开：往右滑出画面（越走越快）
  const aside = prog(f, T_ASIDE, 58, EASE.inAccel);
  P[1].x += 1500 * aside; P[1].y -= 60 * aside; P[1].rz += 5 * aside;
  // 第一封移到正中、放大到 1；之后往下落出画面
  const mv = prog(f, T_ASIDE, 58, io);
  P[0].x += (CENTER.x - SLOT[0].x) * mv; P[0].y += (CENTER.y - SLOT[0].y) * mv; P[0].s += (1 - SLOT[0].s) * mv; P[0].rz += (-.6 - SLOT[0].rot) * mv;
  const drop = prog(f, T_DROP, 48, EASE.inAccel);
  P[0].y += 980 * drop; P[0].rz += 6 * drop;
  // 转寄章：悬 6 帧（放大、淡），落 4 帧；落下后信封被压一下（涟漪）
  const fwdOf = (k: 0 | 1) => {
    const t = FWD[k];
    if (f < t - 10) return null;
    const hov = prog(f, t - 10, 6, bez(.33, 1, .68, 1)), sl = prog(f, t - 4, 4, EASE.inAccel);
    return f < t - 4 ? {s: 1.3, o: hov * .22} : {s: 1.3 - .3 * sl, o: .22 + .7 * sl};
  };
  const press = (k: 0 | 1) => (f >= FWD[k] ? Math.exp(-(f - FWD[k]) * .3) : 0);
  const strike = (k: 0 | 1) => prog(f, FWD[k] + 8, 14, bez(.4, 0, .3, 1));
  // 信纸：从信封口抽出 → 飞到来信视频里信纸的位置、展开
  const rise = prog(f, T_RISE, 50, bez(.4, 0, .2, 1));
  const mvL = prog(f, T_MOVE, D_MV, bez(.5, 0, .35, 1));
  const grow = prog(f, T_GROW0, T_GROW1 - T_GROW0, bez(.45, 0, .35, 1)), settle = prog(f, T_GROW1, LETTERS_FRAMES - 1 - T_GROW1, EASE.sineInOut);
  const sL = f < T_GROW0 ? LETTER_IN + (S_FOLD - LETTER_IN) * mvL : f < T_GROW1 ? S_FOLD + (KS * 1.04 - S_FOLD) * grow : KS * (1.04 - .04 * settle);
  const lx0 = CENTER.x, ly0 = CENTER.y - 336 * rise;
  const lx = lx0 + (SCR.x - lx0) * mvL, ly = ly0 + (SCR.y - ly0) * mvL;
  const unf = prog(f, T_TOP, T_OPEN - T_TOP);
  const topA = -180 * (1 - prog(f, T_TOP, D_FOLD, io)), botA = 180 * (1 - prog(f, T_BOT, D_FOLD, io));
  const showLetter = f >= T_RISE && f < T_THRU;
  const envEl = (k: 0 | 1) => {
    const e = P[k];
    if (e.p <= 0 || e.y > 1500 || e.x > 2600) return null;
    return (
      // 第九轮回看（用户 09：「信有点抖动？」）：位置不再用 left / top（浏览器会吸到整像素，信封慢慢漂时隔十几帧跳一下），放进 transform 里
      <div key={k} style={{position: 'absolute', left: 0, top: 0, width: EW, height: EH,
        transform: `translate(${e.x - EW / 2}px, ${e.y - EH / 2}px) rotateX(${e.rx}deg) rotateY(${e.ry}deg) rotateZ(${e.rz}deg) scale(${e.s * (1 - press(k) * .008)})`}}>
        {/* 星光成形时的一圈光 */}
        {e.light > 0 && <div style={{position: 'absolute', left: -EW * .3, top: -EH * .5, width: EW * 1.6, height: EH * 2, background: `radial-gradient(closest-side, ${V.cream}88, ${V.mid}22 60%, transparent)`, opacity: e.light}} />}
        <div style={{position: 'absolute', inset: 0, filter: `drop-shadow(-4px 8px 6px rgba(20,30,0,${.3 * (1 - e.light)})) drop-shadow(-22px 40px 40px rgba(20,30,0,${.32 * (1 - e.light)}))`}}>
          <Airmail st={st} i={k} tone={tone} fwd={fwdOf(k)} strike={strike(k)} id={`a3-${n}-${k}-${tone}`} />
        </div>
        {e.light > 0 && <div style={{position: 'absolute', inset: 0, borderRadius: 6, background: V.cream, opacity: e.light}} />}
      </div>
    );
  };
  // 星光的尾迹：沿路径往回几粒小光点
  const trail = (k: 0 | 1) => {
    const t0 = IN0[k];
    if (f < t0 || f > t0 + 60) return null;
    return Array.from({length: 7}, (_, j) => {
      const ff = f - j * 3;
      if (ff < t0) return null;
      const e = envPose(ff, k);
      const o = (1 - j / 7) * (1 - prog(f, t0 + 30, 30)) * .7;
      return <circle key={j} cx={e.x} cy={e.y} r={7 - j * .7} fill={V.cream} opacity={o} />;
    });
  };
  return (
    <AbsoluteFill style={{background: mixc(V.ink, NIGHT, .5), overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: backT, transformOrigin: '0 0'}}>
        <div style={{position: 'absolute', inset: 0, transform: `scale(${cam})`, transformOrigin: '960px 560px'}}>
          <NightBack st={st} f={f} drift={drift} />
          <Glint x={STAR[0].x} y={STAR[0].y} k={kf(f, [IN0[0] - 20, IN0[0], IN0[0] + 16], [0, 1, 0])} id="a3g0" />
          <Glint x={STAR[1].x} y={STAR[1].y} k={kf(f, [IN0[1] - 20, IN0[1], IN0[1] + 16], [0, 1, 0])} id="a3g1" />
        </div>
      </div>
      {/* 顶棚和串灯在信封、信纸后面：信是最近的主体，串灯不能横过信纸 */}
      {nearPush < 1 && (
        <div style={{position: 'absolute', inset: 0, transform: `scale(${cam})`, transformOrigin: '960px 560px'}}>
          {/* 第九轮回看（用户 53：「去掉左上角的雨棚一样的东西（有动画的那个，带灯的）」）：黄山这一张咖啡桌、遮阳棚都不要 */}
          <CafeCorners f={f} push={nearPush} cup={n !== 5} awning={n !== 5} id={`l${n}`} />
        </div>
      )}
      {turn && PREV_LAST[n] && f < TURN_D + 20 && <PageTurn f={f} src={staticFile(PREV_LAST[n])} />}
      {!turn && f < D_DUSK && PREV_LAST[n] && (() => {
        const d = prog(f, 0, D_DUSK, EASE.sineInOut);
        return <Img src={staticFile(PREV_LAST[n])} style={{position: 'absolute', inset: 0, width: 1920, height: 1080, opacity: 1 - d, filter: `brightness(${1 - .55 * d}) saturate(${1 - .3 * d})`}} />;
      })()}
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>{trail(0)}{trail(1)}</svg>
      <div style={{position: 'absolute', inset: 0, perspective: 2000, perspectiveOrigin: '960px 540px'}}>
          {envEl(1)}
          {showLetter && (
            <div style={{position: 'absolute', left: 0, top: 0, width: PAPER.w, height: PAPER.h, transform: `translate(${lx - PAPER.w / 2}px, ${ly - PAPER.h / 2}px) scale(${sL}) rotate(${-.6 * (1 - mvL)}deg)`,
              filter: `drop-shadow(-4px 8px 6px rgba(20,30,0,.22)) drop-shadow(-20px 40px 44px rgba(20,30,0,${.28 * mvL}))`}}>
              <FoldedPaper L={L} top={topA} bot={botA} inner={{src: staticFile(`v3x/anchor/laixin/cafe_${n}.jpg`), veil: .3 * (1 - unf)}} />
            </div>
          )}
          {envEl(0)}
      </div>
      {/* 穿过信纸：信纸这块就是窗，后面是咖啡馆（来信视频第一帧，1:1 不动；现在是预览里截的占位） */}
      {f >= T_THRU && (() => {
        const w = PAPER.w * Z, h = PAPER.h * Z, x0 = pc.x - w / 2, y0 = pc.y - h / 2;
        return (
          <div style={{position: 'absolute', left: x0, top: y0, width: w, height: h,
            filter: th < 1 ? `drop-shadow(-4px 8px 6px rgba(20,30,0,${.22 * (1 - th)})) drop-shadow(-20px 40px 44px rgba(20,30,0,${.28 * (1 - th)}))` : undefined}}>
            <div style={{position: 'absolute', inset: 0, borderRadius: 16 * Z, overflow: 'hidden'}}>
              <Img src={staticFile(`v3x/anchor/laixin/cafe_${n}.jpg`)} style={{position: 'absolute', left: -x0, top: -y0, width: 1920, height: 1080}} />
              {veil > 0 && (
                <div style={{position: 'absolute', left: 0, top: 0, width: PAPER.w, height: PAPER.h, transform: `scale(${Z})`, transformOrigin: '0 0'}}>
                  <div style={{position: 'absolute', inset: 0, background: PAPER_C.bg, opacity: veil}} />
                  {words > 0 && <div style={{position: 'absolute', inset: 0, opacity: words}}><PaperFace L={L} bare /></div>}
                </div>
              )}
            </div>
          </div>
        );
      })()}
    </AbsoluteFill>
  );
};

/** 总览静帧：两封信停稳、转寄章盖下以后（帧 200），五站 + 绿版各一格 */
export const LettersSheet: React.FC<{frame?: number}> = ({frame = 200}) => (
  <AbsoluteFill style={{background: V.ink}}>
    {[1, 2, 3, 4, 5, 1].map((n, i) => (
      <div key={i} style={{position: 'absolute', left: (i % 3) * 640, top: Math.floor(i / 3) * 360, width: 1920, height: 1080, transform: 'scale(.3333)', transformOrigin: '0 0', overflow: 'hidden'}}>
        <Letters n={n} tone={i === 5 ? 'green' : 'real'} at={frame} />
      </div>
    ))}
  </AbsoluteFill>
);
