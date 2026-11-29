// Read-only dump of an Affinity document: layer tree, raw vector shapes (beziers in page coordinates),
// fills/strokes, plus where text and images sit. Never edits or saves the document.
const {Document} = require('/document.js');
const {Colour} = require('/colours.js');
const DOC = __DOC__, TITLE = __TITLE__, MAX_LEAVES = __MAX__, INCLUDE_HIDDEN = __HIDDEN__;
const d = Document.load(DOC);
if (d.title !== TITLE) throw Error('wrong doc ' + d.title);
function g(f, dflt){ try { const v = f(); return v === undefined ? dflt : v; } catch (e) { return dflt; } }
function r3(v){ return Math.round(v * 1000) / 1000; }
function box(n){ const b = g(() => n.spreadBaseBox, null); return b && Math.abs(b.x) < 1e9 ? [r3(b.x), r3(b.y), r3(b.width), r3(b.height)] : null; }
function col(c){ if (!c) return null; const k = g(() => c.rgba8, null); return k ? [k.r, k.g, k.b, k.alpha !== undefined ? k.alpha : 255] : null; }
function fillInfo(fd){
  if (!fd) return null; const f = g(() => fd.fill, null); if (!f) return null;
  const t = String(g(() => f.fillType, '?')); const o = {t};
  if (t === 'Solid') o.c = col(g(() => f.colour, null));
  else if (t === 'Gradient') {
    o.stops = g(() => f.gradient.stops.map(s => { let c = g(() => col(s.colour), null); if (!c) c = g(() => col(new Colour(s.colour)), null);
      if (!c && !fillInfo.dbg) { fillInfo.dbg = 1; console.log('STOPKEYS ' + Object.keys(s).join(',') + ' ' + JSON.stringify(s).slice(0, 300)); }
      return [r3(s.position), c]; }), null);
    o.gt = String(g(() => f.gradientFillType, '?'));
  }
  return o;
}
function leaf(n, path){
  const o = {path, tag: n[Symbol.toStringTag], op: r3(g(() => n.globalOpacity, 1)), bm: String(g(() => n.blendMode, 'Normal'))};
  const pc = n.polyCurve.clone().transform(n.baseToSpreadTransform);
  o.wind = String(g(() => n.curvesInterface.windingOrder, 'OddEven')); o.curves = [];
  for (let i = 0; i < pc.curveCount; i++) {
    const c = pc.at(i); if (g(() => c.isEmpty, false)) continue;
    const bz = Array.from(c.beziers); if (!bz.length) continue;
    const pts = [r3(bz[0].start.x), r3(bz[0].start.y)];
    for (const b of bz) pts.push(r3(b.c1.x), r3(b.c1.y), r3(b.c2.x), r3(b.c2.y), r3(b.end.x), r3(b.end.y));
    o.curves.push({z: c.isClosed ? 1 : 0, p: pts});
  }
  if (g(() => n.hasBrushFill, false)) o.fill = fillInfo(g(() => n.brushFillDescriptor, null));
  if (g(() => n.hasPenFill, false) && String(g(() => n.lineType, 'None')) !== 'None' && g(() => n.lineWeight, 0) > 0) {
    o.stroke = fillInfo(g(() => n.penFillDescriptor, null)); o.sw = r3(g(() => n.lineWeight, 0)); o.sa = String(g(() => n.strokeAlignment, 'Centre')); o.cap = String(g(() => n.lineCap, '')); o.join = String(g(() => n.lineJoin, ''));
  }
  return o;
}
let count = 0, truncated = false, buf = [];
function flush(si){ if (buf.length) { console.log('LEAVES ' + JSON.stringify({si, items: buf})); buf = []; } }
function walk(n, path, depth, vis, si, tree){
  const tag = n[Symbol.toStringTag]; const v = vis && g(() => n.isVisible, true);
  const kids = Array.from(n.children || []);
  if (depth <= 2) tree.push([path, tag, String(g(() => n.userDescription || n.description, '')).slice(0, 60), v ? 1 : 0, box(n), kids.length]);
  if (!v && !INCLUDE_HIDDEN) return;
  if (tag === 'PolyCurveNode' || tag === 'ShapeNode') {
    if (count >= MAX_LEAVES) { truncated = true; return; }
    try { const o = leaf(n, path); o.vis = v ? 1 : 0; buf.push(o); } catch (e) { buf.push({path, tag, err: String(e)}); }
    count++; if (buf.length >= 250) flush(si);
  } else if (tag === 'ArtTextNode' || tag === 'FrameTextNode') {
    buf.push({path, tag, text: String(g(() => n.description, '')).slice(0, 200), box: box(n), vis: v ? 1 : 0});
  } else if (tag === 'ImageNode' || tag === 'RasterNode' || tag === 'EmbeddedDocumentNode') {
    buf.push({path, tag, img: String(g(() => n.userDescription || n.description, '')).slice(0, 80), box: box(n), vis: v ? 1 : 0});
  }
  kids.forEach((c, i) => walk(c, path + '/' + i, depth + 1, v, si, tree));
}
const spreads = Array.from(d.spreads);
spreads.forEach((s, si) => {
  const tree = []; const layers = Array.from(s.layers);
  layers.forEach((l, i) => walk(l, String(i), 0, true, si, tree)); flush(si);
  console.log('SPREAD ' + JSON.stringify({si, box: box(s), layers: layers.length, tree}));
});
d.close();
console.log('DONE ' + JSON.stringify({leaves: count, truncated, current: Document.current ? Document.current.title : null}));
