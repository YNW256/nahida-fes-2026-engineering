/* 素材库浏览页
   页面不认识任何具体的文件夹：它只读 data/library.js 里的文件清单，
   再按《整理规则》的约定（每件一个文件夹；源文件 / 素材 / 归档；名称（变体，变体））排版。 */
(() => {
'use strict';

const LIB = window.LIBRARY;
const app = document.getElementById('app');
if (!LIB) {
  app.innerHTML = '<div class="empty"><h1>还没有目录</h1><p>先双击这个文件夹里的"打开.command"生成一次。</p></div>';
  return;
}
const CFG = Object.assign({
  subtitle: '', cover: '', coverFocus: '50% 40%', wordmark: '', mark: [],
  fonts: { display: '', text: '' }, specimen: 'Aa 永字八法 2026',
  coverPrefer: [], coverAvoid: [],
}, window.SITE || {});

const SLOT = { '源文件': 'source', '素材': 'input', '归档': 'archive' };
const cmp = new Intl.Collator('zh-Hans-CN', { numeric: true }).compare;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const enc = p => p.split('/').map(encodeURIComponent).join('/');
const BASE = encodeURI(LIB.base);
const fileUrl = f => BASE + enc(f.p);
const thumbUrl = f => f.t ? 'cache/t/' + f.t : (f.k === 'vector' || (f.k === 'image' && inBrowser(f)) ? fileUrl(f) : '');
const showUrl = f => 'cache/s/' + f.sh;
const viewUrl = f => f.v ? 'cache/p/' + f.v : (inBrowser(f) ? fileUrl(f) : thumbUrl(f));
const inBrowser = f => ['png', 'jpg', 'jpeg', 'webp', 'gif', 'avif', 'svg'].includes(f.ext);
const hrefOf = (path, q) => '#/' + enc(path) + (q ? '?' + q : '');

/* ---------- 读清单，搭出文件夹树 ---------- */

const files = LIB.files;
const mkdir = (name, path, parent) => ({ name, path, parent, dirs: new Map(), files: [] });
const root = mkdir('', '', null);
files.forEach((f, i) => {
  const parts = f.p.split('/');
  f.i = i;
  f.name = parts[parts.length - 1];
  const dot = f.name.lastIndexOf('.');
  f.ext = dot > 0 ? f.name.slice(dot + 1).toLowerCase() : '';
  f.stem = dot > 0 ? f.name.slice(0, dot) : f.name;
  // 名称（变体，变体） → base + tags
  const m = f.stem.match(/^(.*?)[（(]([^（()）]*)[)）]\s*$/);
  f.base = m && m[1].trim() ? m[1].trim() : f.stem;
  f.tags = m && m[1].trim() ? m[2].split(/[，,、]/).map(s => s.trim()).filter(Boolean) : [];
  f.low = f.p.toLowerCase();
  let d = root;
  for (const seg of parts.slice(0, -1)) {
    if (!d.dirs.has(seg)) d.dirs.set(seg, mkdir(seg, d.path ? d.path + '/' + seg : seg, d));
    d = d.dirs.get(seg);
  }
  f.dirNode = d;
  d.files.push(f);
});
const sortDirs = d => { d.files.sort((a, b) => cmp(a.name, b.name)); d.dirs = new Map([...d.dirs].sort((a, b) => cmp(a[0], b[0]))); d.dirs.forEach(sortDirs); };
sortDirs(root);
const dirAt = path => { let d = root; if (!path) return d; for (const s of path.split('/')) { d = d.dirs.get(s); if (!d) return null; } return d; };
const under = d => { if (!d._all) { d._all = [...d.files]; d.dirs.forEach(s => d._all.push(...under(s))); } return d._all; };

const isVisual = f => !!(f.t || f.k === 'vector' || (f.k === 'image' && inBrowser(f)));
const ratioOf = f => (f.w && f.h) ? f.w / f.h : (f.tw && f.th) ? f.tw / f.th : 1;
const isPiece = f => f.k === 'vector' || (f.a && Math.max(f.w || 0, f.h || 0) <= 2400);
const tone = f => f.d ? 't-dark' : (f.a || f.k === 'vector') ? 't-light' : 't-any';

function coverScore(f) {
  let s = 0;
  if (CFG.coverAvoid.some(w => f.stem.includes(w))) s -= 5;
  const pi = CFG.coverPrefer.findIndex(w => f.stem.includes(w));
  if (pi >= 0) s += 3 - pi * 0.1;
  if (f.k === 'image') s += 0.5;
  if (f.k === 'source') s -= 3;
  if (f.k === 'doc' || f.k === 'video') s -= 4;
  if (f.w && Math.max(f.w, f.h) < 300) s -= 2;
  if (f.c != null) s += f.c - 0.5;          // 透明底的图：画面占得多的更像"正面"
  return s;
}
const bestFirst = list => list.filter(isVisual).map((f, n) => [coverScore(f), n, f]).sort((a, b) => b[0] - a[0] || a[1] - b[1]).map(x => x[2]);

/* 一个文件夹算"一件"：它自己直接放着文件，或者有 源文件 / 素材 / 归档 这样的格子。
   否则它只是把几件东西归在一起的一层。 */
const isItemDir = d => d.parent && d.parent !== root && (d.files.length > 0 || [...d.dirs.keys()].some(n => SLOT[n]));

function buildItem(d, cat, trail) {
  const it = { kind: 'item', dir: d, path: d.path, name: d.name, cat, trail, finals: d.files, sections: [] };
  const walk = (sub, rel, role) => {
    if (sub.files.length) it.sections.push({ label: rel, role, files: sub.files });
    sub.dirs.forEach((s, n) => walk(s, rel + '/' + n, role));
  };
  d.dirs.forEach((sub, n) => walk(sub, n, SLOT[n] || 'sub'));
  const order = { sub: 0, input: 1, source: 2, archive: 3 };
  it.sections.sort((a, b) => order[a.role] - order[b.role]);
  it.all = under(d);
  it.archived = cat.archived || /(^|\/)归档(\/|$)/.test(d.path);
  it.mtime = Math.max(0, ...it.all.map(f => f.m));
  // 封面：先在定稿里挑，没有再往各个格子里找
  const pools = [it.finals, ...it.sections.map(s => s.files)];
  it.cover = null;
  for (const p of pools) { const b = bestFirst(p); if (b.length) { it.cover = b[0]; break; } }
  // 照刀线取出来的成品图：有的话，它就是这件东西的"正面"
  it.shows = it.finals.filter(f => f.sh);
  it.show = it.shows.length ? bestFirst(it.shows)[0] : null;
  // 里面是一批各不相同的小东西（而不是同一件的几个变体）时，封面拼四张
  const vis = bestFirst(it.finals);
  const bases = [...new Set(vis.map(f => f.base))];
  const preferred = vis.some(f => CFG.coverPrefer.some(w => f.stem.includes(w)));
  it.mosaic = (bases.length >= 4 && !preferred) ? bases.slice(0, 4).map(b => vis.find(f => f.base === b)) : null;
  return it;
}

const cats = [];
root.dirs.forEach(d => {
  const m = d.name.match(/^(\d+)\s*(.+)$/);
  const cat = { kind: 'cat', dir: d, path: d.path, name: d.name, num: m ? m[1] : '', label: m ? m[2] : d.name, groups: [], items: [], loose: d.files };
  cat.archived = /归档/.test(cat.label);
  const collect = (dir, trail) => {
    const here = [];
    dir.dirs.forEach(sub => {
      if (isItemDir(sub)) here.push(buildItem(sub, cat, trail));
    });
    if (here.length) cat.groups.push({ trail, dir, items: here });
    dir.dirs.forEach(sub => { if (!isItemDir(sub)) collect(sub, [...trail, sub.name]); });
  };
  collect(d, []);
  cat.items = cat.groups.flatMap(g => g.items);
  cats.push(cat);
});
const itemByPath = new Map(cats.flatMap(c => c.items).map(it => [it.path, it]));
const itemOfFile = f => { for (let d = f.dirNode; d && d !== root; d = d.parent) { const it = itemByPath.get(d.path); if (it) return it; } return null; };

/* 大类的说明直接取自规则文档里的那张表 */
const catDesc = {};
root.files.filter(f => f.text).forEach(f => {
  for (const line of f.text.split('\n')) {
    const c = line.split('|').map(s => s.trim());
    if (c.length >= 4 && root.dirs.has(c[1])) catDesc[c[1]] = c[2];
  }
});

/* ---------- 界面字体：用素材库里自带的 ---------- */

(function uiFonts() {
  const fonts = files.filter(f => f.k === 'font' && f.fam);
  const pick = (kw, test) => fonts.filter(f => kw && f.fam.includes(kw) && test(f)).sort((a, b) => a.p.length - b.p.length)[0];
  const add = (family, f, desc) => {
    if (!f || !window.FontFace) return;
    const ff = new FontFace(family, `url("${fileUrl(f)}")`, Object.assign({ display: 'swap' }, desc));
    ff.load().then(x => document.fonts.add(x)).catch(() => {});
  };
  const d = pick(CFG.fonts.display, f => f.var);
  if (d) add('LibDisplay', d, { weight: d.wght ? `${d.wght[0]} ${d.wght[1]}` : '100 900' });
  [[400, /Regular/i], [500, /Medium/i], [700, /(^|\s)\d*\s*Bold/i]].forEach(([w, re]) =>
    add('LibText', pick(CFG.fonts.text, f => re.test(f.sub || '') && !/Semi|Extra/i.test(f.sub || '')), { weight: String(w) }));
})();

/* ---------- 小工具 ---------- */

const ICON = {
  search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>',
  sun: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/></svg>',
  moon: '<svg viewBox="0 0 24 24"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.500 10.500z"/></svg>',
  book: '<svg viewBox="0 0 24 24"><path d="M4 5.500C6.500 4.500 9.500 4.800 12 6.500c2.500-1.700 5.500-2 8-1v12.500c-2.500-1-5.500-.7-8 1-2.500-1.700-5.500-2-8-1zM12 6.500v12.500"/></svg>',
  copy: '<svg viewBox="0 0 24 24"><rect x="8.500" y="8.500" width="11" height="11" rx="2.500"/><path d="M15.500 5.500V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v8.500a2 2 0 0 0 2 2h.5"/></svg>',
  open: '<svg viewBox="0 0 24 24"><path d="M13.500 4.500h6v6M19.500 4.500 11 13M17.500 13.500v4a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2h4"/></svg>',
  close: '<svg viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>',
  prev: '<svg viewBox="0 0 24 24"><path d="m14.500 5-7 7 7 7"/></svg>',
  next: '<svg viewBox="0 0 24 24"><path d="m9.500 5 7 7-7 7"/></svg>',
  ground: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.500"/><path d="M12 3.500a8.500 8.500 0 0 0 0 17z" fill="currentColor" stroke="none"/></svg>',
  fit: '<svg viewBox="0 0 24 24"><path d="M4 9V5.500A1.500 1.500 0 0 1 5.500 4H9M15 4h3.500A1.500 1.500 0 0 1 20 5.500V9M20 15v3.500a1.500 1.500 0 0 1-1.500 1.500H15M9 20H5.500A1.500 1.500 0 0 1 4 18.500V15"/></svg>',
  leaf: '<svg viewBox="0 0 24 24"><path d="M12 1.500c1.600 5.200 3.800 7.400 9 9-5.200 1.600-7.400 3.800-9 9-1.600-5.200-3.800-7.400-9-9 5.200-1.600 7.400-3.800 9-9z" transform="translate(0 1.500)" fill="currentColor" stroke="none"/></svg>',
  file: '<svg viewBox="0 0 24 24"><path d="M7 3.500h7l4.500 4.500v11a1.500 1.500 0 0 1-1.500 1.500H7A1.500 1.500 0 0 1 5.500 19V5A1.500 1.500 0 0 1 7 3.500zM14 3.500V8h4.500"/></svg>',
};
const size = n => n > 1048576 ? (n / 1048576).toFixed(n > 10485760 ? 0 : 1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
const day = t => { const d = new Date(t * 1000); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch {} } };

function absPath(f) {
  // 页面是从硬盘直接打开时，能算出文件在这台电脑上的完整路径，方便粘到访达的"前往文件夹"里
  try {
    const u = new URL(BASE + enc(typeof f === 'string' ? f : f.p), location.href);
    if (u.protocol === 'file:') return decodeURIComponent(u.pathname).replace(/^\/([A-Za-z]:)/, '$1');
  } catch {}
  return typeof f === 'string' ? f : f.p;
}
let toastTimer;
function toast(msg) {
  let t = document.querySelector('.toast');
  if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = msg; t.classList.add('on');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('on'), 1600);
}
function copy(text) {
  const done = () => toast('路径已复制');
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).then(done, fallback);
  fallback();
  function fallback() {
    const ta = Object.assign(document.createElement('textarea'), { value: text });
    ta.style.cssText = 'position:fixed;opacity:0'; document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); done(); } catch {} ta.remove();
  }
}

