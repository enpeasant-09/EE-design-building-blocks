import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { readBoard, writeBoard } from '../engine/kicad.js'; import { parseClass, pairOf, classify } from '../engine/netclass.js'; import { solveSection, widthFor } from '../engine/impedance.js'; import { Staged } from '../engine/stages.js'; import { runStage, check, ipcWidth } from '../engine/physics.js'; import { makeCase } from '../engine/case.js'; import { segDist } from '../engine/router.js'; import { createHost } from '../web/host.js';
import { board, pad, gndZone, track } from './board.mjs';
const near = (a, b, tol, m) => assert.ok(Math.abs(a / b - 1) <= tol, `${m || ''} ${a} is not within ${tol * 100} % of ${b}`);
const run = (B, classes = {}, opt = {}) => { const R = new Staged(B, { classes }); if (opt.keep) R.adopt(B.tracks, B.vias); for (let k = 0; k < 5; k++) for (const s of runStage(R, k, { loads: {}, ...opt })); return R; };
// smallest distance between copper edges of two nets, on the tracks and vias that go into the file
function gap(R) { const o = R.output(), T = o.tracks; let m = 1e9; const n = (a, b) => { let d = 1e9; for (let i = 0; i <= 40; i++) d = Math.min(d, segDist(a.a[0] + (a.b[0] - a.a[0]) * i / 40, a.a[1] + (a.b[1] - a.a[1]) * i / 40, b.a, b.b)); return d - (a.w + b.w) / 2; }; for (const a of T) for (const b of T) if (a.net !== b.net && a.l === b.l) m = Math.min(m, n(a, b)); for (const v of o.vias) { for (const t of T) if (t.net !== v.net) m = Math.min(m, segDist(v.x, v.y, t.a, t.b) - (v.d + t.w) / 2); for (const u of o.vias) if (u.net !== v.net) m = Math.min(m, Math.hypot(u.x - v.x, u.y - v.y) - (u.d + v.d) / 2); } return m; }

