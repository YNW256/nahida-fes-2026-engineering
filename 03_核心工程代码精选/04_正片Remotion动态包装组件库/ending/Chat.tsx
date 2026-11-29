// 结尾第七轮（10-25 晚）· 手机里的群聊「须弥的大家」。用户：「点一下通知，然后打开软件，在软件里面聊更多的东西？最后纳西妲说"我就快回须弥啦"」。
// 这部手机就是纳西妲的手机（全片镜头 = 纳西妲 / 观众）：锁屏上进了提纳里、莱依拉两条 → 手指点通知 → 照系统的样子从那张卡片放大打开聊天软件
//   （扁平、我们的配色，不照任何真实软件的样子，没有品牌）→ 群里其余的消息按配乐的拍子一条条冒出来，长的先出「正在输入」三个点 →
//   纳西妲在输入框里一个字一个字打出来、发出去（右边「我」的气泡），两条 → 上推回到主屏幕（Phone.tsx 的 dismiss）。
// 气泡里的字按每行 21 字自己断行（行首不放标点），高度按行数算死，列表的位置、滚动都由高度逐帧算出来：
//   新消息从底下长出来，内容一满就整列往上推，最新那条的下沿一直贴着输入框（系统就是这样）。
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {Txt, V, prog} from '../../travel/kit';
import {mix} from '../svg/style';
import {Cta, DORI_NOCTA, MSGS_V7, Msg, NAHIDA_SEND, GROUP} from './copy';
import {beat, pop} from './rhythm';

const UI_INK = mix(V.deep, V.ink, .55);
const FS = 36, LH = 52, PADX = 28, PADY = 20, CPL = 21, AV = 72, NAME_H = 38, GAP = 26;
const X0 = 400, X1 = 1520;                           // 对话这一列（左边别人、右边我）
const BUB_X = X0 + AV + 20, ME_R = X1 - AV - 20;
const HEAD_B = 150, IN_Y = 966, IN_H = 76, VIS_TOP = HEAD_B + 30, VIS_B = IN_Y - 18;

/** 按每行 CPL 字断行；下一行要是标点开头，就把标点挂回上一行 */
// 10-26：文案里的 \n 是手动换行（多莉那句：在「！」后面断，免得第二行只剩一个字）
const wrap = (s: string) => s.split('\n').flatMap((part) => {
  const cs = [...part], out: string[] = [];
  let i = 0;
  while (i < cs.length) {
    let n = Math.min(CPL, cs.length - i);
    while (i + n < cs.length && /[，。！？、…～」）：；]/.test(cs[i + n])) n++;
    out.push(cs.slice(i, i + n).join(''));
    i += n;
  }
  return out;
});
const bubW = (lines: string[]) => Math.max(...lines.map((l) => [...l].length)) * FS + PADX * 2;
const bubH = (n: number) => n * LH + PADY * 2 - (LH - FS) * .3;

// ───────── 对话的时间表（这一段的帧；拍子 = 净善变奏曲 136 拍 / 分）─────────
type Item = {m: Msg; me?: boolean; text: string; type0: number; at: number; sticker?: string; sep?: string};
const V7 = MSGS_V7;
/** 打开软件时群里已经有的两条（锁屏上那两条） */
// 第九轮（用户：「这个聊天软件看起来有点太过简洁了，你可以让它看起来更像是真实的聊天软件，然后也可以让角色发表情包」）：
// 最上面一条时间分隔，纳西妲发完第二句再发一张生日会定制表情包（抱心心），顶栏加群头像和右上角菜单，输入框带表情和加号
const HISTORY: Item[] = [{m: V7[0], text: '', type0: -1, at: -1, sep: '晚上 9:18'}, {m: V7[0], text: V7[0].body, type0: -1, at: -1}, {m: V7[1], text: V7[1].body, type0: -1, at: -1}];
/** 之后进来的：type0 = 「正在输入」出现（我的那两条 = 开始在输入框里打字），at = 消息出现（我的 = 按发送） */
const LIVE: Item[] = [
  {m: V7[2], text: V7[2].body, type0: beat(15), at: beat(17)},         // 卡维（故事三条连着，每条给够读的时间）
  {m: V7[3], text: V7[3].body, type0: beat(21), at: beat(22.5)},       // 艾尔海森
  {m: V7[4], text: V7[4].body, type0: beat(25), at: beat(27)},         // 珐露珊
  {m: V7[5], text: V7[5].body, type0: beat(31), at: beat(32)},         // 赛诺（乐句头）
  {m: V7[6], text: V7[6].body, type0: beat(33.25), at: beat(34)},      // 柯莱
  {m: V7[7], text: V7[7].body, type0: beat(35), at: beat(35.5)},       // 妮露
  {m: V7[8], text: V7[8].body, type0: beat(37), at: beat(38)},         // 坎蒂丝「我们要上车了」
  {m: V7[9], text: V7[9].body, type0: beat(39.25), at: beat(40)},      // 多莉（入口在「纳西妲相关收集站」主页，10-26 网址换成账号主页）
  {m: V7[10], text: V7[10].body, type0: beat(41), at: beat(41.5)},     // 多莉第二条
  {m: V7[11], me: true, text: NAHIDA_SEND[0], type0: beat(44), at: beat(49)},   // 纳西妲：主文案原句
  {m: V7[11], me: true, text: NAHIDA_SEND[1], type0: beat(51), at: beat(55)},   // 纳西妲：我就快回须弥啦
  {m: V7[11], me: true, text: '', type0: beat(57), at: beat(57), sticker: 'v3x/ending/sticker/heart.png'},   // 纳西妲：表情包（抱心心）
];
export const CHAT_LAST = LIVE[LIVE.length - 1].at;

