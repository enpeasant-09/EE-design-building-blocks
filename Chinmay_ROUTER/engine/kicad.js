// Reads and writes .kicad_pcb files (KiCad 6 to 10). Only tracks, vias and moved footprints are changed on save;
// every other byte of the board is kept as it was.

export function parse(s) {
  // Nodes are arrays of strings and nodes, with .a and .b = start and end offset in the text.
  let i = 0; const n = s.length;
  function node() {
    const o = []; o.a = i++;
    for (;;) {
      while (i < n && s.charCodeAt(i) <= 32) i++;
      if (i >= n) throw Error('The file ends in the middle of a KiCad expression');
      const c = s[i];
      if (c === '(') o.push(node());
      else if (c === ')') { o.b = ++i; return o; }
      else if (c === '"') {
        let r = '', j = ++i;
        while (i < n && s[i] !== '"') { if (s[i] === '\\') { r += s.slice(j, i) + (s[i + 1] === 'n' ? '\n' : s[i + 1]); i += 2; j = i; } else i++; }
        o.push(r + s.slice(j, i)); i++;
      } else { const j = i; while (i < n && s.charCodeAt(i) > 32 && s[i] !== '(' && s[i] !== ')') i++; o.push(s.slice(j, i)); }
    }
  }
  while (i < n && s[i] !== '(') i++;
  if (i >= n) throw Error('This is not a KiCad file');
  return node();
}
const kid = (o, k) => o.find(e => Array.isArray(e) && e[0] === k);
const kids = (o, k) => o.filter(e => Array.isArray(e) && e[0] === k);
const num = (o, k, d) => { const e = kid(o, k); return e ? +e[1] : d; };
const xy = (o, k) => { const e = kid(o, k); return e ? [+e[1], +e[2]] : null; };
const rot = (x, y, a) => { const r = a * Math.PI / 180, c = Math.cos(r), s = Math.sin(r); return [x * c + y * s, -x * s + y * c]; };

function arcPts(a, m, b) {
  const d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]));
  if (Math.abs(d) < 1e-9) return [a, b];
  const q = p => p[0] * p[0] + p[1] * p[1];
  const cx = (q(a) * (m[1] - b[1]) + q(m) * (b[1] - a[1]) + q(b) * (a[1] - m[1])) / d, cy = (q(a) * (b[0] - m[0]) + q(m) * (a[0] - b[0]) + q(b) * (m[0] - a[0])) / d;
  const r = Math.hypot(a[0] - cx, a[1] - cy), t = p => Math.atan2(p[1] - cy, p[0] - cx), T = 2 * Math.PI, w = v => ((v % T) + T) % T;
  let sweep = w(t(b) - t(a)); if (w(t(m) - t(a)) > sweep) sweep -= T;
  const k = Math.max(4, Math.ceil(Math.abs(sweep) * 8)), o = [];
  for (let i = 0; i <= k; i++) o.push([cx + r * Math.cos(t(a) + sweep * i / k), cy + r * Math.sin(t(a) + sweep * i / k)]);
  return o;
}
const ptsOf = o => { const r = []; for (const e of kid(o, 'pts') || []) if (Array.isArray(e)) { if (e[0] === 'xy') r.push([+e[1], +e[2]]); else if (e[0] === 'arc') r.push(...arcPts(xy(e, 'start'), xy(e, 'mid'), xy(e, 'end'))); } return r; };

