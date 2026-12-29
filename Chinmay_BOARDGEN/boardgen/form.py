"""The requirements form: strict parsing and validation. Every rule here is explicit, nothing is guessed silently."""
import re

VERSION = 1


class FormError(Exception):
    def __init__(self, problems):
        self.problems = problems
        super().__init__('; '.join(problems))


TOP = {'form_version', 'project', 'environment', 'power', 'functions', 'preferences', 'extra_blocks'}
PROJECT = {'name', 'title', 'revision', 'company', 'date'}
POWER = {'input', 'rails', 'optimise_for', 'margin_pct'}
INPUT = {'type', 'vmin', 'vnom', 'vmax', 'imax_a', 'reverse_protection'}
RAIL = {'name', 'voltage', 'extra_load_ma'}
FUNC = {'id', 'count', 'where', 'use'}
EXTRA = {'block', 'name', 'connect', 'load_ma'}
PIN = {'MCU:gpio': 'gpio', 'MCU:int': 'int', 'MCU:pwm': 'pwm', 'MCU:adc': 'adc'}      # a net in extra_blocks that means "any free processor pin"
PREF = {'avoid', 'prefer'}
OPT = ('balanced', 'efficiency', 'parts')
USB_INPUT = {'type': 'usb_c', 'vmin': 4.75, 'vnom': 5.0, 'vmax': 5.25}


def rail_name(v):
    whole, frac = f'{v:.2f}'.split('.')
    frac = frac.rstrip('0')
    return f'+{whole}V{frac}'


def _num(p, where, key, src, lo=None, hi=None, required=False, default=None):
    v = src.get(key)
    if v is None or v == '':
        if required:
            p.append(f'{where}.{key} is missing')
        return default
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float('inf'), float('-inf')):
        p.append(f'{where}.{key} must be a number, not {v!r}')
        return default
    if lo is not None and v < lo or hi is not None and v > hi:
        p.append(f'{where}.{key} = {v} is outside {lo} to {hi}')
    return v


def _obj(p, where, v, allowed):
    if v is None:
        return {}
    if not isinstance(v, dict):
        p.append(f'{where} must be an object')
        return {}
    for k in sorted(set(v) - allowed):
        p.append(f'{where}.{k} is not a field of the form')
    return v


def _list(p, where, v):
    if v is None:
        return []
    if not isinstance(v, list):
        p.append(f'{where} must be a list')
        return []
    return v


