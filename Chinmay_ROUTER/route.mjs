#!/usr/bin/env node
// Command line router: node route.mjs board.kicad_pcb [-o out.kicad_pcb] [options]
import fs from 'node:fs'; import path from 'node:path';
import { readBoard, writeBoard } from './engine/kicad.js'; import { readProject, STAGES } from './engine/netclass.js'; import { Staged } from './engine/stages.js'; import { runStage, check } from './engine/physics.js';
const HELP = `node route.mjs board.kicad_pcb [options]
  -o FILE          write here (default: <board>-routed.kicad_pcb)
  --stage N        stop after stage N (1 power, 2 high speed multi lane, 3 high speed pairs, 4 other pairs, 5 single ended)
  --rip            remove the tracks that are already on the board (default: keep them and route around them)
  --classes FILE   JSON {"net name or pattern": "class name"}, used instead of the classes in the project
  --loads FILE     JSON {"net": {"source": ["J1.1"], "sinks": {"U3.4": 0.5}}} in ampere
  --power FILE     JSON {"U1": 0.8}: heat of parts in watt
  --rules FILE     JSON {"clearance":, "track":, "neck":, "via":, "drill":, "edge":, "step":} in mm
  --ambient T      air temperature in °C (default 25)
  --no-physics     plain geometric routing
  --report FILE    write the checks as JSON`;
const a = process.argv.slice(2), opt = k => { const i = a.indexOf(k); return i < 0 ? null : a.splice(i, 2)[1]; }, flag = k => { const i = a.indexOf(k); return i >= 0 && !!a.splice(i, 1); }, json = f => f ? JSON.parse(fs.readFileSync(f, 'utf8')) : undefined;
const out = opt('-o'), upto = +(opt('--stage') || 5), classes = json(opt('--classes')), loadsIn = json(opt('--loads')), power = json(opt('--power')), rules = json(opt('--rules')), report = opt('--report'), ambient = +(opt('--ambient') || 25), rip = flag('--rip'), physics = !flag('--no-physics'), quiet = flag('-q'), file = a[0];
if (!file || flag('--help')) { console.log(HELP); process.exit(file ? 0 : 2); }
const t0 = Date.now(), B = readBoard(fs.readFileSync(file, 'utf8'), path.basename(file)), pro = file.replace(/\.kicad_pcb$/, '.kicad_pro'), project = fs.existsSync(pro) ? readProject(fs.readFileSync(pro, 'utf8')) : null, R = new Staged(B, { project, classes, rules });
if (!rip) R.adopt(B.tracks, B.vias); else console.log(`Removed ${B.tracks.length} tracks and ${B.vias.length} vias`);
const pin = s => { const i = s.lastIndexOf('.'), p = B.parts.find(q => q.ref === s.slice(0, i)), k = p && p.pads.find(j => B.pads[j].num === s.slice(i + 1)); if (k === undefined) throw Error('No pad ' + s); return k; }, loads = {}; for (const [n, l] of Object.entries(loadsIn || {})) loads[n] = { source: l.source.map(pin), sinks: Object.entries(l.sinks).map(([p, v]) => [pin(p), v]) };
const o = { physics, loads, power, ambient }; console.log(`${B.parts.length} parts, ${B.nets.length} nets, ${B.L} layers, grid ${R.S} mm, clearance ${R.R.clearance} mm${project ? '' : ' (no .kicad_pro: default rules)'}${rip ? '' : `, ${B.tracks.length} tracks and ${B.vias.length} vias kept`}`);
if (!R.cls.some(c => !c.plain && !c.ground)) console.log('No net classes that name a stage: every net is routed as single ended.');
for (let k = 0; k < upto; k++) { const t = Date.now(), n = R.nets.filter(m => m.stage === k && m.pads.length > 1).length; for (const s of runStage(R, k, o)) if (process.env.ROUNDS && !s.net) console.log(k + 1, 'round', s.round, 'left', s.left, ((Date.now() - t0) / 1000).toFixed(0) + 's'); else if (!quiet && process.stderr.isTTY) process.stderr.write(`\r${STAGES[k].name}: ${s.net ? R.net(s.net).name : ''} round ${s.round}, ${s.left} left        `); const f = R.nets.filter(m => m.stage === k && m.fail).length; console.log(`${process.stderr.isTTY ? '\r' : ''}Stage ${k + 1} ${STAGES[k].name}: ${n} nets, ${f} not finished, ${((Date.now() - t) / 1000).toFixed(1)} s`); }
const w = R.output(), dst = out || file.replace(/\.kicad_pcb$/, '-routed.kicad_pcb'); fs.writeFileSync(dst, writeBoard(B, w.tracks, w.vias)); if (path.resolve(dst) !== path.resolve(file) && project && !fs.existsSync(dst.replace(/\.kicad_pcb$/, '.kicad_pro'))) fs.copyFileSync(pro, dst.replace(/\.kicad_pcb$/, '.kicad_pro'));
const open = R.open().filter(e => R.net(e.net).stage < upto), c = check(R, o); for (const m of R.reworked || []) console.log(`Moved ${R.net(m.net).name} again in stage ${m.stage + 1} to let another net through`);
console.log(`Open connections: ${open.length}${open.length ? ' (' + [...new Set(open.map(e => R.net(e.net).name))].join(', ') + ')' : ''}`); const bad = c.list.filter(e => e.ok === false), skip = c.list.filter(e => e.ok === null); console.log(`Checks: ${c.list.length - bad.length - skip.length} of ${c.list.length} pass${skip.length ? `, ${skip.length} not checked` : ''}`); for (const e of skip) console.log(`  ${e.name}: ${e.kind} ${e.note}`); for (const e of bad) console.log(`  ${e.name}: ${e.kind} ${e.value.toFixed(2)} ${e.unit}, limit ${(+e.limit).toFixed(2)}${e.note ? ' (' + e.note + ')' : ''}`);
if (report) fs.writeFileSync(report, JSON.stringify({ board: file, seconds: (Date.now() - t0) / 1000, open: open.map(e => ({ net: R.net(e.net).name, from: e.a, to: e.b })), length: R.nets.reduce((s, n) => s + R.length(n), 0), vias: w.vias.length, checks: c.list, hottest: c.heat.max + ambient, watts: c.heat.watts }, null, 1));
console.log(`${w.tracks.length} tracks, ${w.vias.length} vias, ${((Date.now() - t0) / 1000).toFixed(1)} s. Wrote ${dst}. Open it in KiCad, press B to fill the zones and run DRC.`); process.exit(open.length ? 1 : 0);
