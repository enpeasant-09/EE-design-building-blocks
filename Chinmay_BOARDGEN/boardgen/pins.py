"""Processor pins: what each pin can do, and an exact search that assigns peripherals to pins."""
import re

from . import library

NATURAL = re.compile(r'(\d+)')


def natural(s):
    return [int(t) if t.isdigit() else t for t in NATURAL.split(s)]


STM = [(re.compile(r'^(SPI\d)_(SCK|MOSI|MISO)$'), 'SPI'), (re.compile(r'^(I2C\d)_(SCL|SDA)$'), 'I2C'),
       (re.compile(r'^(US?ART\d|LPUART\d)_(TX|RX)$'), 'UART'), (re.compile(r'^(FDCAN\d)_(TX|RX)$'), 'CAN')]


class Mcu:
    """caps: {(bus, unit, signal): [pins]}, plus lists of ADC, PWM and general pins."""

    def __init__(self, name, entry, block):
        m = entry['mcu']
        self.name, self.spec, self.caps, self.adc, self.pwm = name, m, {}, set(), set()
        self.timer = {}                       # pin -> timer channels, where two pins can share one channel
        rx = re.compile(m['pins'])
        self.pins = sorted((l for l in block.labels if rx.match(l) and l not in m['avoid']), key=natural)
        self.console = m.get('console')
        if m['family'] == 'stm32':
            self._stm32(block)
        elif m['family'] == 'rp2350':
            self._rp2350()
        else:
            for bus, sigs in (('SPI', ('SCK', 'MOSI', 'MISO')), ('I2C', ('SCL', 'SDA')), ('UART', ('TX', 'RX')), ('CAN', ('TX', 'RX'))):
                for unit in m['units'].get(bus, []):
                    for s in sigs:
                        self.caps[(bus, unit, s)] = list(self.pins)
            self.adc, self.pwm = set(m['adc']), set(self.pins)
        self.adc &= set(self.pins)
        self.weight = {p: 0 for p in self.pins}
        for (bus, _, _), pins in self.caps.items():
            for q in pins:
                self.weight[q] += 1
        for q in self.adc:
            self.weight[q] += 4

    def _stm32(self, block):
        # the capabilities come from the alternate functions in the KiCad symbol of the block
        table = library.lib_pins(library.sx.kid(block.tree, 'lib_symbols'))
        for net in block.nets:
            labels = net.labels & set(self.pins)
            for sym, num, _, _ in net.pins:
                for row in table.get(library.lib_name(sym), ()):
                    if row[2] != num or not row[8]:
                        continue
                    for label in labels:
                        for alt in row[8]:
                            base, _, pad = alt.partition(' ')
                            if pad and pad != f'({label})':
                                continue
                            for rx, bus in STM:
                                k = rx.match(base)
                                if k:
                                    self.caps.setdefault((bus, k[1], k[2]), []).append(label)
                            if re.match(r'^ADC\d_INP?\d+$', base):
                                self.adc.add(label)
                            if re.match(r'^TIM\d+_CH\d$', base):
                                self.pwm.add(label)
                                self.timer.setdefault(label, []).append(base)
        for k in self.caps:
            self.caps[k] = sorted(set(self.caps[k]), key=natural)

    def _rp2350(self):
        def pins(first, step):
            return [f'GPIO{n}' for n in range(first, 30, step) if f'GPIO{n}' in self.pins]
        # RP2350A bank 0 function table (same as RP2040 for F1 to F3)
        for unit, sig, nums in (('SPI0', 'MISO', (0, 4, 16, 20)), ('SPI0', 'SCK', (2, 6, 18, 22)), ('SPI0', 'MOSI', (3, 7, 19, 23)),
                                ('SPI1', 'MISO', (8, 12, 24, 28)), ('SPI1', 'SCK', (10, 14, 26)), ('SPI1', 'MOSI', (11, 15, 27)),
                                ('UART0', 'TX', (0, 12, 16, 28)), ('UART0', 'RX', (1, 13, 17, 29)),
                                ('UART1', 'TX', (4, 8, 20, 24)), ('UART1', 'RX', (5, 9, 21, 25))):
            self.caps[(unit.rstrip('01'), unit, sig)] = [f'GPIO{n}' for n in nums]
        for unit, sig, first in (('I2C0', 'SDA', 0), ('I2C0', 'SCL', 1), ('I2C1', 'SDA', 2), ('I2C1', 'SCL', 3)):
            self.caps[('I2C', unit, sig)] = pins(first, 4)
        self.adc = {'GPIO26', 'GPIO27', 'GPIO28', 'GPIO29'}
        self.pwm = set(self.pins)
        # 8 slices with two channels: GPIO0 and GPIO16 are the same output
        self.timer = {q: [f'PWM{int(q[4:]) // 2 % 8}_CH{"AB"[int(q[4:]) % 2]}'] for q in self.pins}

    def units(self, bus):
        u = sorted({k[1] for k in self.caps if k[0] == bus}, key=natural)
        if bus == 'UART' and self.console:
            u.append(self.console['unit'])
        return u


class NoFit(Exception):
    pass