/* ---------- 一格一格的东西 ---------- */

let viewFiles = [];   // 当前页面上按顺序出现的文件，放大看时左右翻用

function label(f, item) {
  // 在某一件里面，文件名和这件同名的部分不用再念一遍，只留变体
  if (item && f.tags.length && (f.base === item.name || item.finals.every(x => x.base === f.base))) return f.tags.join(' · ');
  return f.stem;
}

function tile(f, item, q) {
  viewFiles.push(f.i);
  const r = Math.min(3.4, Math.max(0.56, ratioOf(f)));
  const clipped = ratioOf(f) < 0.56;
  const src = thumbUrl(f);
  const cls = ['tile', tone(f), isPiece(f) ? 'piece' : '', clipped ? 'long' : '', f.mono ? 'tintable' : ''].join(' ');
  const cap = `<span class="cap"><b>${esc(label(f, item))}</b><i>${esc(f.ext)}</i></span>`;
  if (f.k === 'font') {
    return `<a class="tile font" style="--r:2.4" data-f="${f.i}" data-font="${f.i}" href="${hrefOf(q.path, 'v=' + f.i)}"><span class="ph"><span class="spec">${esc(CFG.specimen)}</span></span><span class="cap"><b>${esc((f.fam || f.stem) + (f.sub ? ' ' + f.sub : ''))}</b><i>${f.var ? '可变' : esc(f.ext)}</i></span></a>`;
  }
  return `<a class="${cls}" style="--r:${r.toFixed(3)}" data-f="${f.i}" title="${esc(f.name)}" href="${hrefOf(q.path, 'v=' + f.i)}"><span class="ph"><img loading="lazy" decoding="async" src="${esc(src)}" alt=""${f.w && f.w < 320 ? ` style="max-width:${f.w * 2}px;max-height:${f.h * 2}px"` : ''}></span>${cap}</a>`;
}

