'use strict';
const $ = s => document.querySelector(s);
let setup, form, count = 0;

// h('div', {class: 'x', onclick: f}, child, ...): text always goes in as text, never as HTML
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'value' || k === 'checked' || k === 'disabled' || k === 'selected') el[k] = v;
    else if (v !== undefined && v !== null && v !== false) el.setAttribute(k, v);
  }
  el.append(...kids.flat().filter(k => k !== null && k !== undefined && k !== false));
  return el;
}

const blank = () => ({
  form_version: 1,
  project: { name: 'my-board', title: 'My board', revision: 'A', company: '', date: '' },
  environment: { ambient_max_c: 60 },
  power: { input: { type: 'dc', vmin: 11, vnom: 12, vmax: 13, reverse_protection: true }, rails: [{ voltage: 3.3, extra_load_ma: 100 }], optimise_for: 'balanced', margin_pct: 25 },
  functions: setup.functions.processor.blocks.some(b => b.here) ? [{ id: 'processor', count: 1, where: {} }] : [],
  preferences: { avoid: [], prefer: [] }, extra_blocks: [],
});

function complete(f) {
  const b = blank(), o = v => (v && typeof v === 'object' && !Array.isArray(v) ? v : {}), l = v => (Array.isArray(v) ? v : []);
  f = o(f);
  const p = o(f.power);
  return {
    ...f, form_version: f.form_version ?? 1, project: { ...b.project, ...o(f.project) }, environment: { ...b.environment, ...o(f.environment) },
    power: { ...p, input: { type: 'dc', ...o(p.input) }, rails: l(p.rails).map(o), optimise_for: p.optimise_for ?? 'balanced', margin_pct: p.margin_pct ?? 25 },
    functions: l(f.functions).map(o).map(x => ({ ...x, count: x.count ?? 1, where: { ...o(x.where) } })),
    preferences: { avoid: [...l(o(f.preferences).avoid)], prefer: [...l(o(f.preferences).prefer)] },
    extra_blocks: l(f.extra_blocks).map(o).map(x => ({ ...x, connect: { ...o(x.connect) }, load_ma: { ...o(x.load_ma) } })),
  };
}

function changed() {
  try { localStorage.setItem('boardgen', JSON.stringify(form)); } catch { /* private window */ }
  summary();
  const old = $('.result:not(.old)');
  if (old) { old.classList.add('old'); old.prepend(h('p', {}, 'The form changed after this result.')); }
}

function field(label, control, cls = '') {
  control.id ||= 'f' + ++count;
  return h('div', { class: 'field ' + cls }, h('label', { for: control.id, class: 'dim' }, label), control);
}
function input(obj, key, opt = {}) {
  const num = opt.type === 'number';
  return h('input', {
    type: num ? 'number' : 'text', step: num ? 'any' : null, placeholder: opt.placeholder, value: obj[key] ?? '',
    oninput: e => {
      const v = e.target.value;
      if (v === '' && num) delete obj[key]; else obj[key] = num ? Number(v) : v;
      changed();
    },
  });
}
function select(obj, key, options, after) {
  const el = h('select', {
    onchange: e => { if (e.target.value === '') delete obj[key]; else obj[key] = e.target.value; changed(); if (after) after(); },
  }, options.map(([v, t]) => h('option', { value: v }, t)));
  el.value = obj[key] ?? '';
  return el;
}
function check(obj, key, label) {
  return h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!obj[key], onchange: e => { if (e.target.checked) obj[key] = true; else delete obj[key]; changed(); } }), label);
}

function projectSection() {
  const p = form.project;
  return h('section', {}, h('h2', {}, 'Project'), h('div', { class: 'fields' },
    field('File name', input(p, 'name'), 'wide'), field('Title', input(p, 'title'), 'wide'), field('Revision', input(p, 'revision')),
    field('Company', input(p, 'company')), field('Date', input(p, 'date', { placeholder: 'optional' })),
    field('Highest ambient, °C', input(form.environment, 'ambient_max_c', { type: 'number' }))));
}

