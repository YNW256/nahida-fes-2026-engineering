// 一张热敏小票（单色打印）：版式照收银小票——店标、店名、机打的单号行、虚线、品名（职位）和明细（名字）、合计、备注、条码、页脚。
// 字：名字和标题用方圆体 Bold Round；机器打的单号、条码数字、虚线用像素字（热敏机的点阵字库），这是「艺术字」那一类。
import React from 'react';
import {FY} from '../../travel/kit';
import {iconDots} from './icons';
import {FS, Laid, PAD, fitFs} from './layout';
import {clean, isPend} from './roster';

export const PAPER = '#f7f5ec';
export const INK = '#252926';
const GREY = '#a9aaa2';            // 待定：热敏纸上打得很淡的那种灰
export const PIX = '"Fusion Pixel 12px Mono zh-Hans", monospace';

const T: React.FC<{size: number; children: React.ReactNode; color?: string; style?: React.CSSProperties}> = ({size, children, color = INK, style}) => (
  <div style={{...FY(700), fontSize: size, lineHeight: 1, color, whiteSpace: 'nowrap', ...style}}>{children}</div>
);
const Px: React.FC<{children: React.ReactNode; color?: string; style?: React.CSSProperties}> = ({children, color = INK, style}) => (
  <div style={{fontFamily: PIX, fontSize: 24, lineHeight: 1, color, whiteSpace: 'pre', ...style}}>{children}</div>
);

/** 小票外形：上下两条锯齿边（撕纸刀留下的齿，周期 12、齿高 5） */
export const receiptPath = (W: number, L: number, P = 12, A = 5) => {
  const n = Math.ceil(W / P), top: string[] = [], bot: string[] = [];
  for (let i = 0; i <= n; i++) top.push(`${Math.min(W, i * P)},${i % 2 ? 0 : A}`);
  for (let i = n; i >= 0; i--) bot.push(`${Math.min(W, i * P)},${i % 2 ? L : L - A}`);
  return `M${top.join(' L')} L${bot.join(' L')} Z`;
};

const Icon: React.FC<{k: Parameters<typeof iconDots>[0]; s?: number}> = ({k, s = 6}) => (
  <svg width={12 * s} height={12 * s} style={{display: 'block'}}>
    {iconDots(k).map(([x, y], i) => <rect key={i} x={x * s + .4} y={y * s + .4} width={s - .8} height={s - .8} rx={s * .32} fill={INK} />)}
  </svg>
);

/** 假的 Code 128：按编号算出的粗细条 */
const Bars: React.FC<{code: string; w: number; h: number}> = ({code, w, h}) => {
  const seq: number[] = [2, 1, 1, 2, 3, 2];
  for (const ch of code) { const v = ch.charCodeAt(0); seq.push(1 + (v % 3), 1 + ((v >> 2) % 2), 1 + ((v * 7) % 4), 1 + ((v >> 1) % 3)); }
  seq.push(2, 3, 3, 1, 1, 1, 2);
  const unit = w / seq.reduce((a, b) => a + b, 0);
  let x = 0;
  return (
    <svg width={w} height={h} style={{display: 'block'}}>
      {seq.map((n, i) => { const r = i % 2 === 0 ? <rect key={i} x={x} y={0} width={n * unit} height={h} fill={INK} /> : null; x += n * unit; return r; })}
    </svg>
  );
};

const Rule: React.FC<{w: number; ch: '-' | '=' | '*'}> = ({w, ch}) => (
  <svg width={w} height={10} style={{display: 'block'}}>
    {ch === '-' && <line x1={0} y1={5} x2={w} y2={5} stroke={INK} strokeWidth={3} strokeDasharray="10 8" />}
    {ch === '=' && <><line x1={0} y1={2} x2={w} y2={2} stroke={INK} strokeWidth={3} strokeDasharray="10 8" /><line x1={0} y1={8} x2={w} y2={8} stroke={INK} strokeWidth={3} strokeDasharray="10 8" /></>}
  </svg>
);