function rowFile(f, q) {
  viewFiles.push(f.i);
  return `<a class="rowfile" data-f="${f.i}" href="${hrefOf(q.path, 'v=' + f.i)}">${ICON.file}<b>${esc(f.name)}</b><i>${size(f.s)}</i></a>`;
}

/* 一组文件：能看的排成一行行等高的图，不能预览的列在下面 */
function gallery(list, item, q, opt = {}) {
  const vis = list.filter(f => isVisual(f) || f.k === 'font');
  const rest = list.filter(f => !isVisual(f) && f.k !== 'font');
  const n = vis.length;
  const compact = n >= 6 && vis.filter(isPiece).length / n >= 0.6;
  const rh = opt.rh || (vis.every(f => f.k === 'font') ? 120 : compact ? 150 : n <= 2 ? 400 : n <= 4 ? 320 : 250);
  let html = '';
  if (n) html += compact && !opt.rh
    ? `<div class="ug">${vis.map(f => tile(f, item, q)).join('')}</div>`
    : `<div class="jg" style="--rh:${rh}px">${vis.map(f => tile(f, item, q)).join('')}</div>`;
  if (rest.length) {
    const many = rest.length > 12;
    html += `<div class="rows${many ? ' many' : ''}">${many ? `<button class="more-rows" data-act="rows">其他文件 ${rest.length}</button>` : ''}${rest.map(f => rowFile(f, q)).join('')}</div>`;
  }
  return html;
}

function card(it, inStrip) {
  const c = it.cover;
  let cover;
  if (it.show) {
    const f = it.show;
    cover = `<span class="cover obj"><img loading="lazy" decoding="async" src="${esc(showUrl(f))}" alt=""></span>`;
    const r = Math.min(1.9, Math.max(0.8, f.shw / f.shh));
    const n = it.finals.filter(isVisual).length;
    return `<a class="card${it.archived ? ' archived' : ''}" href="${hrefOf(it.path)}" style="--r:${r.toFixed(3)}">${cover}<span class="card-line"><b>${inStrip && it.trail.length ? `<u>${esc(it.trail[0])}</u>` : ''}${esc(it.name)}</b>${n ? `<i>${n}</i>` : ''}</span></a>`;
  }
  if (it.mosaic) {
    cover = `<span class="cover mosaic">${it.mosaic.map(f => `<span class="${tone(f)}"><img loading="lazy" decoding="async" src="${esc(thumbUrl(f))}" alt=""></span>`).join('')}</span>`;
  } else if (c) {
    // 比例离卡片太远的图不硬裁，整张摆在底上；只有很长的长图取开头一段
    const r0 = ratioOf(c);
    const piece = c.a || c.k === 'vector' || c.k === 'source' || r0 > 1.9 || (r0 < 0.7 && r0 >= 0.3);
    cover = `<span class="cover ${tone(c)}${piece ? ' piece' : ''}${r0 < 0.3 ? ' long' : ''}"><img loading="lazy" decoding="async" src="${esc(thumbUrl(c))}" alt=""></span>`;
  } else {
    const font = it.finals.find(f => f.k === 'font');
    cover = font ? `<span class="cover fontcover" data-font="${font.i}"><span class="spec">${esc(it.name)}</span></span>` : `<span class="cover blank">${ICON.file}</span>`;
  }
  const r = it.mosaic || !c ? 1.25 : Math.min(1.9, Math.max(0.8, ratioOf(c)));
  const n = it.finals.filter(f => isVisual(f) || f.k === 'font').length;
  return `<a class="card${it.archived ? ' archived' : ''}" href="${hrefOf(it.path)}" style="--r:${r.toFixed(3)}">${cover}<span class="card-line"><b>${inStrip && it.trail.length ? `<u>${esc(it.trail[0])}</u>` : ''}${esc(it.name)}</b>${n ? `<i>${n}</i>` : ''}</span></a>`;
}

/* ---------- 页面 ---------- */

function topbar(q) {
  return `<header class="top"><div class="wrap">
    <a class="brand" href="#/">${ICON.leaf}<span>素材库</span></a>
    <label class="search">${ICON.search}<input id="q" type="search" placeholder="搜索" autocomplete="off" spellcheck="false" value="${esc(q.q || '')}"><kbd>/</kbd></label>
    <nav>
      <a class="ib" href="#/~" title="使用范围与整理规则">${ICON.book}</a>
      <button class="ib" data-act="theme" title="深色 / 浅色">${document.documentElement.dataset.theme === 'dark' ? ICON.sun : ICON.moon}</button>
    </nav>
  </div></header>`;
}

function eventMark() {
  if (!CFG.mark || !CFG.mark.length) return '';
  return `<div class="mark"><div>${ICON.leaf}<s></s><b>${esc(CFG.mark[0])}</b></div>${CFG.mark[1] ? `<span>${esc(CFG.mark[1])}</span>` : ''}</div>`;
}

function bar() {
  const arch = cats.filter(c => c.archived);
  const note = (root.files.find(f => f.text && /readme/i.test(f.name)) || {}).text || '';
  const first = note.split('\n').map(x => x.trim()).filter(Boolean)[0] || '';
  return `<footer class="bar"><div class="wrap">
    <b>${esc(LIB.built.slice(0, 10).replace(/-/g, '.'))}</b>
    <span class="chips"><i></i><i></i><i></i><i></i><i></i></span>
    <nav>${arch.map(c => `<a href="${hrefOf(c.path)}">${esc(c.label)}</a>`).join('')}<a href="#/~">使用范围与整理规则</a></nav>
    <p>${esc(first.length > 64 ? first.slice(0, 62) + '…' : first)}</p>
  </div></footer>`;
}

