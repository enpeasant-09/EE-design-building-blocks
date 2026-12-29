"""report.html and plan.json. No date or path goes into them, so that equal inputs give equal files."""
import html
import json
import os

from .optimize import headline

HERE = os.path.dirname(os.path.abspath(__file__))
UNIT = {'volts': 'V', 'amps': 'A'}


def e(v):
    return html.escape(str(v), quote=True)


def table(head, rows, cls=''):
    h = ''.join(f'<th>{e(c)}</th>' for c in head)
    b = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def code(v):
    return f'<code>{e(v)}</code>'


def items(lst):
    out = []
    for t in lst:
        who, sep, rest = t.partition(': ')
        out.append(f'<li><b>{e(who)}</b> {e(rest)}</li>' if sep and ' ' not in who else f'<li>{e(t)}</li>')
    return '<ul>' + ''.join(out) + '</ul>'


def power_tree(plan):
    """Nested list: the input, the regulators under it and the loads on each rail."""
    kids = {}
    for n, r in plan.rails.items():
        kids.setdefault(r['source'], []).append(n)

    def loads(lst):
        return ''.join(f'<li class="load"><span>{e(n)}</span><span class="num">{ma:,.0f} mA</span></li>' for n, ma in lst if ma)

    def rail(n):
        r = plan.rails[n]
        return (f'<li><div class="rail"><b>{e(n)}</b><span>{code(r["block"])}</span><span class="num">{r["load"] * 1000:,.0f} mA</span>'
                f'<span class="num">{r["loss"]:.2f} W lost</span><span class="num">{r["tj"]:.0f} °C junction</span></div>'
                f'<ul>{loads(r["loads"])}{"".join(rail(k) for k in kids.get(n, []))}</ul></li>')
    i = plan.input
    lim = f' of {i["imax_a"]:g} A allowed' if i['imax_a'] else ''
    return (f'<ul class="tree"><li><div class="rail"><b>{e(i["name"])}</b><span>{i["vmin"]:g} to {i["vmax"]:g} V</span>'
            f'<span class="num">{i["amps"]:.2f} A at lowest input{lim}</span></div><ul>{loads(i["direct"])}'
            f'{"".join(rail(n) for n in kids.get(i["name"], []))}</ul></li></ul>')


def want(where):
    return ', '.join(k.replace('_', ' ') if v is True else f'{k.replace("_", " ")} {v:g}' if isinstance(v, (int, float)) else f'{k.replace("_", " ")} {v}'
                     for k, v in where.items())


def report(project, check):
    plan, form = project.plan, project.form
    pr, st = form['project'], check['stats']
    ok = not check['errors']
    blocks = []
    for d in plan.decisions:
        rest = ''.join(f'<li>{code(o["block"])} {e(o["why"])}</li>' for o in d['others'])
        blocks.append((e(d['function']) + (f'<small>{e(want(d["where"]))}</small>' if d['where'] else ''), code(d['chosen']),
                       f'<details><summary>{len(d["others"])} not used</summary><ul>{rest}</ul></details>' if rest else '<span class="dim">only block</span>'))
    status = ('All planned connections were found in the written files.' if ok else f'{len(check["errors"])} problems were found in the written files. Do not use this schematic.')
    body = [f'<header><h1>{e(pr["title"])}</h1><p>{e(pr["name"])}, revision {e(pr["revision"])}</p></header>',
            f'<p class="status {"good" if ok else "bad"}"><b>{"Connection check passed" if ok else "Connection check failed"}</b> {status}</p>',
            '<dl class="stats">' + ''.join(f'<div><dt>{e(k)}</dt><dd>{v}</dd></div>' for k, v in (
                ('Sheets', st['sheets']), ('Parts', st['parts']), ('Nets', st['nets']), ('Planned connections', st['connections']), ('To do', len(project.actions)))) + '</dl>']
    if check['errors']:
        body.append('<section><h2>Problems</h2>' + items(check['errors']) + '</section>')
    if plan.warnings:
        body.append('<section class="warn"><h2>Check these choices</h2>' + items(plan.warnings) + '</section>')
    if project.actions:
        body.append('<section><h2>To do before layout</h2>' + items(project.actions) + '</section>')
    if project.advice:
        a = project.advice
        rows = [(f'<b>{e(p["change"])}</b><small>{e(", ".join(p["parts"] + p["blocks"]))}</small>', e(p['saves']), e(p['gives_up']), e(p['check'])) for p in a['proposals']]
        body.append(f'<section><h2>Possible optimizations</h2><p class="dim">{e(headline(a))}</p>' + (table(('Change', 'Saves', 'Gives up', 'Check first'), rows) if rows else '<p>No useful saving was found for this board.</p>') + '</section>')
    body.append('<section><h2>Power tree</h2>' + power_tree(plan) + f'<p class="dim">Regulators are sized with {form["power"]["margin_pct"]:g} % margin at '
                f'{form["environment"]["ambient_max_c"]:g} °C. Block currents are budget figures from the catalogue, not measurements.</p></section>')
    body.append('<section><h2>Blocks and why they were chosen</h2>' + table(('Function', 'Block', 'Alternatives'), blocks) + '</section>')
    if plan.pinmap:
        body.append('<section><h2>Pin map</h2>' + table(('Pin', 'Net', 'Use'), [(code(p['pin'] or 'header'), code(p['net']), e(p['use'])) for p in plan.pinmap]) + '</section>')
    if plan.connectors:
        body.append('<section><h2>Connectors</h2>' + table(('Connector', 'Pins'), [(e(c['title']), ', '.join(f'{k} {e(t)}' for k, (t, _) in enumerate(c['pins'], 1))) for c in plan.connectors]) + '</section>')
    if project.open_signals():
        body.append('<section><h2>Block signals that nothing uses</h2>' + table(('Sheet', 'Block', 'Signals'),
                    [(e(n), code(b), ', '.join(code(s) for s in ls)) for n, b, ls in project.open_signals()]) + '</section>')
    if project.changes:
        body.append('<section><h2>Values changed inside blocks</h2>' + table(('Sheet', 'Part', 'Was', 'Now', 'Reason'),
                    [(e(n), code(r), e(a), e(b), e(d)) for n, r, a, b, d in project.changed_refs()]) + '</section>')
    with open(os.path.join(HERE, 'web', 'style.css'), encoding='utf-8') as f:
        css = f.read()
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(pr["title"])} report</title>\n<style>\n{css}</style></head>\n<body class="report"><main>\n' + '\n'.join(body) + '\n</main></body></html>\n')


def plan_json(project, check):
    p = project.plan
    doc = {'blocks': {i.name: {'block': i.block, 'nets': dict(sorted(i.nets.items())), **({'vout': i.vout} if i.vout else {})} for i in p.inst.values()},
           'input': p.input, 'rails': p.rails, 'connectors': p.connectors, 'pin_map': p.pinmap, 'decisions': p.decisions,
           'actions': project.actions, 'warnings': p.warnings, 'check': check}
    return json.dumps(doc, indent=2, ensure_ascii=False) + '\n'