def parse(doc, catalog):
    """Returns the normalised form, or raises FormError with every problem found."""
    p = []
    doc = _obj(p, 'form', doc, TOP)
    if doc.get('form_version') != VERSION:
        p.append(f'form_version must be {VERSION}')
    out = {'form_version': VERSION}

    pr = _obj(p, 'project', doc.get('project'), PROJECT)
    name = pr.get('name')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,59}', name):
        p.append('project.name must be 1 to 60 letters, digits, "-" or "_", starting with a letter or digit')
        name = 'board'
    out['project'] = {'name': name}
    for k, d in (('title', name), ('revision', 'A'), ('company', ''), ('date', '')):
        v = pr.get(k, d)
        if not isinstance(v, str) or len(v) > 120:
            p.append(f'project.{k} must be text of at most 120 characters')
            v = d
        out['project'][k] = v or d

    env = _obj(p, 'environment', doc.get('environment'), {'ambient_max_c'})
    out['environment'] = {'ambient_max_c': _num(p, 'environment', 'ambient_max_c', env, -40, 105, default=60)}

    pw = _obj(p, 'power', doc.get('power'), POWER)
    inp = _obj(p, 'power.input', pw.get('input'), INPUT)
    typ = inp.get('type', 'dc')
    if typ not in ('dc', 'usb_c'):
        p.append('power.input.type must be "dc" or "usb_c"')
        typ = 'dc'
    if typ == 'usb_c':
        extra = [k for k in ('vmin', 'vnom', 'vmax') if inp.get(k) not in (None, USB_INPUT[k])]
        if extra:
            p.append('power.input: a USB-C input is fixed at 4.75 to 5.25 V, leave out ' + ', '.join(extra))
        vals = dict(USB_INPUT)
        vals['imax_a'] = _num(p, 'power.input', 'imax_a', inp, 0.01, 3, default=0.5)
    else:
        vals = {'type': 'dc'}
        for k in ('vmin', 'vnom', 'vmax'):
            vals[k] = _num(p, 'power.input', k, inp, 0.5, 100, required=True, default=12.0)
        vals['imax_a'] = _num(p, 'power.input', 'imax_a', inp, 0.01, 100)
        if not vals['vmin'] <= vals['vnom'] <= vals['vmax']:
            p.append('power.input must have vmin <= vnom <= vmax')
    rp = inp.get('reverse_protection', False)
    if not isinstance(rp, bool):
        p.append('power.input.reverse_protection must be true or false')
        rp = False
    if rp and typ == 'usb_c':
        p.append('power.input.reverse_protection applies to a DC input only')
    vals['reverse_protection'] = rp
    rails = []
    for i, r in enumerate(_list(p, 'power.rails', pw.get('rails'))):
        w = f'power.rails[{i}]'
        r = _obj(p, w, r, RAIL)
        v = _num(p, w, 'voltage', r, 0.5, 60, required=True, default=1.0)
        n = r.get('name') or rail_name(v)
        if not isinstance(n, str) or not re.fullmatch(r'[+A-Za-z0-9_]{1,20}', n) or n.upper() in ('GND', 'VIN', 'VIN_RAW', 'VBUS'):
            p.append(f'{w}.name must be 1 to 20 letters, digits, "+" or "_", and not GND, VIN, VIN_RAW or VBUS')
            n = rail_name(v)
        rails.append({'name': n, 'voltage': float(v),
                      'extra_load_ma': _num(p, w, 'extra_load_ma', r, 0, 50000, default=0)})
    if len({r['name'] for r in rails}) != len(rails):
        p.append('power.rails: two rails have the same name')
    opt = pw.get('optimise_for', 'balanced')
    if opt not in OPT:
        p.append('power.optimise_for must be one of ' + ', '.join(OPT))
        opt = 'balanced'
    out['power'] = {'input': vals, 'rails': rails, 'optimise_for': opt,
                    'margin_pct': _num(p, 'power', 'margin_pct', pw, 0, 200, default=25)}

    funcs, seen = [], set()
    for i, f in enumerate(_list(p, 'functions', doc.get('functions'))):
        w = f'functions[{i}]'
        f = _obj(p, w, f, FUNC)
        fid = f.get('id')
        spec = catalog.functions.get(fid) if isinstance(fid, str) else None
        if spec is None or spec['section'] == 'Internal':
            p.append(f'{w}.id {fid!r} is not a function of this form')
            continue
        n = _num(p, w, 'count', f, 0, 40, default=1)
        if int(n) != n:
            p.append(f'{w}.count must be a whole number')
        n = int(n)
        if spec.get('single') and (n > 1 or fid in seen):
            p.append(f'{w}: only one "{spec["label"]}" is possible')
        where = {}
        given = _obj(p, w + '.where', f.get('where'), set(spec['params']))
        for k, q in spec['params'].items():
            v = given.get(k, q.get('default'))
            if v is None or v == '':
                continue
            if q['type'] == 'number':
                v = _num(p, w + '.where', k, {k: v}, 0, 1e9)
            elif q['type'] == 'bool':
                if not isinstance(v, bool):
                    p.append(f'{w}.where.{k} must be true or false')
                    continue
                if not v:
                    continue
            elif v not in q['choices']:
                p.append(f'{w}.where.{k} must be one of ' + ', '.join(q['choices']))
                continue
            where[k] = v
        use = f.get('use')
        if use is not None and (not isinstance(use, str) or use not in catalog.of(fid)):
            p.append(f'{w}.use: {use!r} is not a block for "{spec["label"]}". Possible: ' + ', '.join(catalog.of(fid)))
            use = None
        if n:
            seen.add(fid)
            funcs.append({'id': fid, 'count': n, 'where': where, 'use': use})
    # the order of the entries in the form never changes the result
    funcs.sort(key=lambda f: (list(catalog.functions).index(f['id']), sorted((k, str(v)) for k, v in f['where'].items()), f['use'] or ''))
    out['functions'] = funcs

    pf = _obj(p, 'preferences', doc.get('preferences'), PREF)
    out['preferences'] = {}
    for k in ('avoid', 'prefer'):
        lst = _list(p, f'preferences.{k}', pf.get(k))
        for b in lst:
            if not isinstance(b, str) or b not in catalog.entries:
                p.append(f'preferences.{k}: {b!r} is not in the catalogue')
        out['preferences'][k] = sorted({b for b in lst if isinstance(b, str)})

    extras, names = [], set()
    for i, x in enumerate(_list(p, 'extra_blocks', doc.get('extra_blocks'))):
        w = f'extra_blocks[{i}]'
        x = _obj(p, w, x, EXTRA)
        b = x.get('block')
        if not isinstance(b, str) or b not in catalog.lib:
            p.append(f'{w}.block {b!r} is not in the library')
            continue
        nm = x.get('name') or b
        if not isinstance(nm, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', nm) or nm.upper() in names:
            p.append(f'{w}.name must be unique and use only letters, digits, "-" and "_"')
            continue
        names.add(nm.upper())
        con = x.get('connect') or {}
        blk = catalog.lib[b]
        ports = set(blk.labels) | set(blk.supplies)
        if not isinstance(con, dict):
            p.append(f'{w}.connect must be an object')
            con = {}
        good = {}
        for port, net in con.items():
            if port not in ports:
                p.append(f'{w}.connect: {b} has no port {port!r}. It has: ' + ', '.join(sorted(ports)))
            elif isinstance(net, str) and net in PIN and port not in blk.supplies:
                good[port] = net
            elif not isinstance(net, str) or not re.fullmatch(r'[+A-Za-z0-9_.~-]{1,40}', net):
                p.append(f'{w}.connect.{port} must be a net name, or ' + ', '.join(PIN) + ' for a free processor pin')
            else:
                good[port] = net
        for s in blk.supplies:
            if s != 'GND' and s not in good:
                p.append(f'{w}.connect: supply {s!r} of {b} needs a net')
        load = _obj(p, f'{w}.load_ma', x.get('load_ma'), set(blk.supplies) - {'GND'})
        load = {s: _num(p, f'{w}.load_ma', s, load, 0, 50000) for s in sorted(load) if s in blk.supplies}
        extras.append({'block': b, 'name': nm, 'connect': dict(sorted(good.items())), 'load_ma': {s: v for s, v in load.items() if v is not None}})
    out['extra_blocks'] = sorted(extras, key=lambda x: x['name'])
    if p:
        raise FormError(p)
    return out