def assign(mcu, requests, limit=8000):
    """requests: [(key, kind, signals)] with kind SPI, I2C, UART, CAN, adc, pwm, gpio or int.

    Returns {key: {'unit': unit, 'pins': {signal: pin}}}. The search backtracks, always visits the options in the
    same order and stops after ``limit`` steps. For each bus it looks at the 60 pin sets that block the fewest others.
    """
    for bus in ('SPI', 'I2C', 'UART', 'CAN'):
        need, have = sum(r[1] == bus for r in requests), len(mcu.units(bus))
        if need > have:
            raise NoFit(f'needs {need} {bus} port{"s" * (need > 1)}, has {have}')
    need, have = sum(r[1] == 'adc' for r in requests), len(mcu.adc)
    if need > have:
        raise NoFit(f'needs {need} analog inputs, has {have}')
    fixed_uart = 1 if mcu.console and any(r[1] == 'UART' for r in requests) else 0
    total = sum(len(r[2]) for r in requests) - 2 * fixed_uart
    if total > len(mcu.pins):
        raise NoFit(f'needs {total} pins, has {len(mcu.pins)}')

    used, units, result, steps = set(), set(), {}, [0]
    exti, failed = set(), set()

    def options(req):
        key, kind, sigs = req
        if kind in ('SPI', 'I2C', 'UART', 'CAN'):
            out = []
            for order, unit in enumerate(mcu.units(kind)):
                if (kind, unit) in units:
                    continue
                if kind == 'UART' and mcu.console and unit == mcu.console['unit']:
                    c = mcu.console
                    out.append((-1 if key.startswith('USB_UART') else 99, order, unit, {s: c[s.lower()] for s in sigs}))
                    continue
                combos = [{}]
                for s in sigs:
                    nxt = []
                    for c in combos:
                        for q in mcu.caps.get((kind, unit, s), ()):
                            if q not in used and q not in c.values():
                                nxt.append({**c, s: q})
                    nxt.sort(key=lambda c: (sum(mcu.weight[q] for q in c.values()), [natural(q) for q in c.values()]))
                    combos = nxt[:60]
                out += [(sum(mcu.weight[q] for q in c.values()), order, unit, c) for c in combos]
            out.sort(key=lambda o: (o[0], o[1], [natural(q) for q in o[3].values()]))
            return [(o[2], o[3]) for o in out]
        if kind == 'pwm' and mcu.timer:
            # one timer channel can drive only one signal. Signals of one block share a timer when that is possible
            mine = {r['unit'].split('_')[0] for k, r in result.items() if r['unit'] and k.split('/')[0] == key.split('/')[0]}
            out = [(bool(mine) and ch.split('_')[0] not in mine, mcu.weight[q], natural(q), natural(ch), ch, q)
                   for q in mcu.pwm if q not in used for ch in mcu.timer[q] if (kind, ch) not in units]
            return [(o[4], {sigs[0]: o[5]}) for o in sorted(out)]
        pool = mcu.adc if kind == 'adc' else mcu.pwm if kind == 'pwm' else mcu.pins
        free = [q for q in pool if q not in used]
        clash = (lambda q: natural(q)[-2] in exti) if kind == 'int' and mcu.spec['family'] == 'stm32' else (lambda q: False)
        free.sort(key=lambda q: (clash(q), mcu.weight[q], natural(q)))
        return [(None, {sigs[0]: q}) for q in free]

    rank = {'SPI': 0, 'I2C': 1, 'CAN': 0, 'UART': 2, 'adc': 3, 'pwm': 4, 'int': 5, 'gpio': 6}
    order = sorted(range(len(requests)), key=lambda i: (rank[requests[i][1]], i))

    def solve(todo):
        steps[0] += 1
        if steps[0] > limit:
            raise NoFit('no pin assignment found within the search limit')
        if not todo:
            return True
        # requests of one kind are alike: a set of taken pins that failed once fails in every order
        state = (frozenset(used), frozenset(units), tuple(sorted(requests[i][1] for i in todo)))
        if state in failed:
            return False
        # the bus or pin with the fewest options goes first
        best = None
        for i in todo:
            if best is not None and requests[i][1] in ('gpio', 'int') and best[0] <= 8:
                break
            o = options(requests[i])
            if not o:
                failed.add(state)
                return False
            if best is None or len(o) < best[0]:
                best = (len(o), i, o)
        _, i, opts = best
        key, kind, _ = requests[i]
        rest = [j for j in todo if j != i]
        if kind in ('gpio', 'int'):
            opts = opts[:1] if all(requests[j][1] in ('gpio', 'int') for j in rest) else opts
        for unit, chosen in opts:
            used.update(chosen.values())
            if unit:
                units.add((kind, unit))
            num = natural(next(iter(chosen.values())))[-2] if kind == 'int' else None
            fresh = num is not None and num not in exti
            if fresh:
                exti.add(num)
            result[key] = {'unit': unit, 'pins': chosen}
            if solve(rest):
                return True
            del result[key]
            used.difference_update(chosen.values())
            if unit:
                units.discard((kind, unit))
            if fresh:
                exti.discard(num)
        failed.add(state)
        return False

    if not solve(order):
        raise NoFit('the buses cannot all be placed on free pins')
    return {r[0]: result[r[0]] for r in requests}