function powerSection() {
  const pw = form.power, i = pw.input, usb = i.type === 'usb_c';
  const type = select(i, 'type', [['dc', 'DC supply or battery'], ['usb_c', 'USB-C, 5 V']], () => {
    if (i.type === 'usb_c') ['vmin', 'vnom', 'vmax', 'reverse_protection'].forEach(k => delete i[k]); else Object.assign(i, { vmin: 11, vnom: 12, vmax: 13 });
    changed(); render();
  });
  const rows = pw.rails.map((r, k) => h('div', { class: 'row' },
    field('Voltage, V', input(r, 'voltage', { type: 'number' })), field('Load outside the blocks, mA', input(r, 'extra_load_ma', { type: 'number' })),
    field('Name', input(r, 'name', { placeholder: 'automatic' })),
    h('button', { type: 'button', 'aria-label': `Remove rail ${k + 1}`, onclick: () => { pw.rails.splice(k, 1); changed(); render(); } }, 'Remove')));
  return h('section', {}, h('h2', {}, 'Power'), h('div', { class: 'fields' },
    field('Input', type, 'wide'),
    !usb && field('Lowest, V', input(i, 'vmin', { type: 'number' })), !usb && field('Nominal, V', input(i, 'vnom', { type: 'number' })),
    !usb && field('Highest, V', input(i, 'vmax', { type: 'number' })), field('Current limit, A', input(i, 'imax_a', { type: 'number', placeholder: usb ? '0.5' : 'no limit' })),
    field('Optimise for', select(pw, 'optimise_for', [['balanced', 'Balance'], ['efficiency', 'Efficiency'], ['parts', 'Fewest parts']])),
    field('Regulator margin, %', input(pw, 'margin_pct', { type: 'number' }))),
  !usb && check(i, 'reverse_protection', 'Reverse polarity protection'),
  h('h3', {}, 'Rails you need. Rails for the chosen blocks are added automatically.'), rows,
  h('button', { type: 'button', onclick: () => { pw.rails.push({ voltage: 5, extra_load_ma: 0 }); changed(); render(); } }, 'Add rail'));
}

function params(f, spec) {
  const out = Object.entries(spec.params).map(([k, q]) => {
    const label = q.label + (q.unit ? ', ' + q.unit : '');
    if (q.type === 'bool') return check(f.where, k, label);
    if (q.type === 'choice') { f.where[k] ??= q.default; return field(label, select(f.where, k, q.choices.map(c => [c, c]))); }
    return field(label, input(f.where, k, { type: 'number', placeholder: 'any' }));
  });
  if (spec.blocks.filter(b => !b.virtual).length > 1) {
    out.push(field('Block', select(f, 'use', [['', 'Automatic'], ...spec.blocks.map(b => [b.name, b.name + (b.here ? '' : ' (not in library)')])]), 'wide'));
  }
  return out;
}

function functionRows(id) {
  const spec = setup.functions[id], mine = form.functions.filter(f => f.id === id), here = spec.blocks.some(b => b.here);
  const line = (f, k) => {
    const n = f ? f.count : 0;
    const set = v => {
      if (!f) form.functions.push({ id, count: v, where: {} });
      else if (v < 1) form.functions.splice(form.functions.indexOf(f), 1);
      else f.count = v;
      changed(); redraw(id);
    };
    const ctl = spec.single
      ? h('input', { type: 'checkbox', checked: n > 0, disabled: !here && !n, 'aria-label': spec.label, onchange: e => set(e.target.checked ? 1 : 0) })
      : h('div', { class: 'step', role: 'group', 'aria-label': spec.label },
        h('button', { type: 'button', 'aria-label': `One less ${spec.label}`, disabled: !n, onclick: () => set(n - 1) }, '−'), h('output', {}, String(n)),
        h('button', { type: 'button', 'aria-label': `One more ${spec.label}`, disabled: !here && !n, onclick: () => set(n + 1) }, '+'));
    const more = f ? params(f, spec) : [];
    return h('div', { class: 'fn' + (n ? ' on' : '') },
      h('div', { class: 'fn-head' }, h('span', { class: 'name' }, spec.label + (k ? ', another kind' : '')), !here && h('small', {}, 'no block in the library'), ctl),
      more.length ? h('div', { class: 'fields' }, more) : null,
      f && more.length && !spec.single && k === mine.length - 1
        ? h('button', { type: 'button', class: 'text', onclick: () => { form.functions.push({ id, count: 1, where: {} }); changed(); redraw(id); } }, 'Add one with other requirements') : null);
  };
  return h('div', { id: 'fn-' + id }, mine.length ? mine.map(line) : line(null, 0));
}
function redraw(id) {
  const label = document.activeElement?.getAttribute('aria-label');
  const el = functionRows(id);
  $('#fn-' + id).replaceWith(el);
  const again = label && [...el.querySelectorAll('[aria-label]')].find(b => b.getAttribute('aria-label') === label && !b.disabled);
  (again || (label && el.querySelector('button:not(:disabled), input:not(:disabled)')))?.focus();
}

