// Net classes that describe the routing task: STAGE_INTERFACE_IMPEDANCE_RISETIME, see docs/net-classes.md
export const STAGES = [
  { id: 'PWR', name: 'Power' }, { id: 'HSML', name: 'High speed, multi lane' }, { id: 'HSDIFF', name: 'High speed, differential' }, { id: 'DIFF', name: 'Differential' }, { id: 'SE', name: 'Single ended' }];
const N = s => +s.replace('p', '.'), UNIT = { K: 1e3, M: 1e6, G: 1e9 }, T = { ps: 1e-12, ns: 1e-9, us: 1e-6 };
export function parseClass(name) {
  const p = name.split('_'), head = p[0].toUpperCase(), st = { PWR: 'PWR', GND: 'PWR', HSML: 'HSML', HSDIFF: 'HSDIFF', HSDP: 'HSDIFF', DIFF: 'DIFF', SE: 'SE' }[head];
  if (!st) { let m; if (/^(power|pwr|supply|supplies)\b/i.test(name)) return { name, stage: 'PWR', ground: false, label: '', z: 0, tr: 0, rate: 0, amps: 0 }; if (m = name.match(/^(\d+)\s*(ohm|r|Ω)s?$/i)) return { name, stage: +m[1] > 65 ? 'HSDIFF' : 'SE', ground: false, label: '', z: +m[1], tr: 5e-10, rate: 0, amps: 0 }; return null; } const o = { name, stage: st, ground: head === 'GND' || p[1] === 'GND', label: '', z: 0, tr: 0, rate: 0, amps: 0 }, rest = [];
  for (const t of p.slice(1)) { let m; if (m = t.match(/^(\d+(?:p\d+)?)([RDS])$/)) o.z = N(m[1]); else if (m = t.match(/^(\d+(?:p\d+)?)(ps|ns|us)$/i)) o.tr = N(m[1]) * T[m[2].toLowerCase()]; else if (m = t.match(/^(\d+(?:p\d+)?)A$/)) o.amps = N(m[1]); else if (m = t.match(/^(\d+)A(\d+)$/)) o.amps = +(m[1] + '.' + m[2]); else if (m = t.match(/^(\d+(?:p\d+)?)([KMG])$/)) o.rate = N(m[1]) * UNIT[m[2]]; else rest.push(t); }
  o.label = rest.join('_'); if (!o.tr && o.rate) o.tr = 0.2 / o.rate; return o;
}
const merge = L => { // a net can carry the classes of several blocks
  if (L.length < 2) return L[0]; const ord = c => STAGES.findIndex(s => s.id === c.stage), a = L.slice().sort((x, y) => ord(x) - ord(y) || (x.tr || 1) - (y.tr || 1)), o = { ...a[0], name: L.map(c => c.name).join(',') };
  o.amps = L.reduce((s, c) => s + c.amps, 0); o.ground = L.some(c => c.ground); o.tr = Math.min(...L.map(c => c.tr || 1)); if (o.tr === 1) o.tr = 0; o.z = o.z || (L.find(c => c.z) || { z: 0 }).z; return o; };

// The partner of a differential net. `names` is a Set of all net names.
const PAIR = [['_P', '_N'], ['+', '-'], ['_DP', '_DM'], ['DP', 'DM'], ['D+', 'D-'], ['CANH', 'CANL'], ['_H', '_L'], ['TXP', 'TXN'], ['RXP', 'RXN'], ['_A', '_B'], ['A', 'B'], ['P', 'N']];
// The same rules as Chinmay_LIB/tools/netclasses.py: [pattern, partner, 1 for the positive half]. PAIR is for other boards' names.
const RULE = [[/^(.*)\+$/, '$1-', 1], [/^(.*)-$/, '$1+', -1], [/^(.*[_\d])P(_[A-Z]+)?$/, '$1N$2', 1], [/^(.*[_\d])N(_[A-Z]+)?$/, '$1P$2', -1], [/^(.*[DR])P(_[A-Z]+|\d+)?$/, '$1M$2|$1N$2', 1], [/^(.*[DRT])M(_[A-Z]+|\d+)?$/, '$1P$2', -1], [/^(.*[RT]X)P(\d*)$/, '$1N$2|$1M$2', 1], [/^(.*[RT]X)[NM](\d*)$/, '$1P$2', -1], [/^(.*[RT]D)N$/, '$1P', -1],
  [/^(.*(?:CAN|BUS_|TXR_))H(_[A-Z]+)?$/, '$1L$2', 1], [/^(.*(?:CAN|BUS_|TXR_))L(_[A-Z]+)?$/, '$1H$2', -1], [/^(.*SR)P$/, '$1N', 1], [/^(.*SR)N$/, '$1P', -1], [/^(.*_K)P$/, '$1N', 1], [/^(.*_K)N$/, '$1P', -1], [/^(.*_AC)0$/, '$11', 1], [/^(.*_AC)1$/, '$10', -1],
  [/^((?:.*[_/])?)A(_X)?$/, '$1B$2', 1], [/^((?:.*[_/])?)B(_X)?$/, '$1A$2', -1], [/^((?:.*[_/])?)Y(_X)?$/, '$1Z$2', 1], [/^((?:.*[_/])?)Z(_X)?$/, '$1Y$2', -1]];