/** 一条在 f 帧的样子：h = 占的高度（动画中）、kind = 正在输入 / 消息 */
const STK = 220, SEP_H = 70;
const itemAt = (it: Item, f: number) => {
  const lines = it.text ? wrap(it.text) : [];
  const full = it.sep ? SEP_H : it.sticker ? STK + GAP : (it.me ? 0 : NAME_H) + bubH(lines.length) + GAP;
  if (it.at < 0) return {lines, h: full, typing: 0, show: 1, grow: 1};
  if (it.me) {
    if (f < it.at) return {lines, h: 0, typing: 0, show: 0, grow: 0};
    const g = pop(f, it.at, .42, .86);
    return {lines, h: full * g, typing: 0, show: g, grow: g};
  }
  if (f < it.type0) return {lines, h: 0, typing: 0, show: 0, grow: 0};
  const tIn = pop(f, it.type0, .4, .86), small = NAME_H + bubH(1) + GAP;
  if (f < it.at) return {lines, h: small * tIn, typing: tIn, show: tIn, grow: 0};
  const g = pop(f, it.at, .42, .9);
  return {lines, h: small + (full - small) * g, typing: 1 - Math.min(1, g * 3), show: 1, grow: g};
};

const Avatar: React.FC<{m: Msg; s?: number}> = ({m, s = AV}) => (
  <Img src={staticFile(m.img ?? '')} style={{width: s, height: s, borderRadius: '50%', objectFit: 'cover', flex: 'none', boxShadow: `0 0 0 3px ${V.paper}`}} />
);
const Dots: React.FC<{f: number}> = ({f}) => (
  <div style={{display: 'flex', gap: 10, alignItems: 'center', height: FS}}>
    {[0, 1, 2].map((i) => {
      const ph = ((f / 30 - i * .18) % 1 + 1) % 1, up = Math.max(0, Math.sin(ph * Math.PI * 2)) ;
      return <div key={i} style={{width: 13, height: 13, borderRadius: '50%', background: V.shadow, transform: `translateY(${-7 * up}px)`, opacity: .6 + .4 * up}} />;
    })}
  </div>
);
const Lines: React.FC<{lines: string[]; color: string}> = ({lines, color}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap: LH - FS}}>
    {lines.map((l, i) => <Txt key={i} size={FS} color={color} w={600}>{l}</Txt>)}
  </div>
);