function catHead(cat, big) {
  const n = cat.items.length;
  return `<header class="cat-head${big ? ' big' : ''}">
    <a class="cat-name" href="${hrefOf(cat.path)}">${cat.num ? `<span class="num">${esc(cat.num)}</span>` : ''}<h2>${esc(cat.label)}</h2></a>
    ${catDesc[cat.name] ? `<p>${esc(catDesc[cat.name])}</p>` : ''}
    ${big ? eventMark() : `<a class="all" href="${hrefOf(cat.path)}">全部 ${n} ${ICON.next}</a>`}
  </header>`;
}

function home() {
  const coverFile = files.find(f => f.p === CFG.cover && isVisual(f)) ||
    files.filter(f => f.k === 'image' && f.w > f.h && f.v && !/归档|源文件/.test(f.p)).sort((a, b) => b.w * b.h - a.w * a.h)[0];
  const mark = files.find(f => f.p === CFG.wordmark);
  const items = cats.filter(c => !c.archived).flatMap(c => c.items);
  let html = `<section class="hero">
    ${coverFile ? `<img class="hero-img" src="${esc(viewUrl(coverFile))}" style="object-position:${esc(CFG.coverFocus)}" alt="">` : ''}
    <div class="hero-fade"></div>
    <div class="wrap hero-text">
      ${mark ? `<img class="wordmark" src="${esc(viewUrl(mark))}" alt="${esc(LIB.name)}">` : `<h1>${esc(CFG.title || LIB.name)}</h1>`}
      <p>${esc(CFG.subtitle || LIB.name)}</p>
    </div>
  </section><main class="wrap home">`;
  for (const cat of cats) {
    if (cat.archived || !cat.items.length) continue;
    html += `<section class="shelf">${catHead(cat)}<div class="strip">${cat.items.filter(it => !it.archived).sort((a, b) => b.mtime - a.mtime).map(it => card(it, true)).join('')}</div></section>`;
  }
  html += `<p class="tally">${items.length} 件 · ${files.length} 个文件</p></main>`;
  return html;
}

function folderPage(d, q) {
  // 大类，或者大类下面的一层分组
  const cat = cats.find(c => d.path === c.path || d.path.startsWith(c.path + '/'));
  const scoped = d.path !== cat.path;
  const groups = cat.groups.filter(g => g.dir.path === d.path || g.dir.path.startsWith(d.path + '/'));
  let html = `<main class="wrap page">`;
  html += scoped
    ? `<header class="sheet-head"><div><h1 class="title">${esc(d.name)}</h1><nav class="crumb"><a href="${hrefOf(cat.path)}">${esc(cat.num)} ${esc(cat.label)}</a></nav></div>${eventMark()}</header>`
    : catHead(cat, true);
  if (!scoped && cat.loose.length) html += `<section class="sec">${gallery(cat.loose, null, q)}</section>`;
  for (const g of groups) {
    const rel = g.dir.path.slice(d.path.length + 1);
    if (rel) html += `<h3 class="group"><a href="${hrefOf(g.dir.path)}">${esc(rel.split('/').join(' · '))}</a></h3>`;
    html += `<div class="wall">${g.items.map(it => card(it)).join('')}</div>`;
  }
  return html + `</main>`;
}

function itemPage(it, q) {
  const cat = it.cat;
  const sibs = cat.items;
  const at = sibs.indexOf(it);
  const crumb = [`<a href="${hrefOf(cat.path)}">${esc(cat.num)} ${esc(cat.label)}</a>`];
  let p = cat.path;
  it.trail.forEach(t => { p += '/' + t; crumb.push(`<a href="${hrefOf(p)}">${esc(t)}</a>`); });
  const secName = { source: '源文件', input: '素材', archive: '归档' };
  let html = `<main class="wrap page item">
    <header class="sheet-head"><div><h1 class="title">${esc(it.name)}</h1>
      <nav class="crumb">${crumb.join('<span>-</span>')}<button class="chip" data-act="copydir" data-path="${esc(it.path)}">${ICON.copy}<span>文件夹路径</span></button></nav></div>${eventMark()}</header>`;
  if (it.all.some(f => f.mono)) html += palette();
  const leads = it.finals.filter(f => isVisual(f) && !f.sh && /展示|预览/.test(f.stem));
  const rest = it.finals.filter(f => !leads.includes(f));
  if (leads.length) {
    html += `<section class="stage lead">${leads.map(f => { viewFiles.push(f.i); return `<a data-f="${f.i}" href="${hrefOf(q.path, 'v=' + f.i)}" style="--r:${ratioOf(f).toFixed(3)}" title="${esc(f.name)}"><img src="${esc(viewUrl(f))}" alt=""></a>`; }).join('')}</section>`;
  }
  if (it.shows.length) {
    // 成品图直接摆在底上；印刷用的文件退到下面一段
    const stage = bestFirst(it.shows);
    // 已经有做好的展示图、而成品图只有一张时，就不再重复摆一遍
    if (!(leads.length && stage.length === 1)) html += `<section class="stage n${Math.min(stage.length, 4)}">${stage.map(f => {
      viewFiles.push(f.i);
      return `<a data-f="${f.i}" href="${hrefOf(q.path, 'v=' + f.i)}" style="--r:${(f.shw / f.shh).toFixed(3)}" title="${esc(f.name)}"><img src="${esc(showUrl(f))}" alt="">${stage.length > 1 && f.tags.length ? `<span>${esc((f.base === it.name ? f.tags.join(' · ') : f.stem).replace(/[-·，,\s]*印刷/, '').replace(/[（(]\s*[)）]/, '').trim())}</span>` : ''}</a>`;
    }).join('')}</section>`;
    html += `<section class="sec"><h3>印刷文件</h3>${gallery(rest, it, q, { rh: 170 })}</section>`;
  } else if (rest.length) html += `<section class="sec finals">${gallery(rest, it, q, leads.length ? { rh: 190 } : {})}</section>`;
  for (const s of it.sections) {
    const title = s.role === 'sub' ? s.label.split('/').join(' · ') : s.label.split('/').map((x, n) => n ? x : secName[s.role]).join(' · ');
    const fold = s.role === 'archive';
    const body = gallery(s.files, s.role === 'sub' ? null : it, q, s.role === 'sub' ? {} : { rh: 170 });
    html += fold
      ? `<details class="sec fold"><summary><h3>${esc(title)}</h3><i>${s.files.length}</i></summary>${body}</details>`
      : `<section class="sec"><h3>${esc(title)}</h3>${body}</section>`;
  }
  html += `<nav class="pager">
    ${at > 0 ? `<a href="${hrefOf(sibs[at - 1].path)}">${ICON.prev}<span>${esc(sibs[at - 1].name)}</span></a>` : '<span></span>'}
    ${at < sibs.length - 1 ? `<a href="${hrefOf(sibs[at + 1].path)}"><span>${esc(sibs[at + 1].name)}</span>${ICON.next}</a>` : '<span></span>'}
  </nav></main>`;
  return html;
}

