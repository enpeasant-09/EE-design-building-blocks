"""Regulator ratings, losses and the exhaustive power-tree search."""
import itertools
import re
from functools import lru_cache

from . import library

sx = library.sx
TJ_LIMIT = 115.0            # degC, 10 degrees below the 125 degC rating of every regulator in the catalogue
OBJECTIVE = {               # cost = watts * a + fitted parts * b + catalogue rank * c
    'balanced': (2.0, 0.10, 0.5),
    'efficiency': (10.0, 0.02, 0.1),
    'parts': (0.2, 0.40, 0.5),
}


class PowerError(Exception):
    pass


def vout_table(block):
    """The VOUT programming table printed on the block: [{'vout', 'top', 'bottom', 'l', 'vin_min', 'fitted'}]."""
    rows = {}
    for t in sx.kids(block.tree, 'text'):
        at = sx.kid(t, 'at')
        rows.setdefault(round(float(at[2]), 1), []).append((float(at[1]), str(t[1])))
    out, head = [], None
    for y in sorted(rows):
        cells = [c for _, c in sorted(rows[y])]
        if cells[0].startswith('VOUT') and len(cells) > 4:
            head = cells
            continue
        if head and len(cells) >= len(head) - 1 and re.fullmatch(r'\d+(\.\d+)?', cells[0]):
            r = dict(zip(head, cells))
            single = head[1] == 'RSET'
            vmin = next((r[h] for h in head if h.startswith('VIN min')), None)
            out.append({'vout': float(cells[0]), 'actual': float(cells[3]),
                        'top': None if single else cells[1], 'bottom': cells[1] if single else cells[2],
                        'l': next((r[h] for h in head if h.startswith('L ')), None),
                        'vin_min': float(re.match(r'[\d.]+', vmin)[0]) if vmin else None,
                        'fitted': any('FITTED' in c for c in cells)})
    return out


class Regulators:
    def __init__(self, catalog, avoid, prefer, ambient, margin_pct, mode):
        self.cat, self.ambient, self.margin = catalog, ambient, 1 + margin_pct / 100
        self.weights = OBJECTIVE[mode]
        self.names = [n for n in catalog.of('regulator') if catalog.available(n) and n not in avoid]
        self.prefer = prefer
        self.tables = {n: {r['vout']: r for r in vout_table(catalog.lib[n])} for n in self.names}
        self.evaluate = lru_cache(maxsize=None)(self._evaluate)
        self.best = lru_cache(maxsize=None)(self._best)

    def _evaluate(self, name, vmin, vnom, vmax, vout, amps):
        """(reason, None) when the regulator cannot do the job, else (None, figures)."""
        r = self.cat.entries[name]['reg']
        row = self.tables[name].get(vout)
        if row is None:
            return f'no {vout:g} V row in its VOUT table', None
        if vmax > r['vin'][1]:
            return f'input up to {vmax:g} V is above its {r["vin"][1]:g} V limit', None
        if amps * self.margin > r['iout']:
            return f'{amps:.2f} A plus margin is above its {r["iout"]:g} A rating', None
        if r['type'] == 'ldo':
            if vmin < vout + r['dropout']:
                return f'needs {vout + r["dropout"]:.2f} V in, gets {vmin:.2f} V', None
            iq = r['iq_ma'] / 1000
            loss, heat, iin = (vnom - vout) * amps + vnom * iq, (vmax - vout) * amps + vmax * iq, amps + iq
        else:
            need = max(r['vin'][0], row['vin_min'] or 0)
            if vmin < need:
                return f'needs {need:.1f} V in, gets {vmin:.2f} V', None
            on = vout / (vmax * r['fsw_khz'] * 1e3) * 1e9
            if on < r['ton_ns']:
                return f'on-time {on:.0f} ns at {vmax:g} V is below its {r["ton_ns"]} ns minimum', None

            def ic(v):
                d = vout / v
                return (1.4 * amps ** 2 * (d * r['rhs'] + (1 - d) * r['rls'])
                        + 0.5 * v * amps * r['tsw_ns'] * 1e-9 * r['fsw_khz'] * 1e3 + r['pq'])
            heat = max(ic(vmin), ic(vmax))
            loss = ic(vnom) + amps ** 2 * r['dcr']
            iin = (vout * amps + loss) / vnom
        tj = self.ambient + heat * r['theta']
        if tj > TJ_LIMIT:
            return f'junction would reach {tj:.0f} degC (limit {TJ_LIMIT:.0f})', None
        a, b, c = self.weights
        cost = loss * a + self.cat.parts(name) * b + self.cat.entries[name]['rank'] * c - (5 if name in self.prefer else 0)
        return None, {'block': name, 'loss': loss, 'tj': tj, 'iin': iin, 'cost': round(cost, 6)}

    def _best(self, vmin, vnom, vmax, vout, amps):
        good = [f for f in (self.evaluate(n, vmin, vnom, vmax, vout, amps)[1] for n in self.names) if f]
        return min(good, key=lambda f: (f['cost'], f['block'])) if good else None

    def reasons(self, vmin, vnom, vmax, vout, amps):
        return [{'block': n, 'why': self.evaluate(n, vmin, vnom, vmax, vout, amps)[0]} for n in self.names
                if self.evaluate(n, vmin, vnom, vmax, vout, amps)[0]]


