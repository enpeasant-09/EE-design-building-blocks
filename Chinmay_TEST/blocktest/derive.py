"""Works out the electrical tests from the circuit and a small model of its supplies.

The model says which nets are supplies, which regulator makes which rail, and which nets an IC holds at a known DC
level. Everything else comes from the schematic: resistance to ground, divider voltages, pull-ups, shunts and the
target trace impedance of the net classes.
"""
import math
import re
from collections import OrderedDict, defaultdict

from .network import is_ground, net_classes, ohms, resistance, solve, tolerance

METER = 10e6                                # input resistance of a usual hand-held multimeter
_ANALOG = re.compile(r'^((EA)?COMP\d?|ITH|VC|SS|TR/?SS|SS/?TR|TRK/?SS|C?SS\d?|RT|CT|TIMER)$')      # pins that an IC drives, whatever their symbol says
_VOLTS = re.compile(r'(?:^|[_+])(\d{1,2})V(\d{0,2})(?=$|_)')


def name_voltage(name):
    """'+3V3' -> 3.3, 'VIO_3V3' -> 3.3, '+12V' -> 12.0"""
    m = _VOLTS.search(name)
    return float(f'{m[1]}.{m[2] or 0}') if m else None


def sig(x, digits=3):
    if x == 0 or x is None:
        return x
    r = round(x, digits - 1 - math.floor(math.log10(abs(x))))
    return int(r) if r == int(r) else r


def show(x, unit):
    """12700, 'ohm' -> '12.7 kohm'"""
    if x is None:
        return '-'
    for f, p in ((1e6, 'M'), (1e3, 'k'), (1, ''), (1e-3, 'm'), (1e-6, 'u'), (1e-9, 'n')):
        if abs(x) >= f * 0.9995:
            return f'{sig(x / f, 4):g} {p}{unit}'
    return f'0 {unit}' if x == 0 else f'{x:g} {unit}'


def _mates(name):
    """Possible names of the other half of a differential pair."""
    out = []
    for a, b in (('P', 'N'), ('H', 'L'), ('DP', 'DM'), ('D+', 'D-'), ('+', '-'), ('A', 'B'), ('Y', 'Z'), ('1', '2')):
        for m in re.finditer(re.escape(a), name):
            out.append(name[:m.start()] + b + name[m.end():])
    return out


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower().replace('+', 'p').replace('#', '-n')).strip('-')


class Model:
    """The hand-written part that the electrical tests depend on. Uses the names of the nets in the network."""

    def __init__(self, doc=None):
        doc = doc or {}
        self.supplies = OrderedDict((k, dict(v)) for k, v in doc.get('supplies', {}).items())
        self.regulators = [dict(r) for r in doc.get('regulators', [])]
        self.levels = OrderedDict((k, dict(v)) for k, v in doc.get('levels', {}).items())
        self.skip = list(doc.get('skip', []))

    def names(self):
        out = set(self.supplies) | set(self.levels) | set(self.skip)
        for r in self.regulators:
            out |= {r[k] for k in ('in', 'out', 'feedback', 'reference') if r.get(k)}
        return out | {s['reference'] for s in self.supplies.values() if s.get('reference')}