function functionSections() {
  return setup.sections.map(s => h('section', {}, h('h2', {}, s), Object.keys(setup.functions).filter(id => setup.functions[id].section === s).map(functionRows)));
}

function advanced() {
  const names = [...new Set(Object.values(setup.functions).flatMap(f => f.blocks.filter(b => b.here && !b.virtual).map(b => b.name)))].sort();
  const pf = form.preferences;
  const add = key => h('select', { onchange: e => { pf[key].push(e.target.value); changed(); render(); } },
    h('option', { value: '' }, 'Choose a block'), names.filter(n => !pf[key].includes(n)).map(n => h('option', { value: n }, n)));
  const tags = key => h('div', { class: 'tags' }, pf[key].map(n => h('button', { type: 'button', 'aria-label': 'Remove ' + n, onclick: () => { pf[key].splice(pf[key].indexOf(n), 1); changed(); render(); } }, n + ' ×')));
  const extras = form.extra_blocks.map((x, k) => {
    const ports = setup.ports[x.block] || { labels: [], supplies: [] };
    return h('div', { class: 'extra' }, h('div', { class: 'fn-head' }, h('b', { class: 'name' }, x.block),
      h('button', { type: 'button', 'aria-label': 'Remove ' + x.block, onclick: () => { form.extra_blocks.splice(k, 1); changed(); render(); } }, 'Remove')),
    h('div', { class: 'fields' }, field('Sheet name', input(x, 'name', { placeholder: x.block }), 'wide'),
      [...new Set([...ports.supplies, ...ports.labels])].map(p => {
        const el = input(x.connect, p, { placeholder: ports.supplies.includes(p) ? 'net, required' : 'net' });
        el.addEventListener('input', () => { if (el.value === '') { delete x.connect[p]; changed(); } });
        return field(p, el);
      }),
      ports.supplies.map(p => field(`Load on ${p}, mA`, input(x.load_ma, p, { type: 'number', placeholder: 'unknown' })))));
  });
  return h('section', {}, h('h2', {}, 'Block preferences'), h('div', { class: 'fields' },
    h('div', { class: 'wide' }, field('Never use', add('avoid')), tags('avoid')), h('div', { class: 'wide' }, field('Prefer', add('prefer')), tags('prefer'))),
  h('h3', {}, 'Place any other block from the library and name its nets yourself. The net MCU:gpio, MCU:int, MCU:pwm or MCU:adc means any free processor pin of that kind.'), extras,
  field('Add a block', h('select', { onchange: e => { form.extra_blocks.push({ block: e.target.value, connect: {}, load_ma: {} }); changed(); render(); } },
    h('option', { value: '' }, 'Choose from all blocks'), Object.keys(setup.ports).sort().map(n => h('option', { value: n }, n)))));
}

function render() {
  const y = window.scrollY;
  $('#form').replaceChildren(projectSection(), powerSection(), ...functionSections(), advanced());
  window.scrollTo(0, y);
  summary();
}

function summary() {
  const i = form.power.input;
  const rows = [['Input', i.type === 'usb_c' ? 'USB-C, 5 V' : `${i.vmin ?? '?'} to ${i.vmax ?? '?'} V`],
    ['Rails', form.power.rails.map(r => `${r.voltage ?? '?'} V`).join(', ') || 'automatic'],
    ...form.functions.map(f => [setup.functions[f.id]?.label ?? f.id, f.count > 1 ? '× ' + f.count : '']),
    ...form.extra_blocks.map(x => [x.block, 'extra block'])];
  $('#summary').replaceChildren(...rows.map(([a, b]) => h('li', {}, h('span', {}, a), h('span', {}, b))));
}

const bullets = (title, list) => (list && list.length ? [h('b', {}, title), h('ul', {}, list.map(t => h('li', {}, t)))] : []);

