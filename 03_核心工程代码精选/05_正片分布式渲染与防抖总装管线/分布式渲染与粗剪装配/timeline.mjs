// 从 src/data/program.json 算出整片时间线，写出：
//   ../03_节目单与分镜/timeline.json（给时间线页面和动态分镜用）
//   ../03_节目单与分镜/节目单_v1.md（给人看）
// 用法：node scripts/timeline.mjs
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const prog = JSON.parse(fs.readFileSync(path.join(root, 'src/data/program.json'), 'utf8'));
const out = path.resolve(root, '../03_节目单与分镜');

const PACK_LABEL = {title: '开场标题', card: '报幕卡', return: '收卡', notebook: '本子翻开', station: '站名卡', guide: '引导段', end: '结束卡'};
const fmt = (s) => {
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = Math.floor(s % 60);
  return (h ? `${h}:${String(m).padStart(2, '0')}` : `${m}`) + `:${String(x).padStart(2, '0')}`;
};

let t = 0;
let station = 0;
const rows = prog.sequence.map((step, i) => {
  if (step.type === 'station') station = step.n;
  const item = step.item ? prog.items[step.item] : null;
  const isContent = step.type === 'item';
  const dur = isContent ? item.duration : prog.packDurations[step.type];
  const label = isContent
    ? item.title
    : step.type === 'station' ? `第${step.n}站·${step.city}`
    : step.type === 'card' || step.type === 'return' ? `${PACK_LABEL[step.type]}：${item.title}`
    : PACK_LABEL[step.type];
  const row = {
    i, type: step.type, item: step.item ?? null, station, label,
    kind: isContent ? item.kind : 'pack', status: isContent ? item.status : 'pack',
    start: +t.toFixed(2), dur: +dur.toFixed(2),
  };
  t += dur;
  return row;
});

const sum = (f) => rows.filter(f).reduce((a, r) => a + r.dur, 0);
const totals = {
  total: t,
  contentDone: sum((r) => r.type === 'item' && r.status === 'done'),
  contentWip: sum((r) => r.type === 'item' && r.status === 'wip'),
  contentPending: sum((r) => r.type === 'item' && r.status === 'pending'),
  pack: sum((r) => r.kind === 'pack'),
};
fs.writeFileSync(path.join(out, 'timeline.json'), JSON.stringify({version: prog.version, totals, rows}, null, 1));

const STATUS = {done: '已交付', wip: '制作中（有预览）', pending: '待交付（时长估计）', pack: '包装（我们做）'};
let md = `# 节目单 ${prog.version}（由 program.json 生成，别手改）\n\n`;
md += `全片约 **${fmt(totals.total)}**。其中：\n\n`;
md += `| 部分 | 时长 |\n|---|---|\n`;
md += `| 已交付的节目 | ${fmt(totals.contentDone)} |\n`;
md += `| 有预览、还在做的（夙愿、主线五段） | ${fmt(totals.contentWip)} |\n`;
md += `| 待交付（单品、来信 5 段、大合唱，时长估计） | ${fmt(totals.contentPending)} |\n`;
md += `| 包装（报幕卡、收卡、站名卡、标题、引导） | ${fmt(totals.pack)} |\n\n`;
md += `| # | 开始 | 时长 | 段 | 状态 |\n|---|---|---|---|---|\n`;
for (const r of rows) {
  const bold = r.type === 'station' ? `**${r.label}**` : r.type === 'item' ? r.label : `<span style="opacity:.7">${r.label}</span>`;
  md += `| ${r.i} | ${fmt(r.start)} | ${fmt(r.dur)} | ${bold} | ${STATUS[r.status] ?? r.status} |\n`;
}
fs.writeFileSync(path.join(out, '节目单_v1.md'), md);
console.log('总长', fmt(totals.total), Object.fromEntries(Object.entries(totals).map(([k, v]) => [k, fmt(v)])));