// A shape is a list of {p: points, r: radius}: a point, line or polygon grown by r.
function padShape(pad, w, h, type) {
  const box = (a, b, r) => ({ p: [[-a, -b], [a, -b], [a, b], [-a, b]], r });
  if (type === 'circle') return [{ p: [[0, 0]], r: w / 2 }];
  if (type === 'oval') { const r = Math.min(w, h) / 2, a = w / 2 - r, b = h / 2 - r; return [{ p: a || b ? [[-a, -b], [a, b]] : [[0, 0]], r }]; }
  if (type === 'roundrect') { const r = Math.min(w, h) * num(pad, 'roundrect_rratio', 0.25); const a = w / 2 - r, b = h / 2 - r; return a < 1e-6 && b < 1e-6 ? [{ p: [[0, 0]], r }] : a < 1e-6 ? [{ p: [[0, -b], [0, b]], r }] : b < 1e-6 ? [{ p: [[-a, 0], [a, 0]], r }] : [box(a, b, r)]; }
  if (type === 'trapezoid') { const d = kid(pad, 'rect_delta'), dy = d ? +d[1] / 2 : 0, dx = d ? +d[2] / 2 : 0, a = w / 2, b = h / 2; return [{ p: [[-a - dx, b + dy], [a + dx, b - dy], [a - dx, -b + dy], [-a + dx, -b - dy]], r: 0 }]; }
  if (type === 'custom') {
    const opt = kid(pad, 'options'), anc = opt && (kid(opt, 'anchor') || [])[1], out = anc === 'rect' ? [box(w / 2, h / 2, 0)] : [{ p: [[0, 0]], r: Math.min(w, h) / 2 }];
    for (const g of (kid(pad, 'primitives') || []).slice(1)) {
      const lw = num(g, 'width', 0) / 2;
      if (g[0] === 'gr_poly') out.push({ p: ptsOf(g), r: lw });
      else if (g[0] === 'gr_line') out.push({ p: [xy(g, 'start'), xy(g, 'end')], r: lw });
      else if (g[0] === 'gr_circle') { const c = xy(g, 'center'), e = xy(g, 'end'); out.push({ p: [c], r: Math.hypot(c[0] - e[0], c[1] - e[1]) + lw }); }
      else if (g[0] === 'gr_rect') { const a = xy(g, 'start'), b = xy(g, 'end'); out.push({ p: [a, [b[0], a[1]], b, [a[0], b[1]]], r: lw }); }
      else if (g[0] === 'gr_arc') { const q = arcPts(xy(g, 'start'), xy(g, 'mid'), xy(g, 'end')); for (let i = 1; i < q.length; i++) out.push({ p: [q[i - 1], q[i]], r: lw }); }
    }
    return out;
  }
  return [box(w / 2, h / 2, 0)];
}