function searchPage(q) {
  const terms = q.q.toLowerCase().split(/\s+/).filter(Boolean);
  const hit = files.filter(f => terms.every(t => f.low.includes(t)));
  const groups = new Map();
  hit.slice(0, 600).forEach(f => {
    const it = itemOfFile(f);
    const key = it ? it.path : f.dirNode.path;
    if (!groups.has(key)) groups.set(key, { it, path: key, files: [] });
    groups.get(key).files.push(f);
  });
  let html = `<main class="wrap page"><h1 class="title sm">${esc(q.q)}<i>${hit.length}</i></h1>`;
  if (!hit.length) html += `<p class="none">没有找到。可以试试更短的词，或文件格式（svg、af）。</p>`;
  for (const g of groups.values()) {
    html += `<section class="sec"><h3><a href="${hrefOf(g.path)}">${esc(g.path.split('/').join(' · ') || LIB.name)}</a></h3>${gallery(g.files, null, q, { rh: 170 })}</section>`;
  }
  return html + `</main>`;
}

/* 够用的 Markdown：标题、列表、表格、段落、行内代码和加粗 */
function md(src) {
  const inline = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  const out = []; let list = null, table = null, para = [];
  const flush = () => {
    if (para.length) { out.push(`<p>${para.map(inline).join('<br>')}</p>`); para = []; }
    if (list) { out.push(`<${list.tag}>${list.items.map(x => `<li>${inline(x)}</li>`).join('')}</${list.tag}>`); list = null; }
    if (table) { out.push(`<table>${table.map((r, n) => `<tr>${r.map(c => n ? `<td>${inline(c)}</td>` : `<th>${inline(c)}</th>`).join('')}</tr>`).join('')}</table>`); table = null; }
  };
  for (const raw of src.split('\n')) {
    const line = raw.trimEnd(); let m;
    if (!line.trim()) { flush(); continue; }
    if ((m = line.match(/^(#{1,4})\s+(.*)$/))) { flush(); out.push(`<h${m[1].length + 1}>${inline(m[2])}</h${m[1].length + 1}>`); continue; }
    if (/^\s*\|.*\|\s*$/.test(line)) {
      if (para.length || list) flush();
      const cells = line.trim().slice(1, -1).split('|').map(s => s.trim());
      if (cells.every(c => /^:?-+:?$/.test(c))) continue;
      (table = table || []).push(cells); continue;
    }
    if ((m = line.match(/^\s*(?:[-*]|(\d+)\.)\s+(.*)$/))) {
      if (para.length || table) flush();
      const tag = m[1] ? 'ol' : 'ul';
      if (!list || list.tag !== tag) { flush(); list = { tag, items: [] }; }
      list.items.push(m[2]); continue;
    }
    if (list || table) flush();
    para.push(line.trim());
  }
  flush();
  return out.join('');
}

function docsPage() {
  const docs = root.files.filter(f => f.text);
  return `<main class="wrap page docs">${docs.map(f => `<article class="doc"><h1 class="title sm">${esc(f.stem)}</h1>${md(f.text)}</article>`).join('') || '<p class="none">素材库根目录里没有说明文档。</p>'}</main>`;
}

/* ---------- 单色素材：换颜色、换底色、导出 ---------- */

const COLORS = [['主绿', '#84b403'], ['深绿', '#4a6301'], ['浅绿', '#e2ecc6'], ['奶白', '#f7fce8'], ['白', '#ffffff'], ['黑', '#1d2610']];
const GROUNDS_USER = [['纸白', '#fafbf4'], ['奶白', '#f7fce8'], ['主绿', '#84b403'], ['深绿', '#4a6301'], ['黑', '#12160c']];
const TINT = { color: '', ground: '' };      // 只在这次打开期间有效：刷新就回到原色，免得下次来看时认错颜色
const lumOf = h => (0.2126 * parseInt(h.slice(1, 3), 16) + 0.7152 * parseInt(h.slice(3, 5), 16) + 0.0722 * parseInt(h.slice(5, 7), 16)) / 255;
/* 没选底色时：换成浅颜色就自动垫深底，免得看不见 */
const userGround = () => TINT.ground || (TINT.color ? (lumOf(TINT.color) > 0.72 ? '#4c5b38' : '#f4f6ec') : '');

function palette() {
  const sw = (key, val, name, cls = '') => `<button class="sw ${cls}${TINT[key === 'tint' ? 'color' : 'ground'] === val ? ' on' : ''}" data-${key}="${val}" title="${name}" style="--c:${val && val !== 'grid' ? val : 'transparent'}"></button>`;
  const custom = (pick, on) => `<label class="sw custom${on ? ' on' : ''}" title="自己选"><input type="color" data-pick="${pick}" value="${/^#[0-9a-f]{6}$/i.test(TINT[pick]) ? TINT[pick] : '#84b403'}"></label>`;
  const isPreset = (v, list) => !v || v === 'grid' || list.some(x => x[1] === v);
  return `<div class="pal"><span>颜色</span>${sw('tint', '', '原色', 'none')}${COLORS.map(c => sw('tint', c[1], c[0])).join('')}${custom('color', !isPreset(TINT.color, COLORS))}
    <span>底色</span>${sw('ground', '', '自动', 'none')}${GROUNDS_USER.map(c => sw('ground', c[1], c[0])).join('')}${sw('ground', 'grid', '透明格', 'grid')}${custom('ground', !isPreset(TINT.ground, GROUNDS_USER))}</div>`;
}

function applyTint() {
  const root = document.documentElement, flood = document.querySelector('#fx-tint feFlood');
  if (TINT.color) { root.dataset.tint = '1'; if (flood) flood.setAttribute('flood-color', TINT.color); } else delete root.dataset.tint;
  const g = userGround();
  if (g) { root.dataset.ground = g === 'grid' ? 'grid' : '1'; root.style.setProperty('--user-ground', g === 'grid' ? 'transparent' : g); }
  else { delete root.dataset.ground; root.style.removeProperty('--user-ground'); }
  document.querySelectorAll('main .pal').forEach(p => p.outerHTML = palette());
  Lightbox.repaint();
}

/* 把矢量文件里的颜色都换成选定的颜色（和整理素材时的做法一样） */
function recolour(svg, c) {
  svg = svg.replace(/#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b/g, c).replace(/rgba?\(\s*\d+[\s,]+\d+[\s,]+\d+[^)]*\)/g, c)
    .replace(/((?:fill|stroke)\s*[:=]\s*["']?)(?:white|black)\b/g, '$1' + c);
  return svg.replace(/<svg\b[^>]*>/, m => /\sfill\s*=/.test(m) ? m : m.slice(0, -1) + ` fill="${c}">`);
}
let svgSrc;
const loadSvgSrc = () => svgSrc || (svgSrc = new Promise((ok, no) => {
  if (window.SVGSRC) return ok(window.SVGSRC);
  const s = document.createElement('script'); s.src = 'data/svg.js'; s.onload = () => ok(window.SVGSRC || {}); s.onerror = no; document.head.appendChild(s);
}));
function save(blob, name) {
  const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name });
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
async function exportTinted(f, kind) {
  let src; try { src = (await loadSvgSrc())[f.p]; } catch {}
  if (!src) return toast('这个文件导不出来');
  const c = TINT.color, label = c ? ((COLORS.find(x => x[1] === c) || [c.slice(1)])[0]) : '';
  const svg = c ? recolour(src, c) : src;
  const name = f.stem.replace(/[）)]\s*$/, m => label ? '，' + label + m : m) + (label && !/[）)]\s*$/.test(f.stem) ? '（' + label + '）' : '');
  if (kind === 'svg') return save(new Blob([svg], { type: 'image/svg+xml' }), name + '.svg');
  // PNG：长边 2048；选了底色就带上底色，否则透明
  const img = new Image();
  img.onload = () => {
    const r = (f.w && f.h) ? f.w / f.h : (img.naturalWidth / img.naturalHeight || 1), L = 2048;
    const cv = Object.assign(document.createElement('canvas'), { width: Math.round(r >= 1 ? L : L * r), height: Math.round(r >= 1 ? L / r : L) });
    const g = cv.getContext('2d');
    if (TINT.ground && TINT.ground !== 'grid') { g.fillStyle = TINT.ground; g.fillRect(0, 0, cv.width, cv.height); }
    g.drawImage(img, 0, 0, cv.width, cv.height);
    cv.toBlob(b => b ? save(b, name + '.png') : toast('导出没有成功'), 'image/png');
  };
  img.onerror = () => toast('导出没有成功');
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
}

/* ---------- 路由 ---------- */

function parse() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [p, qs] = raw.split('?');
  const q = Object.fromEntries(new URLSearchParams(qs || ''));
  let path = ''; try { path = decodeURIComponent(p || ''); } catch { path = p || ''; }
  q.path = path.replace(/\/+$/, '');
  return q;
}

let lastKey = null;
function render() {
  const q = parse();
  if (q.theme === 'dark' || q.theme === 'light') document.documentElement.dataset.theme = q.theme;
  const key = q.path + '|' + (q.q || '');
  if (key !== lastKey) {
    viewFiles = [];
    let body;
    if (q.q) body = searchPage(q);
    else if (q.path === '~') body = docsPage();
    else if (!q.path) body = home();
    else {
      const it = itemByPath.get(q.path), d = dirAt(q.path);
      body = it ? itemPage(it, q) : (d && d !== root) ? folderPage(d, q) : `<main class="wrap page"><p class="none">这个位置现在没有东西了。<a href="#/">回首页</a></p></main>`;
    }
    const keepFocus = document.activeElement && document.activeElement.id === 'q';
    const caret = keepFocus ? document.activeElement.selectionStart : 0;
    app.innerHTML = topbar(q) + body + bar();
    app.className = !q.path && !q.q ? 'at-home' : '';
    if (keepFocus) { const i = document.getElementById('q'); i.focus(); i.setSelectionRange(caret, caret); }
    else if (lastKey !== null && lastKey.split('|')[0] !== q.path) window.scrollTo(0, 0);
    lastKey = key;
    document.title = (q.q || q.path.split('/').pop().replace(/^~$/, '说明') || '') + (q.q || q.path ? ' · ' : '') + '素材库';
    watchFonts(); onScroll();
  }
  if (q.v != null && files[+q.v]) Lightbox.open(files[+q.v]); else Lightbox.close(true);
}

/* 字体卡片：滚到眼前才去读那个字体文件 */
let fontIO;
function watchFonts() {
  if (fontIO) fontIO.disconnect();
  const els = document.querySelectorAll('[data-font]');
  if (!els.length || !window.FontFace) return;
  fontIO = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    fontIO.unobserve(e.target); useFont(files[+e.target.dataset.font], e.target.querySelector('.spec'));
  }), { rootMargin: '200px' });
  els.forEach(el => fontIO.observe(el));
}
const loadedFonts = new Map();
function useFont(f, el) {
  const fam = 'f' + f.i;
  if (!loadedFonts.has(fam)) loadedFonts.set(fam, new FontFace(fam, `url("${fileUrl(f)}")`, f.wght ? { weight: `${f.wght[0]} ${f.wght[1]}` } : {}).load().then(x => (document.fonts.add(x), x)));
  loadedFonts.get(fam).then(() => { if (el) { el.style.fontFamily = fam; el.classList.add('ready'); } }).catch(() => {});
}

/* ---------- 放大看 ---------- */

const Lightbox = (() => {
  let el, stage, canvas, cur = null, pushed = false, Z = { s: 1, x: 0, y: 0, w: 1, h: 1, fit: 1 }, full = false, ground = 0;
  const GROUNDS = ['auto', 'light', 'dark', 'grid'];

  function build() {
    el = document.createElement('div'); el.id = 'lb'; el.hidden = true;
    el.innerHTML = `<div class="lb-stage"><div class="lb-canvas"></div></div>
      <header class="lb-top"><div class="lb-name"></div><div class="lb-acts">
        <span class="lb-export" hidden><button data-lb="svg">导出 SVG</button><button data-lb="png">导出 PNG</button></span>
        <button class="ib" data-lb="ground" title="换底色">${ICON.ground}</button>
        <button class="ib" data-lb="fit" title="适应窗口 / 原始大小">${ICON.fit}</button>
        <button class="ib" data-lb="copy" title="复制文件路径">${ICON.copy}</button>
        <a class="ib" data-lb="open" target="_blank" rel="noopener" title="在新标签页打开原文件">${ICON.open}</a>
        <button class="ib" data-lb="close" title="关闭">${ICON.close}</button></div></header>
      <button class="lb-nav prev" data-lb="prev" title="上一个">${ICON.prev}</button>
      <button class="lb-nav next" data-lb="next" title="下一个">${ICON.next}</button>
      <footer class="lb-meta"></footer>`;
    document.body.appendChild(el);
    stage = el.querySelector('.lb-stage'); canvas = el.querySelector('.lb-canvas');
    el.addEventListener('click', e => {
      const b = e.target.closest('[data-lb]'); if (!b) { if (e.target === stage && !moved) close(); return; }
      const a = b.dataset.lb;
      if (a === 'close') close();
      else if (a === 'prev') step(-1);
      else if (a === 'next') step(1);
      else if (a === 'copy') copy(absPath(cur));
      else if (a === 'ground') { ground = (ground + 1) % GROUNDS.length; paintGround(); }
      else if (a === 'svg' || a === 'png') exportTinted(cur, a);
      else if (a === 'fit') { Math.abs(Z.s - Z.fit) < 1e-3 ? zoomTo(1, stage.clientWidth / 2, stage.clientHeight / 2) : (layout(), apply(true)); }
    });
    // 触控板两指滑动是平移，捏合是缩放；鼠标滚轮是缩放（长图除外：滚轮往下读）
    stage.addEventListener('wheel', e => {
      if (!canvas.classList.contains('zoomable')) return;
      e.preventDefault();
      const mouseWheel = e.deltaMode === 1 || (e.deltaX === 0 && Math.abs(e.deltaY) >= 50 && Number.isInteger(e.deltaY));
      if (e.ctrlKey || e.metaKey || (mouseWheel && !canvas.classList.contains('longread'))) {
        const k = Math.exp(-e.deltaY * (e.ctrlKey && !mouseWheel ? 0.012 : 0.0022));
        zoomTo(Z.s * k, e.clientX, e.clientY - stage.getBoundingClientRect().top);
      } else { Z.x -= e.deltaX; Z.y -= e.deltaY; apply(); }
    }, { passive: false });
    const pts = new Map(); let moved = false, pinch = 0;
    stage.addEventListener('pointerdown', e => {
      if (!canvas.classList.contains('zoomable') || e.button) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]); moved = false; stage.setPointerCapture(e.pointerId);
      if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
    });
    stage.addEventListener('pointermove', e => {
      const p = pts.get(e.pointerId); if (!p) return;
      const dx = e.clientX - p[0], dy = e.clientY - p[1];
      if (Math.abs(dx) + Math.abs(dy) > 2) moved = true;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 2) {
        const [a, b] = [...pts.values()]; const dist = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (pinch) zoomTo(Z.s * dist / pinch, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - stage.getBoundingClientRect().top);
        pinch = dist;
      } else { Z.x += dx; Z.y += dy; apply(); stage.classList.add('grab'); }
    });
    const up = e => { pts.delete(e.pointerId); pinch = 0; stage.classList.remove('grab'); setTimeout(() => moved = false, 0); };
    stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
    stage.addEventListener('dblclick', e => {
      if (!canvas.classList.contains('zoomable')) return;
      const y = e.clientY - stage.getBoundingClientRect().top;
      Math.abs(Z.s - Z.fit) < 1e-3 ? zoomTo(Math.max(1, Z.fit * 2.5), e.clientX, y) : (layout(), apply(true));
    });
    window.addEventListener('resize', () => { if (cur && !el.hidden) { layout(); apply(); } });
  }

  function layout() {
    const vw = stage.clientWidth, vh = stage.clientHeight, pad = vw < 700 ? 12 : 40;
    const long = Z.h / Z.w > 2.3;
    let fit = Math.min((vw - pad * 2) / Z.w, (vh - pad * 2) / Z.h);
    if (long) fit = Math.min((vw - pad * 2) / Z.w, 860 / Z.w);
    const vector = cur && cur.k === 'vector';
    if (!vector) fit = Math.min(fit, Math.max(1, 420 / Math.max(Z.w, Z.h)));   // 小图最多放大到 420 像素见方
    Z.fit = Z.s = fit;
    Z.x = (vw - Z.w * fit) / 2;
    Z.y = long ? pad : (vh - Z.h * fit) / 2;
    canvas.classList.toggle('longread', long);
  }
  function apply(smooth) {
    const vw = stage.clientWidth, vh = stage.clientHeight, keep = 80;
    Z.x = Math.min(vw - keep, Math.max(keep - Z.w * Z.s, Z.x));
    Z.y = Math.min(vh - keep, Math.max(keep - Z.h * Z.s, Z.y));
    canvas.style.transition = smooth ? 'transform .28s cubic-bezier(.2,.8,.2,1)' : 'none';
    canvas.style.transform = `translate(${Z.x}px,${Z.y}px) scale(${Z.s})`;
    sharpen();
  }
  function zoomTo(s, cx, cy) {
    s = Math.min(Math.max(s, Z.fit * 0.5), Math.max(3, Z.fit * 4));
    Z.x = cx - (cx - Z.x) * s / Z.s; Z.y = cy - (cy - Z.y) * s / Z.s; Z.s = s; apply();
  }
  /* 放大到预览图不够清楚时，换上原图 */
  function sharpen() {
    const img = canvas.querySelector('img');
    if (!img || full || !cur.v || !inBrowser(cur) || cur.s > 160e6) return;
    const shown = Z.w * Z.s * (window.devicePixelRatio || 1);
    if (shown < (img.naturalWidth || 1e9) * 1.15) return;
    full = true;
    const f = cur, big = new Image();
    big.onload = () => { if (cur === f) img.src = big.src; };
    big.src = fileUrl(f);
  }
  function paintGround() {
    const g = GROUNDS[ground];
    const auto = cur.d ? 'dark' : (cur.a || cur.k === 'vector') ? 'light' : 'none';
    canvas.dataset.ground = g === 'auto' ? auto : g;
    canvas.style.background = '';
    if (cur.mono && g === 'auto') {            // 单色素材跟着页面上选的颜色和底色走
      const ug = userGround();
      if (ug === 'grid') canvas.dataset.ground = 'grid';
      else if (ug) { canvas.dataset.ground = 'user'; canvas.style.background = ug; }
    }
  }

  function show(f) {
    cur = f; full = false;
    const it = itemOfFile(f);
    const name = f.k === 'font' && f.fam ? f.fam + (f.sub ? ' ' + f.sub : '') : f.base;
    el.querySelector('.lb-name').innerHTML = `<b>${esc(name)}</b>${f.tags.map(t => `<i>${esc(t)}</i>`).join('')}`;
    const dim = f.w && f.h ? `${f.w} × ${f.h}` : '';
    const where = f.p.split('/').slice(0, -1).join(' / ');
    const note = f.k === 'source' && isVisual(f) ? '源文件，这里只是预览图' : '';
    el.querySelector('.lb-meta').innerHTML = [dim, f.ext.toUpperCase(), size(f.s), day(f.m), note].filter(Boolean).map(x => `<span>${esc(x)}</span>`).join('') +
      `<a href="${hrefOf(it ? it.path : f.dirNode.path)}" data-lb="close">${esc(where)}</a>`;
    const open = el.querySelector('[data-lb=open]');
    const canOpen = inBrowser(f) || ['pdf', 'mp4', 'webm', 'mov', 'txt', 'md', 'html'].includes(f.ext);
    open.hidden = !canOpen; if (canOpen) open.href = fileUrl(f);
    const at = viewFiles.indexOf(f.i);
    el.querySelector('.prev').hidden = at <= 0; el.querySelector('.next').hidden = at < 0 || at >= viewFiles.length - 1;
    canvas.className = 'lb-canvas'; canvas.style.transform = ''; canvas.style.width = canvas.style.height = '';
    const zoomBtns = el.querySelectorAll('[data-lb=ground],[data-lb=fit]');
    if (f.k === 'video') {
      canvas.innerHTML = `<video src="${esc(fileUrl(f))}" controls playsinline></video>`;
    } else if (f.text != null) {
      canvas.innerHTML = `<article class="doc">${f.ext === 'md' ? md(f.text) : `<pre>${esc(f.text)}</pre>`}</article>`;
    } else if (f.k === 'font') {
      canvas.innerHTML = `<div class="fontview"><div class="spec" contenteditable="true" spellcheck="false">${esc(CFG.specimen)}</div><p>${esc([f.fam, f.sub, f.var ? '可变字体' : ''].filter(Boolean).join(' · '))}</p></div>`;
      useFont(f, canvas.querySelector('.spec'));
    } else if (isVisual(f)) {
      Z.w = f.w || f.tw || 1000; Z.h = f.h || f.th || 1000;
      canvas.classList.add('zoomable');
      canvas.style.width = Z.w + 'px'; canvas.style.height = Z.h + 'px';
      // 原图找不到时（比如只拷走了这个文件夹）退回到预览图
      canvas.innerHTML = `<img src="${esc(viewUrl(f))}" alt="" draggable="false"${f.t ? ` onerror="this.onerror=null;this.src='cache/t/${f.t}'"` : ''}>`;
      paintGround(); layout(); apply();
    } else {
      canvas.innerHTML = `<div class="nopreview">${ICON.file}<b>${esc(f.name)}</b><p>这个格式没有预览。复制路径后用对应的软件打开。</p></div>`;
    }
    zoomBtns.forEach(b => b.hidden = !canvas.classList.contains('zoomable'));
    canvas.classList.toggle('tintable', !!f.mono);
    const old = el.querySelector('.pal'); if (old) old.remove();
    if (f.mono && isVisual(f)) el.insertAdjacentHTML('beforeend', palette());
    el.querySelector('.lb-export').hidden = !(f.mono && f.ext === 'svg');
  }

  function open(f) {
    if (!el) build();
    if (el.hidden) { el.hidden = false; document.documentElement.classList.add('lb-open'); requestAnimationFrame(() => el.classList.add('on')); }
    if (cur !== f) show(f);
  }
  function close(silent) {
    if (!el || el.hidden) return;
    el.classList.remove('on'); el.hidden = true; cur = null; canvas.innerHTML = '';
    document.documentElement.classList.remove('lb-open');
    if (silent) return;
    const q = parse();
    if (pushed) { pushed = false; history.back(); }
    else history.replaceState(null, '', hrefOf(q.path, q.q ? 'q=' + encodeURIComponent(q.q) : ''));
  }
  function step(n) {
    const at = viewFiles.indexOf(cur.i), next = files[viewFiles[at + n]];
    if (!next) return;
    const q = parse();
    history.replaceState(null, '', hrefOf(q.path, (q.q ? 'q=' + encodeURIComponent(q.q) + '&' : '') + 'v=' + next.i));
    show(next);
  }
  return {
    open, close, step, repaint() { if (cur && el && !el.hidden) { paintGround(); const p = el.querySelector('.pal'); if (p) p.outerHTML = palette(); } },
    get on() { return el && !el.hidden; },
    markPushed() { pushed = true; },
    key(e) {
      if (e.target.isContentEditable) { if (e.key === 'Escape') e.target.blur(); return; }
      if (e.key === 'Escape') close();
      else if (e.key === 'ArrowLeft') step(-1);
      else if (e.key === 'ArrowRight') step(1);
      else if (e.key === '0') { layout(); apply(true); }
      else if (e.key === '1') zoomTo(1, stage.clientWidth / 2, stage.clientHeight / 2);
      else if (e.key === '=' || e.key === '+') zoomTo(Z.s * 1.3, stage.clientWidth / 2, stage.clientHeight / 2);
      else if (e.key === '-') zoomTo(Z.s / 1.3, stage.clientWidth / 2, stage.clientHeight / 2);
    },
  };
})();