/** 发消息的输入框：打字时一个字一个字出现，光标闪；按发送的那一下发送键按下去、框清空 */
const InputBar: React.FC<{f: number}> = ({f}) => {
  const cur = LIVE.find((it) => it.me && f >= it.type0 && f < it.at + 4);
  let text = '', pressed = 0;
  if (cur) {
    const cs = [...cur.text], dur = cur.at - 14 - cur.type0;
    // 打字不匀：每个字的时刻按一条轻微起伏的曲线排（逗号后面停一下）
    const times: number[] = [];
    let acc = 0;
    cs.forEach((ch, i) => { times.push(acc); acc += 1 + .35 * Math.sin(i * 1.7) + (/[，、]/.test(ch) ? 1.6 : 0); });
    const n = f >= cur.at ? 0 : times.filter((t) => cur.type0 + 8 + (t / acc) * dur <= f).length;
    text = cs.slice(0, n).join('');
    pressed = Math.max(0, 1 - Math.abs(f - cur.at) / 4);
  }
  const caret = Math.floor(f / 16) % 2 === 0 && !!cur;
  const has = text.length > 0;
  return (
    <div style={{position: 'absolute', left: 0, top: IN_Y - 24, width: 1920, height: 1080 - IN_Y + 24, background: V.paper, borderTop: `2px solid ${V.light}`}}>
      <div style={{position: 'absolute', left: X0, top: 24, width: X1 - X0 - IN_H - 24, height: IN_H, borderRadius: IN_H / 2, background: V.paper, boxShadow: `inset 0 0 0 2px ${V.light}`, display: 'flex', alignItems: 'center', paddingLeft: 32, boxSizing: 'border-box'}}>
        <Txt size={34} color={UI_INK} w={600}>{text}</Txt>
        {caret && <div style={{width: 3, height: 40, marginLeft: 3, background: V.g, borderRadius: 2}} />}
        {/* 表情按钮（笑脸） */}
        <svg width={44} height={44} viewBox="0 0 44 44" style={{position: 'absolute', right: 22}}><circle cx={22} cy={22} r={17} fill="none" stroke={V.shadow} strokeWidth={3.4} /><circle cx={16} cy={18} r={2.4} fill={V.shadow} /><circle cx={28} cy={18} r={2.4} fill={V.shadow} /><path d="M14,26 Q22,33 30,26" fill="none" stroke={V.shadow} strokeWidth={3.4} strokeLinecap="round" /></svg>
      </div>
      {/* 左边语音按钮 */}
      <div style={{position: 'absolute', left: X0 - IN_H - 20, top: 24, width: IN_H, height: IN_H, borderRadius: '50%', boxShadow: `inset 0 0 0 2px ${V.light}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <svg width={36} height={36} viewBox="0 0 36 36"><rect x={13} y={5} width={10} height={17} rx={5} fill={V.shadow} /><path d="M8,17 Q8,27 18,27 Q28,27 28,17 M18,27 V32" fill="none" stroke={V.shadow} strokeWidth={3} strokeLinecap="round" /></svg>
      </div>
      <div style={{position: 'absolute', left: X1 - IN_H, top: 24, width: IN_H, height: IN_H, borderRadius: '50%', background: has || pressed > 0 ? V.g : V.light, transform: `scale(${1 - .1 * pressed})`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <svg width={34} height={34} viewBox="0 0 34 34"><path d="M17,27 V8 M8,16 L17,7 L26,16" fill="none" stroke={V.cream} strokeWidth={4.4} strokeLinecap="round" strokeLinejoin="round" /></svg>
      </div>
    </div>
  );
};

/** 顶栏：返回、群名和人数 */
/** 顶栏（第九轮加厚）：返回（带未读数）、群头像（四个成员拼成的九宫格那种小方块）、群名和人数、右边菜单 */
const GROUP_AV = [V7[0], V7[2], V7[5], V7[9]];
const Header: React.FC = () => (
  <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: HEAD_B, background: V.paper, borderBottom: `2px solid ${V.light}`}}>
    <div style={{position: 'absolute', left: 60, top: 82, display: 'flex', alignItems: 'center', gap: 6}}>
      <svg width={30} height={44} viewBox="0 0 30 44"><path d="M22,6 L8,22 L22,38" fill="none" stroke={V.g} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /></svg>
      <div style={{padding: '2px 12px', borderRadius: 16, background: V.light}}><Txt size={24} color={V.gd}>12</Txt></div>
    </div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 72, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 16}}>
      <div style={{width: 60, height: 60, borderRadius: 14, background: V.light, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2, padding: 3, boxSizing: 'border-box', overflow: 'hidden'}}>
        {GROUP_AV.map((m, i) => <Img key={i} src={staticFile(m.img ?? '')} style={{width: '100%', height: '100%', objectFit: 'cover', borderRadius: 4}} />)}
      </div>
      <Txt size={36} color={UI_INK}>{GROUP.name}</Txt>
      <Txt size={26} color={V.shadow} w={600}>{GROUP.count}</Txt>
    </div>
    <div style={{position: 'absolute', right: 70, top: 96, display: 'flex', gap: 9}}>{[0, 1, 2].map((i) => <div key={i} style={{width: 10, height: 10, borderRadius: 5, background: V.g}} />)}</div>
  </div>
);

/** 整个软件（全屏，1920 × 1080） */
export const ChatApp: React.FC<{f: number; cta?: Cta}> = ({f, cta = 'account'}) => {
  // 保守版（cta = 'none'）和投稿版（'off'）：多莉那句换成不提入口的
  const all = [...HISTORY, ...LIVE.map((it) => (cta !== 'account' && it.m === V7[9] ? {...it, text: DORI_NOCTA} : it))];
  const st = all.map((it) => itemAt(it, f));
  const total = st.reduce((a, s) => a + s.h, 0);
  const scroll = Math.max(0, VIS_TOP + total - VIS_B);
  let y = VIS_TOP - scroll;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      {all.map((it, i) => {
        const s = st[i], top = y;
        y += s.h;
        if (s.show <= 0 || top > 1100 || top + s.h < -200) return null;
        const pa = {opacity: Math.min(1, s.show * 1.6), transform: `translateY(${(1 - s.show) * 24}px) scale(${.94 + .06 * s.show})`};
        if (it.sep) return (
          <div key={i} style={{position: 'absolute', left: 0, top: top + 6, width: 1920, display: 'flex', justifyContent: 'center'}}>
            <div style={{padding: '6px 18px', borderRadius: 16, background: mix(V.light, V.cream, .4)}}><Txt size={24} color={V.shadow} w={600}>{it.sep}</Txt></div>
          </div>
        );
        if (it.sticker) return (
          <div key={i} style={{position: 'absolute', left: 0, top, width: 1920, ...pa, transformOrigin: `${ME_R}px ${STK / 2}px`}}>
            <Img src={staticFile(it.sticker)} style={{position: 'absolute', left: ME_R - STK, top: 0, width: STK, height: STK, objectFit: 'contain', transform: `scale(${.6 + .4 * Math.min(1.08, s.grow)})`, transformOrigin: '100% 50%'}} />
            <div style={{position: 'absolute', left: X1 - AV, top: 0}}><Avatar m={it.m} /></div>
          </div>
        );
        if (it.me) {
          const w = bubW(s.lines), h = bubH(s.lines.length);
          return (
            <div key={i} style={{position: 'absolute', left: 0, top, width: 1920, ...pa, transformOrigin: `${ME_R}px 0px`}}>
              <div style={{position: 'absolute', left: ME_R - w, top: 0, width: w, height: h, background: V.g, borderRadius: '28px 8px 28px 28px', padding: `${PADY}px ${PADX}px`, boxSizing: 'border-box', boxShadow: '0 4px 14px rgba(52,70,1,.14)'}}>
                <Lines lines={s.lines} color={V.cream} />
              </div>
              <div style={{position: 'absolute', left: X1 - AV, top: 0}}><Avatar m={it.m} /></div>
            </div>
          );
        }
        // 别人：头像、名字、气泡（正在输入时是一个装三个点的小气泡，消息到了长成整条）
        const wFull = bubW(s.lines), hFull = bubH(s.lines.length), wDot = 132, hDot = bubH(1);
        const w = wDot + (wFull - wDot) * s.grow, h = hDot + (hFull - hDot) * s.grow;
        return (
          <div key={i} style={{position: 'absolute', left: 0, top, width: 1920, ...pa, transformOrigin: `${BUB_X}px 0px`}}>
            <div style={{position: 'absolute', left: X0, top: 0}}><Avatar m={it.m} /></div>
            <div style={{position: 'absolute', left: BUB_X + 4, top: 0}}><Txt size={26} color={V.gd} w={600}>{it.m.who}</Txt></div>
            <div style={{position: 'absolute', left: BUB_X, top: NAME_H, width: w, height: h, background: V.paper, borderRadius: '8px 28px 28px 28px', boxShadow: '0 4px 14px rgba(52,70,1,.10)', overflow: 'hidden'}}>
              {s.typing > 0 && <div style={{position: 'absolute', left: PADX, top: PADY, opacity: s.typing}}><Dots f={f} /></div>}
              {s.grow > 0 && <div style={{position: 'absolute', left: PADX, top: PADY, opacity: Math.min(1, s.grow * 1.4)}}><Lines lines={s.lines} color={UI_INK} /></div>}
            </div>
          </div>
        );
      })}
      <Header />
      <InputBar f={f} />
    </AbsoluteFill>
  );
};