def solve_tree(regs, vin, rails):
    """vin: dict name, vmin, vnom, vmax, imax_a. rails: {name: (volts, amps)}.

    Tries every way of feeding each rail from the input or from a higher rail and returns the cheapest tree.
    """
    order = sorted(rails, key=lambda n: (-rails[n][0], n))
    if len(order) > 7:
        raise PowerError(f'{len(order)} regulated rails. The search handles up to 7')
    best = None
    for pick in itertools.product(*[range(i + 1) for i in range(len(order))]):
        src = {n: (vin['name'] if k == 0 else order[k - 1]) for n, k in zip(order, pick)}
        load = {n: rails[n][1] for n in order}
        total, chosen, iin = 0.0, {}, vin.get('direct_a', 0.0)
        for n in reversed(order):                    # lowest voltage first, so that loads add up
            s = src[n]
            if s == vin['name']:
                v = (vin['vmin'], vin['vnom'], vin['vmax'])
            else:
                volts = rails[s][0]
                if volts <= rails[n][0]:
                    break
                v = (round(volts * 0.97, 4), volts, round(volts * 1.03, 4))
            f = regs.best(*v, rails[n][0], round(load[n], 5))
            if f is None:
                break
            chosen[n] = {**f, 'source': s, 'load': load[n], 'vin': v}
            total += f['cost']
            if s == vin['name']:
                iin += f['iin'] * vin['vnom'] / vin['vmin']
            else:
                load[s] += f['iin']
        else:
            if vin.get('imax_a') and iin > vin['imax_a']:
                continue
            k = (round(total, 6), pick)
            if best is None or k < best[0]:
                best = (k, chosen, iin)
    if best is None:
        why = []
        for n in order:
            volts, amps = rails[n]
            direct = regs.best(vin['vmin'], vin['vnom'], vin['vmax'], volts, round(amps, 5))
            if direct is None:
                rs = regs.reasons(vin['vmin'], vin['vnom'], vin['vmax'], volts, round(amps, 5))
                why.append(f'{n} at {amps:.2f} A from {vin["vmin"]:g} to {vin["vmax"]:g} V:')
                if rs and all('VOUT table' in r['why'] for r in rs):
                    rs = []
                    why.append(f'no regulator block in the library can be set to {volts:g} V. Add one, or take this supply from a block that makes it')
                    continue
                why += [f'{r["block"]}: {r["why"]}' for r in rs] or ['no regulator block in the library']
        if not why:
            why.append(f'the input current would be above the {vin["imax_a"]:g} A limit of the input')
        raise PowerError('No regulator in the library fits the supplies | ' + ' | '.join(why))
    return {'rails': best[1], 'input_a': best[2], 'cost': best[0][0], 'order': order}