/* ---------- 事件 ---------- */

document.addEventListener('click', e => {
  const t = e.target.closest('[data-f]');
  if (t && !e.metaKey && !e.ctrlKey && !Lightbox.on) {
    e.preventDefault(); Lightbox.markPushed(); location.hash = t.getAttribute('href');
    return;
  }
  const sw = e.target.closest('[data-tint],[data-ground]');
  if (sw && sw.tagName === 'BUTTON') {
    if (sw.dataset.tint != null) TINT.color = sw.dataset.tint; else TINT.ground = sw.dataset.ground;
    applyTint(); return;
  }
  const b = e.target.closest('[data-act]'); if (!b) return;
  const a = b.dataset.act;
  if (a === 'theme') {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next; store.set('theme', next);
    b.innerHTML = next === 'dark' ? ICON.sun : ICON.moon;
  } else if (a === 'copydir') copy(absPath(b.dataset.path));
  else if (a === 'rows') b.parentElement.classList.toggle('open');
});

let searchTimer;
document.addEventListener('input', e => {
  if (e.target.dataset.pick) { TINT[e.target.dataset.pick] = e.target.value; applyTint(); return; }
  if (e.target.id !== 'q') return;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    const v = e.target.value.trim(), q = parse();
    const url = v ? hrefOf(q.q ? q.path : q.path, 'q=' + encodeURIComponent(v)) : hrefOf(q.path);
    if (q.q) history.replaceState(null, '', url); else history.pushState(null, '', url);
    render();
  }, 140);
});