export const ReceiptBody: React.FC<{l: Laid}> = ({l}) => {
  const {W, L, rows, r} = l;
  const inner = W - PAD * 2;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: W, height: L}}>
      <svg width={W} height={L} style={{position: 'absolute', left: 0, top: 0}}><path d={receiptPath(W, L)} fill={PAPER} /></svg>
      {/* 纸卷快用完的粉红警示条（真小票卷尾那几米边上印的） */}
      {r.roll && <div style={{position: 'absolute', right: 12, top: 0, width: 10, height: L, background: '#e7899c', opacity: .85}} />}
      {rows.map((row, i) => {
        const at = (node: React.ReactNode, extra: React.CSSProperties = {}) => (
          <div key={i} style={{position: 'absolute', left: PAD, top: row.y, width: inner, height: row.h, display: 'flex', alignItems: 'center', ...extra}}>{node}</div>
        );
        switch (row.k) {
          case 'gap': return null;
          case 'icon': return at(<Icon k={r.icon} />, {justifyContent: 'center', alignItems: 'flex-end'});
          case 'invert': return at(<div style={{width: inner + 24, height: row.h - 16, marginLeft: -12, background: INK, borderRadius: 6, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><T size={fitFs(row.text, 48, inner, 4)} color={PAPER} style={{letterSpacing: 4}}>{row.text}</T></div>);
          case 'hero': return at(<T size={fitFs(row.text, 92, inner, 8)} style={{letterSpacing: 8}}>{row.text}</T>, {justifyContent: 'center'});
          case 'title': return at(<T size={fitFs(row.text, row.text.length > 7 ? 44 : FS.title, inner, 3)} style={{letterSpacing: 3}}>{row.text}</T>, {justifyContent: 'center'});
          case 'box': return at(
            <div style={{width: inner, height: row.h - 18, border: `4px solid ${INK}`, borderRadius: 8, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 14}}>
              <T size={fitFs(row.text, 48, inner - 24, 4)} style={{letterSpacing: 4}}>{row.text}</T>{row.sub && <T size={fitFs(row.sub, 26, inner - 24)}>{row.sub}</T>}
            </div>);
          case 'stars': return at(<Px style={{letterSpacing: 0}}>{'* '.repeat(Math.floor(inner / 24)).trim()}</Px>, {justifyContent: 'center'});
          case 'sub': return at(<T size={fitFs(row.text, FS.sub, inner)}>{row.text}</T>, {justifyContent: 'center'});   // 10-26 晚：线下活动八个城市连写会飞出纸外，放不下就缩字
          case 'meta': return at(<><Px>{row.l}</Px><div style={{flex: 1}} /><Px>{row.r}</Px></>);
          case 'rule': return at(<Rule w={inner} ch={row.ch} />);
          case 'group': return at(<div style={{background: INK, borderRadius: 6, padding: '7px 14px 6px'}}><T size={FS.group} color={PAPER}>{row.text}</T></div>, {alignItems: 'flex-end'});
          case 'role': return at(<><T size={FS.role}>{row.text}</T><div style={{flex: 1}} />{row.n > 0 && <Px>{`×${row.n}`}</Px>}</>, {alignItems: 'flex-end'});
          // 待定的名字：浅灰，后面跟一个点阵小字「待定」（审片时看得出是没定，不是故意排浅）
          case 'name': return at(<>
            <T size={row.fs} color={row.pend ? GREY : INK}>{clean(row.text)}</T>
            {row.pend && clean(row.text) !== '待定' && <Px color={GREY} style={{marginLeft: 12}}>待定</Px>}
          </>, {paddingLeft: 26});
          case 'name2': return at(<>
            <T size={fitFs(row.a, FS.name2, row.span || row.b === undefined ? inner - 8 : (inner - 24) / 2)} color={isPend(row.a) ? GREY : INK} style={{width: row.span ? undefined : (inner - 24) / 2}}>{clean(row.a)}</T>
            {row.b !== undefined && <T size={fitFs(row.b, FS.name2, inner - 8 - (inner - 24) / 2 - 24)} color={isPend(row.b) ? GREY : INK} style={{marginLeft: 24}}>{clean(row.b)}</T>}
          </>, {paddingLeft: 8});
          case 'total': return at(<><T size={30}>合计</T><div style={{flex: 1}} /><T size={30}>{`${row.n} 人`}</T></>);
          case 'memo': return at(<Px>{row.text}</Px>);
          case 'barcode': return at(<div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8}}><Bars code={row.code} w={inner * .78} h={66} /><Px style={{letterSpacing: 6}}>{row.code}</Px></div>, {justifyContent: 'center'});
          case 'foot': return at(<T size={fitFs(row.text, FS.foot, inner)}>{row.text}</T>, {justifyContent: 'center'});
          case 'seal': return at(
            <div style={{width: row.h - 8, height: row.h - 8, border: `3px dashed ${INK}`, borderRadius: 20, position: 'relative'}}>
              <Px style={{position: 'absolute', left: 14, top: 12}}>纪念章</Px>
            </div>, {justifyContent: 'center'});
        }
        return null;
      })}
    </div>
  );
};