async function generate(replace) {
  const go = $('#go'), box = $('#result');
  go.disabled = true; go.textContent = $('#claude').checked ? 'Generating and asking Claude' : 'Generating';
  box.replaceChildren();
  try {
    const res = await fetch('api/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ form, replace: !!replace, erc: setup.kicad && $('#erc').checked, claude: $('#claude').checked }) });
    const r = await res.json();
    if (!res.ok) {
      box.replaceChildren(h('div', { class: 'result bad' }, h('h2', {}, r.edited ? 'Your edits are still there' : 'No schematic was made'), h('p', {}, r.error), h('ul', {}, (r.details || []).map(d => h('li', {}, d))),
        r.edited ? h('button', { type: 'button', onclick: () => generate(true) }, 'Back up and replace') : null));
    } else {
      const bad = r.errors.length > 0;
      const errs = r.erc ? r.erc.errors : [];
      box.replaceChildren(h('div', { class: 'result' + (bad ? ' bad' : '') }, h('h2', {}, bad ? 'Do not use this schematic' : 'Schematic ready'),
        h('p', {}, `${r.stats.sheets} sheets, ${r.stats.parts} parts, ${r.stats.connections} connections ${bad ? 'planned' : 'checked'}.`),
        r.erc ? h('p', {}, `KiCad ERC: ${errs.length} errors, ${r.erc.open.length} messages about the inside of library blocks, ${r.erc.warnings} warnings.`) : null,
        h('div', { class: 'actions' }, h('a', { href: `result/${r.id}/report.html`, target: '_blank' }, 'Open report'), h('a', { href: `result/${r.id}/project.zip` }, 'Download zip')),
        h('p', { class: 'path' }, 'Open in KiCad: ', `${r.folder}${r.folder.includes('\\') ? '\\' : '/'}${r.name}.kicad_pro`),
        r.backup ? h('p', { class: 'path dim' }, `Your old files are in ${r.backup}`) : null,
        h('p', {}, '\u00a0'), bullets('Problems', r.errors), bullets('ERC errors', errs.map(e => `${e[2]} ${e[1].replaceAll('_', ' ')}: ${e[3]}`)),
        bullets('Check these choices', r.warnings), bullets('To do before layout', r.actions),
        bullets('Possible optimizations', r.advice.proposals.map(p => `${p.change}. ${p.saves}`)), h('p', { class: 'dim' }, r.advice.about),
        bullets('Inside library blocks: optional inputs left open, or power pins of one part joined (ERC lists them as errors)', r.erc ? r.erc.open.map(e => `${e[2]} ${e[3]}`) : [])));
    }
  } catch {
    box.replaceChildren(h('div', { class: 'result bad' }, h('h2', {}, 'No answer from the tool'), h('p', {}, 'Its window was closed or it stopped. Start it again, then press Generate.')));
  }
  go.disabled = false; go.textContent = 'Generate schematic';
  box.scrollIntoView({ block: 'nearest' });
}

function use(f) { form = complete(f); changed(); render(); $('#result').replaceChildren(); window.scrollTo(0, 0); }

async function start() {
  setup = await (await fetch('api/setup')).json();
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem('boardgen')); } catch { /* start with a new form */ }
  form = complete(saved || blank());
  render();
  $('#folder').textContent = `Projects are saved in ${setup.out}`;
  $('#ercbox').hidden = !setup.kicad;
  $('#claude').checked = setup.claude;
  $('#claude').disabled = !setup.claude;
  $('#claudenote').textContent = setup.claude ? 'Sends the parts, supplies and requirements to Claude, without the project name, title or company. This takes up to a few minutes.'
    : 'Claude Code was not found on this computer, so the optimizations sheet shows only what fixed rules find.';
  $('#examples').append(...Object.keys(setup.examples).map(n => h('option', { value: n }, setup.examples[n].project?.title || n)));
  $('#examples').onchange = e => { if (e.target.value) use(setup.examples[e.target.value]); e.target.value = ''; };
  $('#go').onclick = () => generate(false);
  $('#form').onsubmit = e => e.preventDefault();
  $('#clear').onclick = () => use(blank());
  $('#open').onclick = () => $('#file').click();
  $('#file').onchange = async e => {
    const f = e.target.files[0];
    e.target.value = '';
    if (!f) return;
    try { use(JSON.parse(await f.text())); } catch { $('#result').replaceChildren(h('div', { class: 'result bad' }, h('h2', {}, 'That file is not a form'), h('p', {}, `${f.name} is not valid JSON.`))); }
  };
  $('#save').onclick = () => {
    const a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(form, null, 2) + '\n'], { type: 'application/json' })), download: (form.project.name || 'board') + '.requirements.json' });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
}
start();