class Derive:
    def __init__(self, net, model):
        self.n, self.m = net, model
        self.g = net.conductances()
        self.ground = {x.id for x in net.grounds}
        main = net.net('GND')
        self.gnd = main.id if main else (min(self.ground, key=lambda i: net.nets[i].name) if self.ground else None)
        self.adj = defaultdict(set)
        for a, b in self.g:
            self.adj[a].add(b)
            self.adj[b].add(a)
        self.rails, self.problems = OrderedDict(), []
        self.tests = []
        self._rails()

    # --- rails -------------------------------------------------------------------------------------------------
    def _id(self, name):
        x = self.n.net(name)
        if x is None:
            self.problems.append(f'the schematic has no net "{name}"')
            return None
        return x.id

    def _rails(self):
        """{net id: {nom, tol, min, max, entry}}"""
        for name, s in self.m.supplies.items():
            i = self._id(name)
            if i is None:
                continue
            nom = s.get('nom')
            self.rails[i] = dict(nom=nom, tol=s.get('tol_pct', 1) / 100, min=s.get('min'), max=s.get('max'), entry=s, basis=s.get('basis', ''))
        todo = list(self.m.regulators)
        for _ in range(len(todo) + 1):
            for r in list(todo):
                v = self.regulator(r)
                if v:
                    i = self._id(r['out'])
                    old = self.rails.get(i, {})
                    self.rails[i] = dict(nom=v[0], tol=v[3], min=v[1], max=v[2], entry=dict(old.get('entry') or {}, source='block'), basis=v[4])
                    todo.remove(r)
        for r in todo:
            self.problems.append(f'the output voltage of {r["out"]} cannot be worked out from its resistors')

    def _made(self):
        return {self.n.net(r['feedback']).id for r in self.m.regulators if r.get('feedback') and self.n.net(r['feedback'])
                and (self.n.net(r['out']) and self.rails.get(self.n.net(r['out']).id, {}).get('nom'))}

    def _spread(self, f, parts, base):
        """Worst case of f over the tolerance of the resistors, as a fraction of base."""
        if len(parts) > 40:
            return 0.02
        total = 0
        for k in parts:
            t = tolerance(self.n.parts[k].value)
            v = f(self.n.conductances({k: 1 + t}))
            if v is not None:
                total += abs(v - base)
        return total / abs(base) if base else 0

    def _near(self, nets):
        return [k for k, p, a, b in self.n.two_pin(('R',)) if (a in nets or b in nets) and ohms(p.value)]

    def regulator(self, r):
        out, mode, ref = self._id(r['out']), r.get('mode', 'fb'), r.get('ref_v')
        t = r.get('tol_pct', 1.5) / 100
        if out is None:
            return None
        if mode == 'fixed':
            v = r['volts']
            return v, v * (1 - t), v * (1 + t), t, f'Fixed output, {r.get("tol_pct", 1.5):g} % total'
        fb = self._id(r['feedback'])
        if fb is None:
            return None
        grounds = self.ground - {fb, out}
        # chain: every net that the resistors of the feedback node reach before the output or ground
        cluster, _ = self._cluster(fb, grounds | {out})

        def volts(g):
            near = solve(g, grounds | {fb, out})[fb]
            up, down = near.get(out, 0), sum(s for a, s in near.items() if a != out)
            if mode == 'fb':
                return ref * (up + down) / up if up else None
            if mode == 'adj':
                return ref + (ref * up + r.get('pin_ua', 0) * 1e-6) / down if down else None
            if mode == 'set':
                return r['pin_ua'] * 1e-6 / down if down else None
            raise ValueError(f'unknown regulator mode {mode}')
        v = volts(self.g)
        if v is None:
            return None
        s = self._spread(volts, self._near(cluster), v) + t
        how = {'fb': f'reference {ref} V at {r["feedback"]} and the fitted divider', 'adj': f'{ref} V between {r["out"]} and {r["feedback"]} and the fitted divider',
               'set': f'{r.get("pin_ua")} uA through the fitted resistor on {r["feedback"]}'}[mode]
        return v, v * (1 - s), v * (1 + s), s, f'Calculated from the {how}. Limits: worst case of 1 % resistors and {t * 100:g} % reference, light load.'

    # --- node voltages -----------------------------------------------------------------------------------------
    def _cluster(self, start, fixed):
        seen, edge, todo = set(), set(), [start]
        while todo:
            a = todo.pop()
            if a in seen:
                continue
            seen.add(a)
            for b in self.adj[a]:
                (edge.add if b in fixed else todo.append)(b)
        return seen, edge

    def _driver(self, i):
        """'' when nothing but resistors sets the DC level, 'host' when a pin may drive it, 'yes' when it is unknown."""
        kind = ''
        for k, num, name, typ in self.n.nets[i].pins:
            p = self.n.parts[k]
            if not p.fitted or p.kind in ('R', 'C', 'L', 'FB', 'F', 'J', 'TP', 'JP', 'SW', 'H') or p.tvs:
                continue
            if p.kind == 'Q' and name[:1] == 'G':       # a gate takes no current, a base does
                continue
            if p.kind == 'U' and _ANALOG.match(name):
                return 'yes'
            if p.kind == 'U' and typ in ('input', 'power_in', 'no_connect', 'free'):
                continue
            if p.kind == 'U' and typ in ('bidirectional', 'open_collector', 'open_emitter'):
                kind = kind or 'host'
                continue
            return 'yes'
        return kind

    def _loaded(self, start, stop=()):
        """True when a semiconductor can lower a resistance reading that starts at this net."""
        seen, todo = set(stop), [start]
        while todo:
            a = todo.pop()
            if a in seen and a != start:
                continue
            seen.add(a)
            for k, num, name, typ in self.n.nets[a].pins:
                p = self.n.parts[k]
                if p.fitted and p.kind not in ('R', 'C', 'L', 'FB', 'F', 'J', 'TP', 'JP', 'SW', 'H') and typ != 'no_connect':
                    return True
            todo += [b for b in self.adj[a] if b not in seen]
        return False

    def add(self, i, title, kind, state, measure, limits, basis, text, note=None, **more):
        t = OrderedDict(id=i, title=title, type=kind, origin='auto', state=state, measure=measure)
        t['limits'] = OrderedDict((k, sig(v, 4) if isinstance(v, (int, float)) else v) for k, v in limits.items() if v is not None)
        t['basis'] = OrderedDict(kind=basis, text=text)
        if note:
            t['note'] = note
        t.update(more)
        self.tests.append(t)

    # --- the tests ---------------------------------------------------------------------------------------------
    def run(self):
        if self.gnd is not None:
            self._rail_resistance()
            self._signal_resistance()
        self._parts()
        self._pairs()
        self._trace_impedance()
        self._rail_voltage()
        self._node_voltage()
        ids = defaultdict(int)
        for t in self.tests:
            ids[t['id']] += 1
            if ids[t['id']] > 1:
                t['id'] += f'-{ids[t["id"]]}'
        return self.tests

    def name(self, i):
        return self.n.nets[i].name

    def _ref(self, i):
        r = (self.rails.get(i, {}).get('entry') or {}).get('reference')
        x = self.n.net(r) if r else None
        return x.id if x else self.gnd

    def _floor(self, i):
        r = self.rails.get(i, {})
        amps = max([net_classes().get(c, {}).get('current_a') or 0 for c in self.n.nets[i].classes] or [0])
        return 2 if abs(r.get('nom') or 9) <= 1.35 else 20 if amps >= 3 else 100

    def _rail_resistance(self):
        for i in self.rails:
            if i in self.ground:
                continue
            ref = self._ref(i)
            r, low = resistance(self.g, i, ref), self._floor(i)
            loaded = self._loaded(i, self.ground)
            name, to = self.name(i), self.name(ref)
            if r and not loaded:
                lim, kind, text = dict(min=r * 0.95, nom=r, max=r * 1.05, unit='ohm'), 'calculated', 'Only resistors connect this rail, so the reading must match them.'
            else:
                if r and r < 2 * low:
                    low = r * 0.5
                lim = dict(min=low, nom=None, max=r * 1.05 if r and r <= 1e6 else None, unit='ohm')
                kind = 'rule-of-thumb'
                text = 'Short check. ' + (f'The fitted resistors alone give {show(r, "ohm")}, and the ICs can only lower that. ' if r else '') + \
                    'Write down the reading of the first good board and use it as the reference for the next ones.'
            self.add(f'z.rail.{slug(name)}', f'{name} is not shorted to {to}', 'impedance', 'unpowered',
                     dict(quantity='resistance', nets=[name], reference=to, instrument='multimeter'), lim, kind, text,
                     'Red lead on the rail. Wait until the capacitors have charged.')
        for r in self.m.regulators:
            a, b = self.n.net(r.get('in') or ''), self.n.net(r['out'])
            if a and b and a.id != b.id:
                low = min(self._floor(a.id), self._floor(b.id))
                self.add(f'z.inout.{slug(b.name)}', f'{a.name} is not shorted to {b.name}', 'impedance', 'unpowered',
                         dict(quantity='resistance', nets=[a.name], reference=b.name, instrument='multimeter'), dict(min=low, unit='ohm'), 'rule-of-thumb',
                         f'A shorted pass element would put {a.name} on {b.name} at power-up.')

    def _internal(self, i, cold=False):
        """Nodes that a check would disturb or misread: switch nodes, transformer windings and, with power on, crystals."""
        kinds = {self.n.parts[k].kind for k, *_ in self.n.nets[i].pins if self.n.parts[k].fitted}
        return bool(kinds & ({'L', 'T'} if cold else {'L', 'Y', 'T'}))

    def _signal_resistance(self):
        free, groups = defaultdict(list), OrderedDict()
        order = sorted((x for x in self.n.nets.values() if x.names and x.pins), key=lambda x: x.name)
        for x in order:
            if x.id in self.ground or x.id in self.rails or self._internal(x.id, True):
                continue
            keep = {x.id} | self.ground | {r for r in self.rails}
            near = solve(self.g, keep)[x.id] if self.adj[x.id] else {}
            near = {a: s for a, s in near.items() if 1 / s <= 2e6}
            gnds = [a for a in near if a in self.ground]
            if gnds or near:
                to = max(gnds or near, key=lambda a: near[a])
                r = resistance(self.g, x.id, to)
                if r >= 1:
                    loaded = self._loaded(x.id, self.ground | set(self.rails)) or any(self._loaded(a, self.ground) for a in near if a not in self.ground)
                    lo, hi = (r * 0.5, r * 1.05) if loaded else (r * 0.95, r * 1.05)
                    groups.setdefault((self.name(to), sig(r, 3), loaded), []).append((x.name, lo, r, hi))
            if not gnds:
                free[self.name(self.gnd)].append(x.name)
        for (to, r, loaded), items in groups.items():
            names = [i[0] for i in items]
            many = len(names) > 1
            self.add(f'z.res.{slug(names[0])}', f'{names[0]}{f" and {len(names) - 1} more" if many else ""} to {to}: {show(r, "ohm")}', 'impedance', 'unpowered',
                     dict(quantity='resistance', nets=names, reference=to, instrument='multimeter'), dict(min=items[0][1], nom=items[0][2], max=items[0][3], unit='ohm'), 'calculated',
                     'From the fitted resistors, with every path included.' + (' IC pins and diodes can lower the reading, so the lower limit is wide. A reading above the upper limit means a missing or wrong resistor.' if loaded else ''))
        for to, names in free.items():
            self.add('z.signals', 'Signals are not shorted to ' + to, 'impedance', 'unpowered',
                     dict(quantity='resistance', nets=names, reference=to, instrument='multimeter'), dict(min=1000, unit='ohm'), 'rule-of-thumb',
                     'No fitted resistor joins these nets to ground, so a low reading points to a solder bridge. Red lead on the signal.')

    def _parts(self):
        shunts, coils = OrderedDict(), OrderedDict()
        for k, p, a, b in self.n.two_pin(('R', 'L', 'FB', 'F')):
            if p.kind == 'R':
                r = ohms(p.value)
                if r and r < 1:
                    shunts.setdefault((r, tolerance(p.value)), []).append((k, a, b))
            elif p.kind in ('L', 'FB'):
                m = re.match(r'([\d.]+)\s*mH', p.value)
                coils.setdefault(50 if m else 1, []).append((k, a, b))
            else:
                m = re.match(r'(\d+)\s*mA', p.value)
                coils.setdefault(20 if m else 1, []).append((k, a, b))
        # sense resistors with four terminals
        for k, p in self.n.parts.items():
            if p.kind == 'R' and p.fitted and len(p.pins) == 4 and (ohms(p.value) or 9) < 1:
                ends = list(dict.fromkeys(r for r, *_ in p.pins.values()))
                if len(ends) >= 2:
                    shunts.setdefault((ohms(p.value), tolerance(p.value)), []).append((k, ends[0], ends[-1]))
        for (r, t), items in shunts.items():
            side = max(sum({a, b} == {c, d} for _, c, d in items) for _, a, b in items)     # how many of them are in parallel
            self.add(f'z.shunt.{slug(show(r, "ohm"))}', f'Sense resistor {show(r, "ohm")}', 'impedance', 'unpowered',
                     dict(quantity='resistance', across=[[self.name(a), self.name(b)] for _, a, b in items], parts=[self.n.label(k) for k, *_ in items], instrument='milliohm meter or 1 A source and multimeter'),
                     dict(min=r * (0.98 - t) / side, nom=r if side == 1 else None, max=r * (1.02 + t), unit='ohm'), 'calculated',
                     'Four-wire reading at the pads. The leads of a hand-held meter add about 0.2 ohm, so it cannot check this part.'
                     + (' Parts in parallel read lower.' if side > 1 else ''))
        for hi, items in coils.items():
            self.add('z.series' if hi == 1 else f'z.series-{hi}', 'Inductors, ferrite beads and fuses conduct', 'impedance', 'unpowered',
                     dict(quantity='resistance', across=[[self.name(a), self.name(b)] for _, a, b in items], parts=[self.n.label(k) for k, *_ in items], instrument='multimeter'),
                     dict(max=hi, unit='ohm'), 'rule-of-thumb', 'An open part or a cold joint reads high. Subtract the resistance of the leads.')

    def _pairs(self):
        """The two halves of a differential pair: the termination that is fitted, or no short."""
        open_, done = [], set()
        for x in sorted(self.n.nets.values(), key=lambda x: x.name):
            if not any(net_classes().get(c, {}).get('differential') for c in x.classes) or x.id in done:
                continue
            y = next((self.n.net(m) for m in _mates(x.name) if self.n.net(m) and self.n.net(m).classes & x.classes), None)
            if y is None or y.id == x.id or self._internal(x.id):
                continue
            done |= {x.id, y.id}
            r = resistance(self.g, x.id, y.id)
            if r is None or r > 1e6:
                open_.append([x.name, y.name])
            elif r >= 1:
                loaded = self._loaded(x.id, self.ground) or self._loaded(y.id, self.ground)
                self.add(f'z.pair.{slug(x.name)}', f'{x.name} to {y.name}: {show(r, "ohm")}', 'impedance', 'unpowered',
                         dict(quantity='resistance', nets=[x.name], reference=y.name, instrument='multimeter'),
                         dict(min=r * (0.8 if loaded else 0.95), nom=r, max=r * 1.05, unit='ohm'), 'calculated', 'From the fitted resistors, with every path included. Unplug the cable first.')
        if open_:
            self.add('z.pairs', 'Differential pairs are not shorted', 'impedance', 'unpowered',
                     dict(quantity='resistance', across=open_, instrument='multimeter'), dict(min=40, unit='ohm'), 'rule-of-thumb',
                     'No termination is fitted on this side. A receiver with a built-in termination reads 80 to 120 ohm. Unplug the cable first.')

    def _trace_impedance(self):
        by = OrderedDict()
        for x in sorted(self.n.nets.values(), key=lambda x: x.name):
            for c in sorted(x.classes):
                k = net_classes().get(c)
                if k and k.get('impedance_ohm'):
                    by.setdefault(c, []).append(x.name)
        for c, names in sorted(by.items()):
            k = net_classes()[c]
            z = k['impedance_ohm']
            pair = k.get('differential')
            self.add(f'z.trace.{slug(c)}', f'Trace impedance {c}: {z:g} ohm {"differential" if pair else "single-ended"}', 'impedance', 'bare-board',
                     dict(quantity='differential impedance' if pair else 'trace impedance', nets=names, instrument='TDR on the test coupon, or the impedance report of the board house'),
                     dict(min=z * 0.9, nom=z, max=z * 1.1, unit='ohm'), 'net-class',
                     f'Target of the net class ({k.get("source") or "Chinmay_LIB/netclasses.json"}). The usual tolerance of a controlled-impedance order is 10 %. '
                     'Needs a stack-up that was calculated for this target.')

    def _rail_voltage(self):
        for i, r in self.rails.items():
            if r['nom'] is None and r['min'] is None and r['max'] is None:
                continue
            name, e = self.name(i), r['entry']
            made = e.get('source', 'bench') != 'bench'
            lim = dict(min=r['min'], nom=r['nom'], max=r['max'], unit='V')
            self.add(f'v.rail.{slug(name)}', f'{name} voltage', 'voltage', 'powered',
                     dict(quantity='voltage', nets=[name], reference=self.name(self._ref(i)), instrument='multimeter'), lim,
                     'calculated' if r['basis'].startswith('Calculated') else 'net-name' if 'name of the net' in r['basis'] else 'data-sheet' if r['basis'] else 'block-notes',
                     r['basis'] or 'Supply range of the block, from the model in this file.',
                     e.get('note') or (None if made else 'Applied from outside. Measure at the block, not at the supply.'))

    def _node_voltage(self):
        fixed = {i: r['nom'] for i, r in self.rails.items() if r['nom'] is not None}
        fixed.update((i, 0.0) for i in self.ground)
        tol = {i: r['tol'] for i, r in self.rails.items()}
        for name, l in self.m.levels.items():
            i = self._id(name)
            if i is None:
                continue
            fixed[i], tol[i] = l['nom'], l.get('tol_pct', 2) / 100
            self.add(f'v.level.{slug(name)}', l.get('title') or f'{name} level', 'voltage', 'powered',
                     dict(quantity='voltage', nets=[name], reference=self.name(self.gnd), instrument='multimeter'),
                     dict(min=l['min'] if 'min' in l else l['nom'] * (1 - tol[i]), nom=l['nom'], max=l['max'] if 'max' in l else l['nom'] * (1 + tol[i]), unit='V'),
                     l.get('kind', 'data-sheet'), l.get('basis', 'Level set by the IC.'), l.get('note'))
        for r in self.m.regulators:             # a control loop holds its feedback node at the reference
            x = self.n.net(r.get('feedback') or '')
            if r.get('mode') == 'fixed' or x is None or x.id in fixed or x.id not in self._made():
                continue
            t, mode, out = r.get('tol_pct', 1.5) / 100, r.get('mode', 'fb'), self.rails[self._id(r['out'])]
            if mode != 'fb':
                v = out['nom'] - (r['ref_v'] if mode == 'adj' else 0)
                fixed[x.id], tol[x.id] = v, out['tol']
                rth = resistance(self.g, x.id, self.gnd) or 0
                self.add(f'v.fb.{slug(x.name)}', f'{x.name}: {show(v, "V")}', 'voltage', 'powered',
                         dict(quantity='voltage', nets=[x.name], reference=self.name(self.gnd), instrument='multimeter'),
                         dict(min=(v - out['nom'] * out['tol']) * METER / (METER + rth), nom=v, max=v + out['nom'] * out['tol'], unit='V'), 'calculated',
                         f'{r["ref_v"]} V below {r["out"]}.' if mode == 'adj' else f'The output follows this node. {r["pin_ua"]:g} uA through the fitted resistor.')
                continue
            fixed[x.id], tol[x.id] = r['ref_v'], t
            self.add(f'v.fb.{slug(x.name)}', f'{x.name}: regulated to {show(r["ref_v"], "V")}', 'voltage', 'powered',
                     dict(quantity='voltage', nets=[x.name], reference=self.name(self.gnd), instrument='multimeter'),
                     dict(min=r['ref_v'] * (1 - t - 0.01), nom=r['ref_v'], max=r['ref_v'] * (1 + t + 0.01), unit='V'), 'data-sheet',
                     f'The loop holds this node at the reference while {r["out"]} is in regulation.',
                     'The meter loads the divider and moves the output while it is connected, so take it off again before you measure the output.')
        dead = {i for i, r in self.rails.items() if r['nom'] is None}
        skip = {x.id for x in map(self.n.net, self.m.skip) if x}
        groups = OrderedDict()
        for x in sorted(self.n.nets.values(), key=lambda x: x.name):
            i = x.id
            if i in fixed or i in skip or i in dead or self._internal(i) or not x.pins:
                continue
            senses = any(self.n.parts[k].kind in ('U', 'Q') and t in ('input', 'power_in') for k, _, _, t in x.pins)
            if not (x.names or senses) or not self.adj[i]:
                continue
            cluster, edge = self._cluster(i, set(fixed))
            if not edge or cluster & (dead | skip):
                continue
            drive = {self._driver(a) for a in cluster}
            if 'yes' in drive:
                continue

            def volts(g, keep=frozenset(edge | {i})):
                near = solve(g, set(keep))[i]
                s = sum(near.values())
                return sum(fixed[a] * c for a, c in near.items()) / s if s else None
            near = solve(self.g, edge | {i})[i]
            total = sum(near.values())
            if not total:
                continue
            v, rth = volts(self.g), 1 / total
            live = [a for a in near if fixed[a]]
            fed = any(t == 'power_in' for k, _, _, t in x.pins)
            note = f'With the pin released: {", ".join(sorted({self.n.label(k) for a in cluster for k, _, _, t in self.n.nets[a].pins if t in ("bidirectional", "open_collector", "open_emitter")}))}.' if 'host' in drive else None
            if not live:
                lim, what = dict(nom=0, max=0.3, unit='V'), 'Pulled down'
            elif len(near) == 1 or v >= 0.985 * max(fixed.values()) and len(live) == len(near):
                lim, what = dict(min=v * 0.9, nom=v, max=v * 1.03, unit='V'), 'Filtered supply' if fed else 'Pulled up'
            else:
                s = self._spread(volts, self._near(cluster), v) + sum(abs(fixed[a]) * c / total * tol.get(a, 0) for a, c in near.items()) / abs(v)
                loaded = METER / (METER + rth)
                lim, what = dict(min=v * loaded * (1 - s) - 0.005 - 0.005 * abs(v), nom=v, max=v * (1 + s) + 0.005 + 0.005 * abs(v), unit='V'), 'Divider'
                if rth > 100e3:
                    note = ((note or '') + f' Source resistance {show(rth, "ohm")}: a 10 Mohm meter reads about {show(v * loaded, "V")}. The lower limit allows for it.').strip()
            of = ', '.join(sorted(f'{self.name(a)} {show(fixed[a], "V")}' for a in live)) or self.name(next(iter(near)))
            groups.setdefault((what, of, tuple(sig(lim.get(q), 4) if lim.get(q) is not None else None for q in ('min', 'nom', 'max')), note), []).append(x.name)
        for (what, of, (lo, nom, hi), note), names in groups.items():
            more = f' and {len(names) - 1} more' if len(names) > 1 else ''
            text = {'Divider': f'Calculated from the fitted resistors and {of}. Limits: worst case of the resistor and supply tolerance, without pin current.',
                    'Pulled up': f'A resistor pulls the net to {of}.', 'Pulled down': f'A resistor pulls the net to {of}.',
                    'Filtered supply': f'Fed through a small resistor or ferrite from {of}.'}[what]
            self.add(f'v.node.{slug(names[0])}', f'{names[0]}{more}: {what.lower()}, {show(nom, "V")}', 'voltage', 'powered',
                     dict(quantity='voltage', nets=names, reference=self.name(self.gnd), instrument='multimeter'),
                     dict(min=lo, nom=nom, max=hi, unit='V'), 'calculated', text, note)


def resolve(limits, volts):
    """Limits that are written as a percentage of a rail follow the voltage of that rail."""
    base = limits.get('relative_to')
    if not base or volts.get(base) is None:
        return limits
    out, v = OrderedDict(limits), volts[base]
    if 'nom_pct' in limits or limits.get('min_pct', 1) <= 0 <= limits.get('max_pct', -1):
        out['nom'] = sig(v * (1 + limits.get('nom_pct', 0) / 100), 4)
    for k in ('min', 'max'):
        if k + '_pct' in limits:
            out[k] = sig(v * (1 + limits[k + '_pct'] / 100), 4)
    return out