export function pairOf(name, names) { for (const [re, to, sign] of RULE) { const m = name.match(re); if (m) for (const t of to.split('|')) { const other = t.replace(/\$([12])/g, (_, k) => m[k] || ''); if (names.has(other)) return { other, positive: sign > 0 }; } } return byName(name, names); }
function byName(name, names) { for (const [p, n] of PAIR) for (const [a, b, s] of [[p, n, 1], [n, p, -1]]) { let i = -1; while ((i = name.indexOf(a, i + 1)) >= 0) { const end = i + a.length, next = name[end]; if (next !== undefined && !/[_.\d/)]/.test(next)) continue; const q = name.slice(0, i) + b + name.slice(end); if (names.has(q)) return { other: q, positive: s > 0 }; } } return null; }

export function readProject(json) { // the net class part of a .kicad_pro
  const d = typeof json === 'string' ? JSON.parse(json) : json, s = d.net_settings || {}, r = ((d.board || {}).design_settings || {}).rules || {}, prof = {};
  const find = o => { if (Array.isArray(o)) o.forEach(find); else if (o && typeof o === 'object') { if (o.profile_name && 'target_impedance' in o) prof[o.profile_name] = +o.target_impedance; Object.values(o).forEach(find); } }; find(d);
  const classes = {}; for (const c of s.classes || []) classes[c.name] = { ...c, z: prof[c.tuning_profile] || prof[c.name] || 0 };
  return { classes, assign: s.netclass_assignments || {}, patterns: s.netclass_patterns || [], rules: r };
}
const glob = p => new RegExp('^' + p.replace(/[.+^${}()|\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.') + '$');

const either = p => { let re = null; if (/[\\[(|]|\.\*/.test(p)) try { re = new RegExp('^(?:' + p + ')$'); } catch { } const g = glob(p); return { test: s => g.test(s) || !!re && re.test(s) }; }; // KiCad takes both wildcards and regular expressions

// Decides stage, impedance, rise time and current for every net. `over` = {net name or pattern: class name} wins over the project.
export function classify(nets, project, over = {}) {
  const P = project || { classes: {}, assign: {}, patterns: [] }, names = new Set(nets.map(n => n.name)), pats = P.patterns.map(p => [either(p.pattern), p.netclass]), ov = Object.entries(over).map(([k, v]) => [glob(k), v]), out = [];
  for (const n of nets) {
    const a = P.assign[n.name]; let own = a ? [].concat(a).flatMap(s => s.split(',')) : []; for (const [re, c] of pats) if (re.test(n.name)) own.push(...c.split(',')); own = [...new Set(own)]; let cl = own; for (const [re, c] of ov) if (re.test(n.name)) cl = [c];
    const kc = cl.map(c => P.classes[c]).filter(Boolean), pc = cl.map(parseClass).filter(Boolean).map(c => ({ ...c, z: (P.classes[c.name] || {}).z || c.z })), c = pc.length ? merge(pc) : { name: cl.join(',') || 'Default', stage: 'SE', ground: false, label: '', z: 0, tr: 0, rate: 0, amps: 0, plain: true };
    c.kicad = kc.sort((a, b) => (a.priority ?? 1e9) - (b.priority ?? 1e9))[0] || P.classes.Default || null; c.space = Math.max(0, ...[...cl, ...own].map(q => P.classes[q]?.clearance || 0)); c.net = n.id; c.pair = 0; // KiCad checks the spacing of the project's own class, also when `over` names another one
    if (c.stage === 'HSML' || c.stage === 'HSDIFF' || c.stage === 'DIFF') { const q = pairOf(n.name, names); if (q) { c.pair = nets.find(m => m.name === q.other).id; c.positive = q.positive; } }
    if (/(^|\/)(P|A|D|S|C)?GND(A|D|PWR|S)?$|^(\/)?(VSS|0V)$/i.test(n.name)) c.ground = true, c.stage = 'PWR'; out.push(c);
  }
  for (const c of out) if (c.pair) { const d = out[c.pair - 1]; if (d.pair !== c.net || d.stage !== c.stage) c.pair = 0; } for (const c of out) if (c.pair && !out[c.pair - 1].pair) c.pair = 0;
  return out;
}
export const fast = c => c.stage === 'HSML' || c.stage === 'HSDIFF' || c.tr > 0 && c.tr <= 1e-9;