export function readBoard(text, name = 'board') {
  const root = parse(text);
  if (root[0] !== 'kicad_pcb') throw Error('Choose a .kicad_pcb file. This one is a ' + root[0] + ' file.');
  const layers = kid(root, 'layers').filter(e => Array.isArray(e) && /\.Cu$/.test(e[1])).map(e => e[1]);
  layers.sort((a, b) => { const k = s => s === 'F.Cu' ? -1 : s === 'B.Cu' ? 999 : +s.match(/\d+/); return k(a) - k(b); });
  const L = layers.length, all = (1 << L) - 1, numbered = {}, numOf = {};
  for (const e of kids(root, 'net')) if (e.length > 2) { numbered[e[1]] = e[2]; numOf[e[2]] = e[1]; }
  const byNumber = Object.keys(numbered).length > 0;
  const nets = [], id = {};
  const netId = e => { if (!e) return 0; let s = e.length > 2 ? e[2] : e[1]; if (e.length === 2 && byNumber && s in numbered) s = numbered[s]; if (!s) return 0; if (!(s in id)) { id[s] = nets.length + 1; nets.push({ id: nets.length + 1, name: s }); } return id[s]; };
  const maskOf = names => { let m = 0; for (const n of names) if (n === '*.Cu' || n === 'F&B.Cu') m |= n === '*.Cu' ? all : 1 | 1 << (L - 1); else { const k = layers.indexOf(n); if (k >= 0) m |= 1 << k; } return m; };
  const th = kid(root, 'general'), B = { name, text, layers, L, nets, byNumber, numOf, parts: [], pads: [], tracks: [], vias: [], zones: [], keepouts: [], edges: [], thickness: th ? num(th, 'thickness', 1.6) : 1.6, cut: [] };
  B.art = []; // copper without a net: text and drawings on copper layers
  const text2 = (o, s, at) => { const m = maskOf([(kid(o, 'layer') || [])[1]]), ef = kid(o, 'effects'), fo = ef && kid(ef, 'font'), sz = fo && kid(fo, 'size'), t = kid(o, 'at'); if (!m || !s || !sz || !t || /\(hide yes\)/.test(text.slice(o.a, o.b))) return; const h = +sz[1], w = +sz[2], th = num(fo, 'thickness', 0.15), ju = (kid(ef, 'justify') || []).slice(1), rows = String(s).split('\n'), mir = ju.includes('mirror') ? -1 : 1, W = Math.max(...rows.map(r => r.length)) * w * 1.16 + th, H = h * (1 + (rows.length - 1) * 1.62) * 1.36 + th, x0 = ju.includes('left') ? 0 : ju.includes('right') ? -W : -W / 2, y0 = ju.includes('top') ? 0 : ju.includes('bottom') ? -H : -H / 2, a = +(t[3] || 0) ; const p = [[x0, y0], [x0 + W, y0], [x0 + W, y0 + H], [x0, y0 + H]].map(q => { const v = rot(q[0] * mir, q[1], a), c = at ? rot(+t[1], +t[2], at.a) : [+t[1], +t[2]]; return [v[0] + c[0], v[1] + c[1]]; }); B.art.push({ mask: m, p, r: 0, part: at ? at.i : -1 }); };
  const draw = (o, at) => { const m = maskOf([(kid(o, 'layer') || [])[1]].concat((kid(o, 'layers') || []).slice(1))); if (!m) return; const st = kid(o, 'stroke'), r = (st ? num(st, 'width', 0) : num(o, 'width', 0)) / 2, t = o[0].slice(3), P = p => at ? rot(p[0], p[1], at.a) : p, add = (p, q = r) => B.art.push({ mask: m, p: p.map(P), r: q, part: at ? at.i : -1, net: netId(kid(o, 'net')) }); if (t === 'line') add([xy(o, 'start'), xy(o, 'end')]); else if (t === 'arc' && kid(o, 'mid')) { const q = arcPts(xy(o, 'start'), xy(o, 'mid'), xy(o, 'end')); for (let i = 1; i < q.length; i++) add([q[i - 1], q[i]]); } else if (t === 'rect') { const a = xy(o, 'start'), b = xy(o, 'end'); add([a, [b[0], a[1]], b, [a[0], b[1]]]); } else if (t === 'poly') add(ptsOf(o)); else if (t === 'circle') { const c = xy(o, 'center'), e = xy(o, 'end'); add([c], r + Math.hypot(c[0] - e[0], c[1] - e[1])); } };
  const zone = (z, f) => {
    if (/\(teardrop\b/.test(text.slice(z.a, Math.min(z.b, z.a + 400)))) { B.cut.push([z.a, z.b, 'track']); return; } // KiCad makes teardrops again from the tracks
    const lay = kid(z, 'layers') || kid(z, 'layer') || [], mask = maskOf(lay.slice(1)), ko = kid(z, 'keepout'), polys = kids(z, 'polygon').map(ptsOf), no = k => ko && (kid(ko, k) || [])[1] === 'not_allowed';
    const cp = kid(z, 'connect_pads'), fill = kid(z, 'fill');
    for (const p of polys) if (p.length > 2) {
      if (ko) B.keepouts.push({ mask, p, tracks: no('tracks'), vias: no('vias'), pour: no('copperpour') });
      else B.zones.push({ net: netId(kid(z, 'net_name') ? ['net', kid(z, 'net_name')[1]] : kid(z, 'net')), mask, p, clr: cp ? num(cp, 'clearance', 0.2) : 0.2, min: num(z, 'min_thickness', 0.25), pri: num(z, 'priority', 0), gap: fill ? num(fill, 'thermal_gap', 0.25) : 0.25, solid: !!(cp && cp[1] === 'yes'), join: cp && cp[1] === 'no' ? 0 : cp && cp[1] === 'yes' ? 2 : cp && cp[1] === 'thru_hole_only' ? 3 : 1, spoke: fill ? num(fill, 'thermal_bridge_width', 0.25) : 0.25 });
    }
    for (const q of kids(z, 'filled_polygon')) B.cut.push([q.a, q.b, 'fill']);
  };
  const edge = (g, at) => {
    const t = g[0].replace(/^(gr|fp)_/, ''), P = p => { if (!at) return p; const q = rot(p[0], p[1], at[2]); return [q[0] + at[0], q[1] + at[1]]; }; let q;
    if (t === 'line') q = [xy(g, 'start'), xy(g, 'end')]; else if (t === 'arc' && kid(g, 'mid')) q = arcPts(xy(g, 'start'), xy(g, 'mid'), xy(g, 'end'));
    else if (t === 'rect') { const a = xy(g, 'start'), b = xy(g, 'end'); q = [a, [b[0], a[1]], b, [a[0], b[1]], a]; }
    else if (t === 'poly') { q = ptsOf(g); q.push(q[0]); }
    else if (t === 'circle') { const c = xy(g, 'center'), e = xy(g, 'end'), r = Math.hypot(c[0] - e[0], c[1] - e[1]); q = []; for (let i = 0; i <= 48; i++) q.push([c[0] + r * Math.cos(i * Math.PI / 24), c[1] + r * Math.sin(i * Math.PI / 24)]); }
    if (q) { q = q.map(P); for (let i = 1; i < q.length; i++) B.edges.push([q[i - 1], q[i]]); }
  };
  const su = kid(root, 'setup'), stk = su && kid(su, 'stackup'); if (stk) { B.stack = kids(stk, 'layer').map(e => ({ name: e[1], type: (kid(e, 'type') || [])[1], t: num(e, 'thickness', 0), er: num(e, 'epsilon_r', 0) })).filter(e => /\.Cu$/.test(e.name) || /dielectric/.test(e.name) || e.er > 1 && !/Mask|Silk|Paste/.test(e.name)); }
  for (const o of root) if (Array.isArray(o)) {
    if (o[0] === 'footprint' || o[0] === 'module') {
      const at = kid(o, 'at') || ['at', 0, 0, 0], fx = +at[1], fy = +at[2], fa = +(at[3] || 0), ref = (kids(o, 'property').find(p => p[1] === 'Reference') || kids(o, 'fp_text').find(p => p[1] === 'reference') || [])[2] || '?', val = (kids(o, 'property').find(p => p[1] === 'Value') || [])[2] || '';
      const part = { ref, val, x: fx, y: fy, a: fa, at: [at.a, at.b], side: (kid(o, 'layer') || [])[1] === 'B.Cu' ? L - 1 : 0, pads: [], outline: [], locked: /\blocked\b/.test(text.slice(o.a, o.a + 200).replace(/"[^"]*"/g, '')) };
      for (const g of o) if (Array.isArray(g)) {
        if (g[0] === 'pad') {
          const pa = kid(g, 'at'), [dx, dy] = rot(+pa[1], +pa[2], fa), sz = kid(g, 'size'), ang = +(pa[3] || 0), dr = kid(g, 'drill'), off = dr && xy(dr, 'offset') || [0, 0], type = g[2], hole = dr ? Math.max(...dr.slice(1).filter(v => !Array.isArray(v) && v !== 'oval').map(Number), 0) : 0;
          const sh = padShape(g, +sz[1], +sz[2], g[3]).map(s => ({ r: s.r, p: s.p.map(q => { const v = rot(q[0] + off[0], q[1] + off[1], ang); return [v[0] + dx, v[1] + dy]; }) }));
          const mask = type === 'np_thru_hole' ? all : maskOf((kid(g, 'layers') || []).slice(1));
          if (!mask) continue; // paste or mask apertures only
          part.pads.push(B.pads.length);
          B.pads.push({ i: B.pads.length, part: B.parts.length, num: g[1], net: type === 'np_thru_hole' ? 0 : netId(kid(g, 'net')), th: type === 'thru_hole', np: type === 'np_thru_hole', mask, dx, dy, a: ang, join: num(g, 'zone_connect', num(o, 'zone_connect', -1)), tgap: num(g, 'thermal_gap', 0), clr: num(g, 'clearance', num(o, 'clearance', 0)), hole, w: +sz[1], h: +sz[2], sh });
        } else if (/^fp_(line|rect|poly|circle|arc)$/.test(g[0])) {
          const lay = (kid(g, 'layer') || [])[1];
          if (lay === 'Edge.Cuts') edge(g, [fx, fy, fa]);
          else if (/\.Cu$/.test(lay || '')) draw(g, { a: fa, i: B.parts.length }); else if (/CrtYd$/.test(lay || '')) { const t = g[0].slice(3); let q = t === 'line' ? [xy(g, 'start'), xy(g, 'end')] : t === 'poly' ? ptsOf(g) : null; if (t === 'rect') { const a = xy(g, 'start'), b = xy(g, 'end'); q = [a, [b[0], a[1]], b, [a[0], b[1]], a]; } if (t === 'circle') { const c = xy(g, 'center'), e = xy(g, 'end'), r = Math.hypot(c[0] - e[0], c[1] - e[1]); q = []; for (let i = 0; i <= 24; i++) q.push([c[0] + r * Math.cos(i * Math.PI / 12), c[1] + r * Math.sin(i * Math.PI / 12)]); } if (q) part.outline.push(q.map(p => rot(p[0], p[1], fa))); }
        } else if (g[0] === 'zone') zone(g); else if (g[0] === 'fp_text') text2(g, g[2], { a: fa, i: B.parts.length });
      }
      B.parts.push(part);
    } else if (/^gr_(line|rect|poly|circle|arc)$/.test(o[0])) { if ((kid(o, 'layer') || [])[1] === 'Edge.Cuts') edge(o); else draw(o); }
    else if (o[0] === 'gr_text') text2(o, o[1]);
    else if (o[0] === 'segment' || o[0] === 'arc') {
      const q = o[0] === 'arc' ? arcPts(xy(o, 'start'), xy(o, 'mid'), xy(o, 'end')) : [xy(o, 'start'), xy(o, 'end')], l = layers.indexOf((kid(o, 'layer') || [])[1]), w = num(o, 'width', 0.2), n = netId(kid(o, 'net'));
      for (let i = 1; i < q.length; i++) B.tracks.push({ net: n, l, w, a: q[i - 1], b: q[i] }); B.cut.push([o.a, o.b, 'track']);
    } else if (o[0] === 'via') { B.vias.push({ net: netId(kid(o, 'net')), x: +kid(o, 'at')[1], y: +kid(o, 'at')[2], d: num(o, 'size', 0.6), h: num(o, 'drill', 0.3) }); B.cut.push([o.a, o.b, 'track']); }
    else if (o[0] === 'zone') zone(o);
  }
  if (!B.edges.length) { // a design block has no outline: use the copper and courtyards, plus 1 mm
    let a = 1e9, b = 1e9, c = -1e9, d = -1e9; const u = (x, y) => { a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y); };
    for (const p of B.parts) for (const q of p.outline) for (const v of q) u(v[0] + p.x, v[1] + p.y);
    for (const p of B.pads) for (const s of p.sh) for (const v of s.p) u(v[0] + B.parts[p.part].x, v[1] + B.parts[p.part].y);
    for (const z of B.zones) for (const v of z.p) u(v[0], v[1]);
    a -= 1; b -= 1; c += 1; d += 1; const q = [[a, b], [c, b], [c, d], [a, d], [a, b]]; for (let i = 1; i < 5; i++) B.edges.push([q[i - 1], q[i]]); B.noOutline = true;
  }
  return B;
}

const f6 = v => String(+v.toFixed(6));
let seed = 1; const uuid = () => { let s = ''; for (let i = 0; i < 32; i++) { seed = (seed * 1103515245 + 12345) & 0x7fffffff; s += ((seed >> 12) & 15).toString(16); } return s.slice(0, 8) + '-' + s.slice(8, 12) + '-4' + s.slice(13, 16) + '-8' + s.slice(17, 20) + '-' + s.slice(20); };

// tracks and vias replace all copper tracks and vias of the board. Zone fills are removed: press B in KiCad to refill.
export function writeBoard(B, tracks, vias) {
  const edits = B.cut.map(c => [c[0], c[1], '']);
  for (const p of B.parts) if (p.moved) edits.push([p.at[0], p.at[1], `(at ${f6(p.x)} ${f6(p.y)}${p.a ? ' ' + f6(p.a) : ''})`]);
  edits.sort((a, b) => a[0] - b[0]);
  let out = '', i = 0; for (const [a, b, t] of edits) { let e = a; if (!t) while (e > i && /[ \t]/.test(B.text[e - 1])) e--; out += B.text.slice(i, e) + t; i = b; if (!t && B.text[i] === '\r') i++; if (!t && B.text[i] === '\n') i++; }
  out += B.text.slice(i);
  const net = n => { const s = B.nets[n - 1].name; return B.byNumber ? `(net ${B.numOf[s] || 0})` : `(net ${JSON.stringify(s)})`; };
  let add = '';
  for (const t of tracks) add += `\t(segment (start ${f6(t.a[0])} ${f6(t.a[1])}) (end ${f6(t.b[0])} ${f6(t.b[1])}) (width ${f6(t.w)}) (layer "${B.layers[t.l]}") ${net(t.net)} (uuid "${uuid()}"))\n`;
  for (const v of vias) add += `\t(via (at ${f6(v.x)} ${f6(v.y)}) (size ${f6(v.d)}) (drill ${f6(v.h)}) (layers "F.Cu" "B.Cu") ${net(v.net)} (uuid "${uuid()}"))\n`;
  const e = out.lastIndexOf(')'); return out.slice(0, e) + add + out.slice(e);
}