test('net class names', () => {
  const c = parseClass('HSDIFF_USB2HS_90D_500ps'); assert.equal(c.stage, 'HSDIFF'); assert.equal(c.z, 90); near(c.tr, 500e-12, 1e-9);
  const p = parseClass('PWR_SW_2p5A'); assert.equal(p.stage, 'PWR'); assert.equal(p.amps, 2.5); assert.equal(parseClass('PWR_GND').ground, true); assert.equal(parseClass('Default'), null);
  const q = parseClass('HSML_PCIE4_85D_15ps'); assert.equal(q.stage, 'HSML'); assert.equal(q.label, 'PCIE4');
  const N = new Set(['/USB_DP', '/USB_DM', '/CANH', '/CANL', '/SCK']); assert.equal(pairOf('/USB_DP', N).other, '/USB_DM'); assert.equal(pairOf('/CANL', N).other, '/CANH'); assert.ok(!pairOf('/SCK', N));
});
test('impedance against published formulas', () => {
  // Hammerstad and Jensen for a thin microstrip: w/h = 1.9, er 4.5
  const u = 1.9, er = 4.5, a = 1 + Math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + Math.log(1 + (u / 18.1) ** 3) / 18.7, b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053, ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b), f = 6 + (2 * Math.PI - 6) * Math.exp(-((30.666 / u) ** 0.7528)), z = 376.73 / (2 * Math.PI) / Math.sqrt(ee) * Math.log(f / u + Math.sqrt(1 + (2 / u) ** 2));
  near(solveSection({ w: 0.38, h: 0.2, t: 0.002, er }).z, z, 0.03, 'microstrip');
  // Cohn's exact result for a stripline of zero thickness: w/b = 0.5, er 4 gives 30 pi / 2 * K(k')/K(k)
  const K = k => { let x = 1, y = Math.sqrt(1 - k * k); for (let i = 0; i < 30; i++) [x, y] = [(x + y) / 2, Math.sqrt(x * y)]; return Math.PI / 2 / x; }, k = Math.tanh(Math.PI * 0.5 / 2), s = 30 * Math.PI / 2 * K(Math.sqrt(1 - k * k)) / K(k); near(solveSection({ w: 0.2, h: 0.2, t: 0.002, er: 4, up: { h: 0.2, er: 4 } }).z, s, 0.03, 'stripline');
  const w = widthFor({ h: 0.2, t: 0.035, er: 4.3 }, 50, 0); near(w.z, 50, 0.02, 'width for 50 ohm');
});
test('current width follows IPC-2221', () => near(ipcWidth(1, 10), 0.30, 0.05));
test('small board: complete, legal and in order', () => {
  const B = readBoard(board([30, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, -3, 'VIN'), pad(2, 0, -1, 'A'), pad(3, 0, 1, 'B'), pad(4, 0, 3, 'GND')] }, { ref: 'U1', x: 24, y: 10, pads: [pad(1, 0, -3, 'B'), pad(2, 0, -1, 'A'), pad(3, 0, 1, 'VIN'), pad(4, 0, 3, 'GND')] }], gndZone(30, 20, 'B.Cu')));
  const order = [], R = new Staged(B, { classes: { VIN: 'PWR_VIN_1A', A: 'SE_CLK_50S_500ps' } }); for (let k = 0; k < 5; k++) for (const s of runStage(R, k, { loads: {} })) if (s.net && !order.includes(s.net)) order.push(s.net);
  assert.equal(R.open().length, 0); assert.ok(gap(R) >= R.R.clearance - 1e-3, 'gap ' + gap(R)); const at = n => order.indexOf(B.nets.find(m => m.name === n).id); assert.ok(at('VIN') < at('A') && at('A') < at('B'), 'power, then the fast net, then the slow one');
  const text = writeBoard(B, R.output().tracks, R.output().vias), B2 = readBoard(text); assert.equal(B2.tracks.length, R.output().tracks.length); assert.equal(writeBoard(B2, [], []).replace(/\s/g, ''), writeBoard(B, [], []).replace(/\s/g, ''), 'only tracks and vias change');
});
test('hand-made tracks stay, are routed around and are checked', () => {
  const wall = [track('H', '15 1.5', '15 18.5', 0.25), track('H', '15 1.5', '18 1.5', 0.25)].join('\n');
  const B = readBoard(board([30, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, 0, 'A'), pad(2, 0, 4, 'H')] }, { ref: 'U1', x: 24, y: 10, pads: [pad(1, 0, 0, 'A'), pad(2, 0, 4, 'H')] }], wall)), R = run(B, {}, { keep: true }), o = R.output();
  assert.equal(R.open().length, 0); assert.equal(o.tracks.filter(t => t.hand).length, 2); for (const t of B.tracks) assert.ok(o.tracks.some(q => q.hand && q.w === t.w && [[q.a, q.b], [q.b, q.a]].some(([a, b]) => Math.hypot(a[0] - t.a[0], a[1] - t.a[1], b[0] - t.b[0], b[1] - t.b[1]) < 1e-6)), 'hand track kept exactly'); assert.ok(o.vias.length >= 2, 'crosses the wall on the other side'); assert.ok(gap(R) >= R.R.clearance - 1e-3);
  const C = readBoard(board([30, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, 0, 'A'), pad(2, 0, 4, 'B')] }, { ref: 'U1', x: 24, y: 10, pads: [pad(1, 0, 0, 'A'), pad(2, 0, 4, 'B')] }], track('A', '5 10', '24 10') + track('B', '8 10.35', '20 10.35'))), Q = run(C, {}, { keep: true }); assert.ok(check(Q, { loads: {} }).list.some(e => e.ok === false && /clearance|gap/i.test(e.kind)), 'a hand track that is too close is reported');
});
test('a slanted hand-made track off the grid keeps its clearance', () => {
  for (const y of [9.41, 9.93, 10.37, 11.12]) { const B = readBoard(board([30, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, 1.4, 'A')] }, { ref: 'U1', x: 24, y: 10, pads: [pad(1, 0, 1.4, 'A')] }], track('H', `8.013 ${y}`, `21.037 ${y + 0.83}`, 0.4))), R = run(B, {}, { keep: true }); assert.equal(R.open().length, 0); assert.ok(gap(R) >= R.R.clearance - 1e-3, `gap ${gap(R)} at ${y}`); }
});
test('fast signals get a ground via at every layer change', () => {
  const wall = track('W', '15 0.6', '15 19.4', 0.25), B = readBoard(board([30, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, 0, 'CLK'), pad(2, 0, 4, 'GND')] }, { ref: 'U1', x: 24, y: 10, pads: [pad(1, 0, 0, 'CLK'), pad(2, 0, 4, 'GND')] }], wall + gndZone(30, 20, 'B.Cu') + gndZone(30, 20, 'F.Cu'))), R = run(B, { CLK: 'SE_CLK_50S_300ps' }, { keep: true }), g = B.nets.find(n => n.name === 'GND').id, V = R.output().vias, clk = V.filter(v => v.net !== g);
  assert.ok(clk.length >= 2); for (const v of clk) assert.ok(V.some(u => u.net === g && Math.hypot(u.x - v.x, u.y - v.y) <= 1.6), 'ground via next to the signal via');
});
test('a pair is routed as a pair with its impedance', () => {
  const B = readBoard(board([50, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, -0.4, 'USB_DP', 0.5, 0.4), pad(2, 0, 0.4, 'USB_DM', 0.5, 0.4), pad(3, 0, 3, 'GND')] }, { ref: 'U1', x: 44, y: 10, pads: [pad(1, 0, -0.4, 'USB_DP', 0.5, 0.4), pad(2, 0, 0.4, 'USB_DM', 0.5, 0.4), pad(3, 0, 3, 'GND')] }], gndZone(50, 20, 'B.Cu'))), R = run(B, { 'USB_D*': 'HSDIFF_USB2HS_90D_500ps' });
  assert.equal(R.open().length, 0); assert.ok(gap(R) >= R.R.clearance - 1e-3, 'gap ' + gap(R)); const L = check(R, { loads: {} }).list.filter(e => /USB/.test(e.name)); const c = L.find(e => /coupled/i.test(e.kind)); assert.ok(c && c.ok, 'coupled length ' + (c && c.value)); const u = R.units(-1).find(q => q.pair); assert.ok(Math.abs(R.length(u.n[0]) - R.length(u.n[1])) < 1);
});
test('voltage drop of a known track', () => {
  const B = readBoard(board([60, 10], [{ ref: 'J1', x: 5, y: 5, pads: [pad(1, 0, 0, 'V', 1, 1)] }, { ref: 'U1', x: 55, y: 5, pads: [pad(1, 0, 0, 'V', 1, 1)] }], track('V', '5 5', '55 5', 1))), R = run(B, { V: 'PWR_V_1A' }, { keep: true, loads: { V: { source: [0], sinks: [[1, 1]] } } }), n = makeCase(R, { loads: { V: { source: [0], sinks: [[1, 1]] } } }).dc.find(d => d.net === 'V');
  near(n.builtin.drop_mV, 1.724e-8 * (1 + 0.00393 * 5) * 0.05 / (1e-3 * 35e-6) * 1e3, 0.06, 'drop');
});
test('page engine: run a stage, stop, undo, save', async () => {
  const got = [], h = createHost(m => got.push(m)), last = k => got.filter(m => m.is === k).pop(), text = fs.readFileSync(new URL('../web/example.kicad_pcb', import.meta.url), 'utf8');
  await h({ do: 'open', name: 'x.kicad_pcb', text, project: null, keep: false, classes: {} }); await h({ do: 'run', from: 0, to: 0 }); assert.ok(last('stageDone')); await h({ do: 'save' }); assert.ok(readBoard(last('file').text).tracks.length > 10); assert.ok(!got.some(m => m.is === 'error'));
});
test('a stop at any moment leaves no short', () => {
  const text = fs.readFileSync(new URL('../web/example.kicad_pcb', import.meta.url), 'utf8');
  for (const stop of [3, 20, 60, 150]) { const R = new Staged(readBoard(text, 'x'), {}); let i = 0; out: for (let k = 0; k < 5; k++) for (const s of runStage(R, k, { loads: {} })) if (++i > stop) { R.settle(); break out; } assert.equal(R.exact().length, 0); for (const n of R.nets) assert.equal(R.conflicts(n, false), 0, n.name); }
});
test('with a plane inside, a pour on the bottom is not a plane', () => {
  const B = readBoard(board([30, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, 0, 'CLK'), pad(2, 0, 4, 'GND')] }, { ref: 'U1', x: 24, y: 10, pads: [pad(1, 0, 0, 'CLK'), pad(2, 0, 4, 'GND')] }], gndZone(30, 20, 'In1.Cu') + gndZone(30, 20, 'B.Cu'), ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'])), R = run(B, { CLK: 'SE_CLK_50S_300ps' }), n = R.nets.find(m => m.name === 'CLK'), g = R.nets.find(m => m.name === 'GND');
  const at = B.layers.indexOf('In1.Cu'); assert.deepEqual(R.planes.map((p, i) => p ? i : -1).filter(i => i >= 0), [at]); assert.equal(g.plane, at + 1); assert.ok(n.zl[B.L - 1] > 20); assert.equal(R.open().length, 0);
});
test('the spacing of a class in the project counts, also when another class is given', () => {
  const nets = ['+3V3', 'in4', 'X'].map((name, i) => ({ id: i + 1, name })), P = { classes: { Default: { clearance: 0.2 }, pwr: { clearance: 0.23 }, io: { clearance: 0.3 } }, assign: {}, patterns: [{ pattern: '+?V?', netclass: 'pwr' }, { pattern: 'in\\d+', netclass: 'io' }], rules: {} };
  assert.deepEqual(classify(nets, P, { '+3V3': 'PWR_3V3_1A' }).map(c => c.space), [0.23, 0.3, 0]);
});
test('fan-out tracks: a pair starts at their ends and stays together', () => {
  const f = (n, x, y, d) => track(n, `${x} ${y}`, `${x + d} ${y}`, 0.15), B = readBoard(board([40, 20], [{ ref: 'U1', x: 6, y: 10, pads: [pad(1, 0, -1.5, 'D_P', 0.3, 0.3), pad(2, 0, 1.5, 'D_N', 0.3, 0.3)] }, { ref: 'U2', x: 34, y: 10, pads: [pad(1, 0, -1.5, 'D_P', 0.3, 0.3), pad(2, 0, 1.5, 'D_N', 0.3, 0.3)] }],
    f('D_P', 6, 8.5, 5) + track('D_P', '11 8.5', '12 9.7', 0.15) + f('D_N', 6, 11.5, 5) + track('D_N', '11 11.5', '12 10.3', 0.15) + f('D_P', 34, 8.5, -5) + track('D_P', '29 8.5', '28 9.7', 0.15) + f('D_N', 34, 11.5, -5) + track('D_N', '29 11.5', '28 10.3', 0.15) + gndZone(40, 20, 'B.Cu'))), R = run(B, { 'D_*': 'HSDIFF_USB2HS_90D_500ps' }, { keep: true }), P = R.nets.find(n => n.name === 'D_P'), N = R.nets.find(n => n.name === 'D_N');
  assert.equal(R.open().length, 0); assert.ok(P.paths.some(p => p.pairOf)); assert.ok(Math.abs(R.length(P) - R.length(N)) < 1); assert.ok(R.length(P) < 32); assert.ok(gap(R) > 0.1);
});
test('groups of vias keep the drill spacing', () => {
  const B = readBoard(board([20, 20], [{ ref: 'J1', x: 5, y: 10, pads: [pad(1, 0, 0, 'A'), pad(2, 0, 4, 'GND')] }]));
  for (const [via, drill] of [[0.45, 0.3], [0.6, 0.3]]) { const R = new Staged(B, { rules: { via, drill } }); for (const v of [1, 2]) { const S = R.viaSpots(v), r = Math.max(...S.map(q => Math.hypot(...q))) + via / 2; for (const a of S) for (const b of S) if (a !== b) assert.ok(Math.hypot(a[0] - b[0], a[1] - b[1]) - drill >= R.R.holeGap - 1e-9); assert.ok(R.vr[v] >= r - 1e-9); } }
});