document.addEventListener('keydown', e => {
  if (Lightbox.on) return Lightbox.key(e);
  const typing = /^(INPUT|TEXTAREA)$/.test(e.target.tagName) || e.target.isContentEditable;
  if (e.key === '/' && !typing) { e.preventDefault(); document.getElementById('q').focus(); }
  else if (e.key === 'Escape' && e.target.id === 'q') { e.target.value = ''; e.target.dispatchEvent(new Event('input', { bubbles: true })); e.target.blur(); }
});

function onScroll() { const top = document.querySelector('.top'); if (top) top.classList.toggle('solid', window.scrollY > 24); }
window.addEventListener('scroll', onScroll, { passive: true });
window.addEventListener('hashchange', render);
window.addEventListener('popstate', render);

const saved = store.get('theme');
if (saved) document.documentElement.dataset.theme = saved;
document.body.insertAdjacentHTML('afterbegin', '<svg id="fx" aria-hidden="true"><filter id="fx-ink" color-interpolation-filters="sRGB"><feFlood/><feComposite in2="SourceAlpha" operator="in"/></filter><filter id="fx-tint" color-interpolation-filters="sRGB"><feFlood flood-color="#84b403"/><feComposite in2="SourceAlpha" operator="in"/></filter></svg>');
{ // 地址里可以带上颜色，方便把"这个颜色的样子"发给别人：?tint=4a6301&ground=f7fce8
  const q0 = parse();
  if (/^[0-9a-f]{6}$/i.test(q0.tint || '')) TINT.color = '#' + q0.tint;
  if (/^[0-9a-f]{6}$/i.test(q0.ground || '')) TINT.ground = '#' + q0.ground;
}
render();
applyTint();
})();
