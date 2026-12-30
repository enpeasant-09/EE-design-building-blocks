"""Turns a test file into one HTML page: a sheet to print, or to fill in at the bench."""
import html
import json
import os

from .derive import show

HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = [('bare-board', 'Bare board', 'Before any part is fitted. Ask the board house for the report.'),
          ('unpowered', 'Fitted, power off', 'No supply connected. Finish this stage before you apply power.'),
          ('powered', 'First power', 'Current limit low, no load. Read the rails in this order.'),
          ('running', 'Running', 'Firmware loaded, loads connected.')]
SCALE = {'ohm', 'V', 'A', 's', 'Hz', 'W', 'F'}


def _e(x):
    return html.escape(str(x), quote=True)


def limit_text(t):
    l = t.get('limits')
    if not l:
        return _e(t.get('expect') or 'To be filled in')
    unit = l['unit']

    def f(v):
        return show(v, unit) if unit in SCALE else f'{v:g} {unit}'
    lo, hi = l.get('min'), l.get('max')
    out = f'{f(lo)} to {f(hi)}' if lo is not None and hi is not None else f'{f(lo)} or more' if lo is not None else f'{f(hi)} or less' if hi is not None else ''
    if l.get('nom') is not None and l['nom'] not in (lo, hi):
        out += f'<small>nominal {_e(f(l["nom"]))}</small>'
    return out


def _where(t):
    m = t['measure']
    if m.get('across'):
        pairs = [f'{a} to {b}' for a, b in m['across']]
        parts = m.get('parts') or []
        return [f'{p}: {x}' if x not in p else p for p, x in zip(parts, pairs)] if len(parts) == len(pairs) else pairs
    return m.get('nets', [])


def _row(t):
    m, nets = t['measure'], _where(t)
    to = f' to {_e(m["reference"])}' if m.get('reference') and nets else ''
    head = ', '.join(_e(n) for n in nets[:4]) + (f' and {len(nets) - 4} more' if len(nets) > 4 else '') + to
    more = []
    for k, label in (('setup', 'Set-up'),):
        if t.get(k):
            more.append(f'<p><b>{label}:</b> {_e(t[k])}</p>')
    if t.get('steps'):
        more.append('<ol>' + ''.join(f'<li>{_e(s)}</li>' for s in t['steps']) + '</ol>')
    if len(nets) > 4:
        more.append(f'<p><b>All {len(nets)}:</b> {_e(", ".join(nets))}</p>')
    more.append(f'<p><b>Read:</b> {_e(m["quantity"])}{", " + _e(m["instrument"]) if m.get("instrument") else ""}</p>')
    more.append(f'<p><b>Limit from:</b> {_e(t["basis"]["kind"].replace("-", " "))}. {_e(t["basis"]["text"])}</p>')
    if t.get('note'):
        more.append(f'<p><b>Note:</b> {_e(t["note"])}</p>')
    flags = ''.join(f'<p class="hazard">Caution: {_e(t["hazard"])}</p>' if k else '' for k in [t.get('hazard')])
    flags += ''.join(f'<p class="review">Check the limit: {_e(r)}</p>' for r in t.get('review', []))
    numeric = bool(t.get('limits'))
    field = f'<input class="value" inputmode="decimal" aria-label="Reading for {_e(t["title"])}"><span class="unit">{_e(t["limits"]["unit"])}</span>' if numeric else \
        f'<select class="value" aria-label="Result for {_e(t["title"])}"><option value=""></option><option value="pass">Pass</option><option value="fail">Fail</option></select>'
    return f'''<tr id="{_e(t["id"])}" data-stage="{t["state"]}">
<td class="what"><details><summary><strong>{_e(t["title"])}</strong><span class="nets">{head}</span></summary><div class="more">{"".join(more)}<p class="id">{_e(t["id"])}</p></div></details>{flags}</td>
<td class="limit">{limit_text(t)}</td>
<td class="read">{field}{'<span class="gauge" aria-hidden="true"><i></i></span>' if numeric else ''}</td>
<td class="ref"></td>
<td class="result"><output></output></td>
<td class="note"><input class="remark" aria-label="Remark for {_e(t["title"])}"></td></tr>'''


def _groups(tests):
    names = {'impedance': 'Impedance', 'voltage': 'Voltages', 'functional': 'Function'}
    out = []
    for t in tests:
        g = t.get('block') if t['type'] == 'functional' and t.get('block') else 'Whole board' if t['id'].startswith('sys.') else names[t['type']]
        if not out or out[-1][0] != g:
            out.append((g, []))
        out[-1][1].append(t)
    return out


def render(doc):
    with open(os.path.join(HERE, 'sheet.html'), encoding='utf-8') as f:
        page = f.read()
    blocks = {b['name']: b['block'] for b in doc.get('blocks', [])}
    body, nav = [], []
    number = 0
    for state, title, text in STAGES:
        tests = [t for t in doc['tests'] if t['state'] == state]
        if not tests:
            continue
        number += 1
        nav.append(f'<li><a href="#stage-{state}"><span>{number}. {title}</span><b data-count="{state}">0 / {len(tests)}</b></a></li>')
        rows = []
        for g, items in _groups(tests):
            sub = f' <span>{_e(blocks[g])}</span>' if g in blocks else ''
            rows.append(f'<tbody><tr class="group"><th colspan="5" scope="rowgroup">{_e(g)}{sub}</th></tr>{"".join(_row(t) for t in items)}</tbody>')
        body.append(f'<section id="stage-{state}"><h2>{number}. {title}</h2><p class="lead">{text}</p><table><thead><tr><th>Test</th><th>Limit</th><th>Reading</th><th class="ref">Good board</th><th>Result</th><th>Remark</th></tr></thead>{"".join(rows)}</table></section>')
    front = []
    if doc.get('hazards'):
        front.append('<div class="caution"><h2>Before you start</h2><ul>' + ''.join(f'<li>{_e(h)}</li>' for h in doc['hazards']) + '</ul></div>')
    if doc.get('setup'):
        front.append('<details class="front" open><summary>Set-up</summary><ul>' + ''.join(f'<li>{_e(h)}</li>' for h in doc['setup']) + '</ul></details>')
    points = list(doc.get('open_points', []))
    points += [f'{b["name"]} ({b["block"]}): {r}.' for b in doc.get('blocks', []) for r in b.get('review', []) if not any(r in p for p in points)]
    if points:
        front.append(f'<details class="front"><summary>{len(points)} points to check in this file</summary><ul>' + ''.join(f'<li>{_e(h)}</li>' for h in points) + '</ul></details>')
    status = {'draft': 'Draft: these limits have not been tried on hardware.', 'tried': 'These limits have been used on one board.', 'approved': 'These limits are confirmed.'}[doc['status']]
    data = {'name': doc['name'], 'tests': {t['id']: t.get('limits') and {k: t['limits'][k] for k in ('min', 'max') if k in t['limits']} for t in doc['tests']}}
    fill = {'@TITLE@': _e(doc['name']), '@ABOUT@': _e(doc.get('description', '')), '@STATUS@': _e(status), '@NAV@': ''.join(nav), '@FRONT@': ''.join(front), '@BODY@': ''.join(body),
            '@DATA@': json.dumps(data).replace('<', '\\u003c')}
    for k, v in fill.items():
        page = page.replace(k, v)
    return page
