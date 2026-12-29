"""Turns a parsed form into a complete plan: blocks, nets, rails, pins and connectors. No randomness, no model."""
import heapq
import math
import re
from collections import OrderedDict

from . import pins as pinlib
from .power import PowerError, Regulators, solve_tree
from .form import PIN, rail_name


class PlanError(Exception):
    def __init__(self, message, details=()):
        self.details = list(details)
        super().__init__(message)


SHORT = {'processor': 'MCU', 'can': 'CAN', 'rs485': 'RS485_', 'ethernet': 'ETH', 'usb_uart': 'USB_UART', 'lora': 'LORA',
         'lorawan': 'LORAWAN', 'fsk_radio': 'FSK', 'gnss': 'GNSS', 'ble_module': 'BLE', 'zigbee_module': 'ZIGBEE', 'uwb': 'UWB',
         'nfc_tag': 'NFC', 'eeprom': 'EEPROM', 'nor_flash': 'NOR', 'nand_flash': 'NAND', 'rtc': 'RTC', 'watchdog': 'WDT',
         'adc': 'ADC', 'voltage_input': 'VIN_SENSE', 'loop_4_20ma': 'LOOP', 'thermocouple': 'TC', 'rtd': 'RTD', 'bridge': 'BRIDGE',
         'current_high_side': 'ISENSE_HI', 'current_low_side': 'ISENSE_LO', 'photodiode': 'PHOTO', 'metering_adc': 'METER',
         'low_side_switch': 'LSW', 'high_side_switch': 'HSW', 'h_bridge': 'HBRIDGE', 'gate_driver': 'GATE', 'i2c_header': 'HDR_I2C',
         'uart_header': 'HDR_UART', 'spi_header': 'HDR_SPI', 'gpio_header': 'HDR_GPIO', 'adc_header': 'HDR_AIN'}
KIND = {'in': 'int', 'out': 'gpio', 'od': 'gpio', 'io': 'gpio', 'pwm': 'pwm'}
SPI, I2C, UART, CAN = ('SCK', 'MOSI', 'MISO'), ('SCL', 'SDA'), ('TX', 'RX'), ('TX', 'RX')


NEW_RAIL = 2          # cost of one more supply on the board, on the same scale as the catalogue ranks


def place_supply(s, where, rails, vin):
    """Net that feeds one supply pin of a block: 'input', the name of a rail in {name: volts}, or None when no net suits it.

    Also returns the limits after the load voltage from the form is applied, and what stops the load from using the input.
    """
    want = where.get('load_v') if s.get('prefer') == 'input' else None
    in_ok, clash = s['min'] <= vin['vmin'] and vin['vmax'] <= s['max'], False
    if want is not None:
        # the load says what it needs: the input or a rail within 5 % of it, otherwise a new rail
        close = abs(vin['vnom'] - want) <= 0.05 * want
        in_ok, clash = close, close and not in_ok
        s = {**s, 'nom': want, 'min': max(s['min'], want * 0.92), 'max': min(s['max'], want * 1.08)}
    fits = sorted((abs(v - s['nom']), n) for n, v in rails.items()
                  if s['min'] <= v * 0.97 + 1e-9 and v * 1.03 <= s['max'] + 1e-9 or v == s['nom'])
    if s.get('prefer') == 'input' and in_ok:
        return 'input', s, clash
    if fits and (not in_ok or fits[0][0] <= abs(vin['vnom'] - s['nom'])):
        return fits[0][1], s, clash
    return 'input' if in_ok else None, s, clash


def e96_below(r):
    """Largest E96 value that is not above r, as text: 296842 -> 294k."""
    e = math.floor(math.log10(r) + 1e-12) - 2
    k = next(k for k in range(95, -1, -1) if round(100 * 10 ** (k / 96)) <= r / 10 ** e + 1e-9)
    v = round(100 * 10 ** (k / 96)) * 10.0 ** e
    return f'{v / 1000:g}k' if v >= 1000 else f'{v:g}R'


class Instance:
    def __init__(self, name, block, entry, where=None):
        self.name, self.block, self.entry, self.where = name, block, entry or {}, where or {}
        self.nets = OrderedDict()          # block label or supply -> board net
        self.vout = self.scale = None
        self.fit_pullups = set()

    @property
    def virtual(self):
        return bool(self.entry.get('virtual'))


def clean(label):
    s = label.replace('~{', 'N_').replace('}', '').replace('#', '_N').replace('+', '_P')
    return re.sub(r'[^A-Za-z0-9_]', '_', s)


def suffix(label):
    """CANFD_INT_N -> INT_N: the block's own prefix is dropped, the instance name takes its place."""
    head, sep, tail = clean(label).partition('_')
    return tail if sep and tail else head


def meets(entry, where, spec):
    for k, v in where.items():
        have, op = entry.get('params', {}).get(k), spec['params'][k]['op']
        name = spec['params'][k]['label'].lower()
        if op == 'supply':
            s = next((x for x in entry.get('supply', {}).values() if x.get('prefer') == 'input'), None)
            if s and not s['min'] <= v <= s['max']:
                return f'{spec["params"][k]["label"]}: {v:g} V is outside {s["min"]:g} to {s["max"]:g} V'
        elif op == 'flag':
            if not have:
                return f'has no {name}' if not name.startswith('can fd') else 'has no CAN FD'
        elif op == '>=':
            if have is None or have < v:
                return f'{spec["params"][k]["label"]}: needs {v:g}, has {have if have is not None else "none"}'
        elif have != v:
            return f'{spec["params"][k]["label"]}: is {have}, not {v}'
    return None


class Planner:
    def __init__(self, catalog, form):
        self.cat, self.form = catalog, form
        self.avoid = set(form['preferences']['avoid'])
        self.prefer = set(form['preferences']['prefer'])
        self.decisions, self.actions, self.warnings = [], [], []
        # a board with its own supply must know when a USB host is plugged in
        self.sense = form['power']['input']['type'] != 'usb_c'

    # --- candidates -------------------------------------------------------------------------------------------
    def cost(self, name):
        return round(self.cat.cost(name) - (100 if name in self.prefer else 0), 4)

    def candidates(self, fid, where, use=None):
        spec, good, bad = self.cat.functions[fid], [], []
        for n in self.cat.of(fid):
            why = None
            if use and n != use:
                why = f'the form asks for {use}'
            elif not self.cat.available(n):
                why = 'the block is not in the library folder'
            elif n in self.avoid:
                why = 'on the avoid list'
            else:
                why = meets(self.cat.entries[n], where, spec)
            (bad.append({'block': n, 'why': why}) if why else good.append(n))
        good.sort(key=lambda n: (self.cost(n), n))
        return good, bad

    def pick_one(self, fid, where=None):
        good, bad = self.candidates(fid, where or {})
        if not good:
            raise PlanError(f'No block in the library can be the {self.cat.functions[fid]["label"].lower()}', [f'{b["block"]}: {b["why"]}' for b in bad])
        self.decisions.append({'function': self.cat.functions[fid]['label'], 'where': where or {}, 'chosen': good[0],
                               'others': [{'block': n, 'why': f'cost {self.cost(n):g} against {self.cost(good[0]):g}'} for n in good[1:]] + bad})
        return good[0]

    # --- host connections -------------------------------------------------------------------------------------
    def host_requests(self, picks):
        """picks: [(instance name, function, block)]. Returns pin requests and the bus map, or raises NoFit."""
        req, bus = [], {}
        ent = self.cat.entries
        spi = [n for n, _, b in picks if 'spi' in ent[b].get('host', {})]
        if spi:
            req.append(('SPI', 'SPI', SPI))
        i2c_used = []
        for n, _, b in picks:
            i2c = ent[b].get('host', {}).get('i2c')
            if not i2c:
                continue
            for k in range(len(i2c_used) + 1):
                if k == len(i2c_used):
                    i2c_used.append(set())
                if not i2c_used[k] & set(i2c['addr']):
                    i2c_used[k] |= set(i2c['addr'])
                    bus[n] = f'I2C{k}'
                    break
        req += [(f'I2C{k}', 'I2C', I2C) for k in range(len(i2c_used))]
        chans = [n for n, _, b in picks for _ in ent[b].get('adc', {}).get('channels', [])]
        for n, _, b in picks:
            h = ent[b].get('host', {})
            for kind, sigs in (('can', CAN), ('uart', UART)):
                if kind in h:
                    req.append((n, kind.upper(), sigs))
            if 'cs' in h:
                req.append((f'{n}/{h["cs"]}', 'gpio', ('x',)))
            for label, k in h.get('gpio', {}).items():
                req.append((f'{n}/{label}', KIND[k], ('x',)))
        if self.usb_detect:
            req.append(('USB/detect', 'int', ('x',)))
        signals = [(n, l) for n, _, b in picks for l in ent[b].get('analog', {}).get('out', [])]
        for n, l in signals[len(chans):]:
            req.append((f'{n}/{l}', 'adc', ('x',)))
        for x in self.form['extra_blocks']:
            req += [(f'extra {x["name"]}/{port}', PIN[net], ('x',)) for port, net in x['connect'].items() if net in PIN]
        return req, bus

    def choose(self):
        """The VBUS detect pin is useful, but not worth a larger processor or an external controller."""
        start, first, error = list(self.decisions), None, None
        try:
            first = self._choose()
        except PlanError as e:
            error = e
        if not getattr(self, 'usb_detect', False):
            if error:
                raise error
            return first[1:]
        kept, self.sense, self.decisions = self.decisions, False, start
        try:
            second = self._choose()
        except PlanError as e:
            raise error or e from None
        if first and first[0] <= second[0] + 2:
            self.sense = self.usb_detect = True
            self.decisions = kept
            return first[1:]
        self.warnings.append('USB1: VBUS detection is not connected, because that pin would need a larger processor or one more chip. '
                             'Remove one spare pin from the form to get it. Without it, the board can feed D+ while no USB host is there.')
        return second[1:]

    def _choose(self):
        """Processor and block for every function, at the lowest total cost that has a valid pin assignment."""
        funcs, wanted = [f for f in self.form['functions'] if f['id'] not in ('processor', 'usb_device')], []
        proc = next((f for f in self.form['functions'] if f['id'] == 'processor'), None)
        self.usb_device = any(f['id'] == 'usb_device' for f in self.form['functions'])
        if self.usb_device and proc is None:
            raise PlanError('A USB device port needs a processor')
        port = self.candidates('usb_port', {})[0][:1]
        self.usb_detect = bool(self.usb_device and self.sense and port and 'detect' in self.cat.entries[port[0]]['usb'])
        number = {}
        for f in funcs:
            good, bad = self.candidates(f['id'], f['where'], f['use'])
            if not good:
                raise PlanError(f'No block in the library meets the requirement "{self.cat.functions[f["id"]]["label"]}" {f["where"] or ""}'.strip(),
                                [f'{b["block"]}: {b["why"]}' for b in bad])
            # one candidate for each way of connecting to the processor and each need for a new supply: the others can only cost more
            kinds = OrderedDict()
            for n in good:
                h = self.cat.entries[n].get('host', {})
                kinds.setdefault((tuple(k for k in ('can', 'spi', 'i2c', 'uart') if k in h), tuple(self.new_rails([(n, f['where'])]))), n)
            for _ in range(f['count']):
                number[f['id']] = number.get(f['id'], 0) + 1
                wanted.append((SHORT[f['id']] + str(number[f['id']]), f, list(kinds.values()), good, bad))
        if proc is None:
            _, picks, req, _ = self._fit(None, wanted)
            self._record(wanted, picks)
            return 0, None, picks, None, req
        good, bad = self.candidates('processor', proc['where'], proc['use'])
        results, notes = [], list(bad)
        if not good:
            raise PlanError('No processor block in the library meets the requirement', [f'{b["block"]}: {b["why"]}' for b in bad])
        for name in good:
            m = pinlib.Mcu(name, self.cat.entries[name], self.cat.lib[name])
            found = self._fit(m, wanted)
            if isinstance(found, str):
                notes.append({'block': name, 'why': found})
            else:
                results.append((round(self.cost(name) + found[0], 4), name, m, found))
        if not results:
            raise PlanError('No processor in the library has the pins and ports for this board', [f'{b["block"]}: {b["why"]}' for b in notes])
        results.sort(key=lambda r: (r[0], r[1]))
        total, name, m, (_, picks, req, fit) = results[0]
        notes = [{'block': r[1], 'why': f'total cost {r[0]:g} against {total:g}'} for r in results[1:]] + notes
        self.decisions.append({'function': 'Processor', 'where': proc['where'], 'chosen': name, 'others': notes})
        self._record(wanted, picks, name)
        return total, m, picks, fit, req

    def new_rails(self, blocks):
        """Names of the supplies that these blocks add to the board: blocks = [(block, what the form asks of it)]."""
        pw = self.form['power']
        rails, new = {r['name']: r['voltage'] for r in pw['rails']}, []
        for b, where in blocks:
            for s in self.cat.entries[b].get('supply', {}).values():
                net, s, _ = place_supply(s, where, rails, pw['input'])
                if net is None:
                    new.append(rail_name(s['nom']))
                    rails[new[-1]] = s['nom']
        return new

    def _record(self, wanted, picks, mcu=None):
        blocks = ([(mcu, {})] if mcu else []) + [(p[2], w[1]['where']) for w, p in zip(wanted, picks)]
        now, at = self.new_rails(blocks), len(blocks) - len(wanted)
        for k, ((inst, f, _, good, bad), (_, _, b)) in enumerate(zip(wanted, picks)):
            others = []
            for n in good:
                if n == b:
                    continue
                swap = self.new_rails(blocks[:at + k] + [(n, f['where'])] + blocks[at + k + 1:])
                ours, theirs = self.cost(b), round(self.cost(n) + NEW_RAIL * (len(swap) - len(now)), 4)
                more = [r for r in swap if r not in now]
                others.append({'block': n, 'why': 'the processor has no free port for it' if theirs < ours else
                               f'cost {theirs:g} against {ours:g}' + (f', with the {" and ".join(more)} {"supply" if len(more) == 1 else "supplies"} that it would add' if more else '')})
            self.decisions.append({'function': f'{self.cat.functions[f["id"]]["label"]} ({inst})', 'where': f['where'], 'chosen': b, 'others': others + bad})

    def _fit(self, m, wanted):
        """Cheapest combination of blocks that fits this processor: (cost, picks, requests, assignment) or a reason."""
        first, best = tuple(0 for _ in wanted), None

        def total(ix):
            return round(sum(self.cost(w[2][i]) for w, i in zip(wanted, ix)), 4)
        heap, seen, why, tried = [(total(first), first)], {first}, None, 0
        while heap and tried < 400:
            c, ix = heapq.heappop(heap)
            if best and c >= best[0]:
                break                          # block costs only rise from here, and supplies never make a set cheaper
            tried += 1
            picks = [(w[0], w[1]['id'], w[2][i]) for w, i in zip(wanted, ix)]
            c = round(c + NEW_RAIL * len(self.new_rails(([(m.name, {})] if m else []) + [(p[2], w[1]['where']) for w, p in zip(wanted, picks)])), 4)
            try:
                fd = m and [w[0] for w, p in zip(wanted, picks) if w[1]['where'].get('fd') and 'can' in self.cat.entries[p[2]].get('host', {})]
                if fd and not m.spec.get('can_fd'):
                    raise pinlib.NoFit('its CAN controller has no CAN FD')
                if not best or c < best[0]:
                    req = self.host_requests(picks)
                    best = c, picks, req, m and pinlib.assign(m, req[0])
            except pinlib.NoFit as e:
                why = why or str(e)
            for k, w in enumerate(wanted):
                if ix[k] + 1 < len(w[2]):
                    nx = ix[:k] + (ix[k] + 1,) + ix[k + 1:]
                    if nx not in seen:
                        seen.add(nx)
                        heapq.heappush(heap, (total(nx), nx))
        return best or why

    # --- the plan ---------------------------------------------------------------------------------------------
    def plan(self):
        try:
            return self._plan()
        except PowerError as e:
            head, *rest = str(e).split(' | ')
            raise PlanError(head, rest) from None

    def _plan(self):
        form = self.form
        try:
            mcu, picks, fit, (req, busmap) = self.choose()
        except PlanError as e:
            ids = [f['id'] for f in form['functions']]
            if 'adc' not in ids and any('analog inputs' in d for d in e.details):
                # more analog signals than pins: add the cheapest external ADC and try again
                self.decisions, extra = [], {'id': 'adc', 'count': 1, 'where': {}, 'use': None}
                order = list(self.cat.functions)
                form['functions'] = sorted(form['functions'] + [extra], key=lambda f: order.index(f['id']))
                try:
                    mcu, picks, fit, (req, busmap) = self.choose()
                except PlanError:
                    raise e from None
                self.warnings.append('No processor in the library has enough analog pins, so an external ADC was added.')
            else:
                raise
        self.mcu, self.fit = mcu, fit
        ent = self.cat.entries
        where = {}
        cnt = {}
        for f in form['functions']:
            for _ in range(f['count'] if f['id'] in SHORT else 0):
                cnt[f['id']] = cnt.get(f['id'], 0) + 1
                where[SHORT[f['id']] + str(cnt[f['id']])] = f['where']
        inst = OrderedDict()
        if mcu:
            inst['MCU'] = Instance('MCU', mcu.name, ent[mcu.name])
        for n, fid, b in picks:
            inst[n] = Instance(n, b, ent[b], where.get(n))
        self.inst, self.connectors, self.pinmap = inst, [], []
        self._connect_host(picks, req, busmap)
        self._connect_analog(picks)
        self._connect_usb()
        for i in list(inst.values()):
            for l in i.entry.get('ground', []):
                i.nets[l] = 'GND'
        self._extras()
        self._field()
        self._power()
        self._single_use_rails()
        self._ranges()
        self._pullups()
        for i in inst.values():
            for a in i.entry.get('actions', []):
                self.actions.append(f'{i.name}: {a}')
        return self

    def pin(self, key, sig, net, note):
        """Connects one processor pin, or one pin of the host header on a board without a processor."""
        if self.mcu:
            f = self.fit[key]
            p = f['pins'][sig]
            self.inst['MCU'].nets[p] = net
            self.pinmap.append({'pin': p, 'net': net, 'use': note + (f' ({f["unit"]} {sig})'.replace(' x)', ')') if f['unit'] else '')})
        else:
            self.pinmap.append({'pin': '', 'net': net, 'use': note})

    def _connect_host(self, picks, req, busmap):
        kinds = {r[0]: r for r in req}
        unit = {}
        for k in kinds:
            if kinds[k][1] in ('SPI', 'I2C'):
                unit[k] = (self.fit[k]['unit'] if self.mcu else k)
                if self.mcu and self.mcu.spec['family'] == 'matrix':
                    unit[k] = k if k != 'SPI' else 'SPI0'
                for s in kinds[k][2]:
                    self.pin(k, s, f'{unit[k]}_{s}', f'{unit[k]} bus')
        self.i2c = {}
        for n, fid, b in picks:
            i, h = self.inst[n], self.cat.entries[b].get('host', {})
            for s in SPI:
                if s.lower() in h.get('spi', {}):
                    i.nets[h['spi'][s.lower()]] = f'{unit["SPI"]}_{s}'
            if 'i2c' in h:
                u = unit[busmap[n]]
                self.i2c.setdefault(u, []).append(n)
                i.nets[h['i2c']['scl']], i.nets[h['i2c']['sda']] = f'{u}_SCL', f'{u}_SDA'
            for kind in ('can', 'uart'):
                if kind in h:
                    for s in ('TX', 'RX'):
                        i.nets[h[kind][s.lower()]] = f'{n}_{s}'
                        self.pin(n, s, f'{n}_{s}', f'{n} {kind.upper()}')
            if 'cs' in h:
                net = f'{n}_CS_N'
                i.nets[h['cs']] = net
                self.pin(f'{n}/{h["cs"]}', 'x', net, f'{n} chip select')
            for label, k in h.get('gpio', {}).items():
                net = f'{n}_{suffix(label)}' if 'merge' not in i.entry else n.replace('HDR_', '')
                i.nets[label] = net
                self.pin(f'{n}/{label}', 'x', net, f'{n} ' + {'in': 'input', 'out': 'output', 'od': 'open-drain output', 'pwm': 'timer output', 'io': 'general pin'}[k])
            for a, c in h.get('tie', {}).items():
                i.nets[a] = i.nets[c]
            if 'reset' in h:
                i.nets[h['reset']] = 'NRST'
                if self.mcu:
                    self.inst['MCU'].nets[self.mcu.spec['reset']] = 'NRST'
                else:
                    self.pinmap.append({'pin': '', 'net': 'NRST', 'use': 'reset'})

    def _connect_analog(self, picks):
        chans = [(n, l) for n, _, b in picks for l in self.cat.entries[b].get('adc', {}).get('channels', [])]
        self.spare_channels = []
        signals = [(n, l) for n, _, b in picks for l in self.cat.entries[b].get('analog', {}).get('out', [])]
        for k, (n, l) in enumerate(signals):
            net = f'{n}_{suffix(l)}' if 'merge' not in self.inst[n].entry else n.replace('HDR_', '')
            self.inst[n].nets[l] = net
            if k < len(chans):
                a, c = chans[k]
                self.inst[a].nets[c] = net
                self.pinmap.append({'pin': f'{a} {c}', 'net': net, 'use': f'{n} analog signal'})
            else:
                self.pin(f'{n}/{l}', 'x', net, f'{n} analog signal')
                top = self.cat.entries[self.inst[n].block]['analog'].get('max_v')
                if self.mcu and top and top > self.mcu.spec['adc_max_v'] + 1e-9:
                    self.warnings.append(f'{net} can reach {top:g} V, but the ADC of {self.mcu.name} reads only to {self.mcu.spec["adc_max_v"]:g} V.')
        for a, c in chans[len(signals):]:
            net = f'{a}_{suffix(c)}'
            self.inst[a].nets[c] = net
            self.spare_channels.append((a, net))
        users = [i for i in self.inst.values() if 'vref' in i.entry.get('analog', {})]
        if users:
            b = self.pick_one('vref_mid')
            v = self.inst['VREF_MID'] = Instance('VREF_MID', b, self.cat.entries[b])
            v.nets[v.entry['vref']] = 'VREF_MID'
            for i in users:
                i.nets[i.entry['analog']['vref']] = 'VREF_MID'

    def _connect_usb(self):
        usb_in = self.form['power']['input']['type'] == 'usb_c'
        users = []
        if self.usb_device:
            m = self.mcu.spec['usb']
            users.append((self.inst['MCU'], {'dp': m['dp'], 'dm': m['dm'], 'vbus': m.get('vbus')}))
        users += [(i, i.entry['needs_usb']) for i in list(self.inst.values()) if 'needs_usb' in i.entry]
        if not users and not usb_in:
            return
        b = self.pick_one('usb_port')
        for k in range(max(1, len(users))):
            n = f'USB{k + 1}'
            p = self.inst[n] = Instance(n, b, self.cat.entries[b])
            u = p.entry['usb']
            vbus = 'VBUS' if usb_in and k == 0 else f'{n}_VBUS'
            p.nets[u['vbus']] = vbus
            if k < len(users):
                i, ports = users[k]
                for a, net in (('dp', f'{n}_D_P'), ('dm', f'{n}_D_N')):
                    p.nets[u[a]] = net
                    i.nets[ports[a]] = net
                if i.name == 'MCU' and self.usb_detect:
                    p.nets[u['detect']] = f'{n}_VBUS_DET_N'
                    self.pin('USB/detect', 'x', f'{n}_VBUS_DET_N', f'{n} VBUS detect, low when a host is plugged in')
                    self.actions.append(f'{n}: Turn on the internal pull-up of the VBUS detect pin, and enable the USB pull-up only while it reads low.')
                if ports.get('vbus'):
                    i.nets[ports['vbus']] = vbus

    def _extras(self):
        known = {n.upper() for n in self.inst} | {'CONNECTORS', 'INPUT', 'OPTIMIZATIONS'}      # file names on Windows ignore case
        for x in self.form['extra_blocks']:
            name = x['name'] if x['name'].upper() not in known and not x['name'].upper().startswith('REG_') else x['name'] + '_X'
            i = self.inst[name] = Instance(name, x['block'], {})
            for port, net in x['connect'].items():
                i.nets[port] = net if net not in PIN else f'{name}_{suffix(port)}'
                if net in PIN:
                    self.pin(f'extra {x["name"]}/{port}', 'x', i.nets[port], f'{name} {port}')
            i.extra, i.load = True, x['load_ma']

    def _field(self):
        merged = OrderedDict()
        for i in self.inst.values():
            f = i.entry.get('field')
            if not f:
                continue
            rows = []
            for title, label in f['pins']:
                if label == 'GND':
                    rows.append((title, 'GND'))
                else:
                    net = i.nets.setdefault(label, f'{i.name}_{suffix(label)}' if label not in i.entry.get('supply', {}) else None)
                    rows.append((title, (i, label) if net is None else net))
            if 'merge' in i.entry:
                merged.setdefault(i.entry['merge'], (f, []))[1].extend((net, net) for _, net in rows)
            else:
                self.connectors.append({'name': i.name, 'title': f'{f["title"]} ({i.name})', 'style': f['style'], 'pins': rows})
        for title, (f, rows) in merged.items():
            for k in range(0, len(rows), 19):
                self.connectors.append({'name': clean(title), 'title': title, 'style': f['style'], 'pins': rows[k:k + 19] + [('GND', 'GND')]})
        groups = OrderedDict()
        for a, net in self.spare_channels:
            groups.setdefault(a, []).append((net, net))
        for a, rows in groups.items():
            self.connectors.append({'name': a, 'title': f'Spare inputs ({a})', 'style': 'header', 'pins': rows + [('GND', 'GND')]})
        if not self.mcu and self.pinmap:
            rows = list(OrderedDict((p['net'], p['net']) for p in self.pinmap if not p['pin']).items())
            for k in range(0, len(rows), 19):
                self.connectors.append({'name': 'HOST', 'title': 'Host processor', 'style': 'header', 'pins': rows[k:k + 19] + [('GND', 'GND')]})

    # --- supplies ---------------------------------------------------------------------------------------------
    def _power(self):
        pw = self.form['power']
        vin = pw['input']
        vname = 'VBUS' if vin['type'] == 'usb_c' else 'VIN'
        rails = OrderedDict((r['name'], {'volts': r['voltage'], 'ma': r['extra_load_ma'], 'why': 'asked for in the form', 'loads': []}) for r in pw['rails'])
        for r in rails.values():
            if r['ma']:
                r['loads'].append(('other loads from the form', r['ma']))
        direct = []
        for i in self.inst.values():
            for port, s in i.entry.get('supply', {}).items():
                ma = s['ma']
                asked = s
                if 'load_param' in s:
                    amps = i.where.get(s['load_param'])
                    if amps is None:
                        self.warnings.append(f'{i.name}: no load current given, so it is not in the power budget.')
                    ma = 1000 * (amps or 0)
                net, s, clash = place_supply(s, i.where, {n: r['volts'] for n, r in rails.items()}, vin)
                if clash:
                    raise PlanError(f'{i.name}: the {i.where["load_v"]:g} V load would run from the input, which goes from {vin["vmin"]:g} to {vin["vmax"]:g} V, '
                                    f'but {i.block} allows {asked["min"]:g} to {asked["max"]:g} V', ['Narrow the input range, or choose another load voltage.'])
                if net == 'input':
                    net = vname
                elif net is None:
                    net = rail_name(s['nom'])
                    if net in rails:
                        raise PlanError(f'{i.name} needs {s["nom"]:g} V, but a rail named {net} has {rails[net]["volts"]:g} V')
                    rails[net] = {'volts': s['nom'], 'ma': 0, 'why': f'needed by {i.name}', 'loads': [],
                                  'note': f'{net} was added for {i.name}: {i.block} allows {s["min"]:g} to {s["max"]:g} V, the input goes from {vin["vmin"]:g} to {vin["vmax"]:g} V'}
                if s.get('prefer') == 'input' and i.where.get('load_v') is None and net != vname:
                    self.warnings.append(f'{i.name}: no load voltage given and the input range does not suit {i.block}, so it runs from {net}.')
                i.nets[port] = net
                if net == vname:
                    direct.append((i.name, ma))
                else:
                    rails[net]['ma'] += ma
                    rails[net]['loads'].append((i.name, ma))
        for i in self.inst.values():
            if not getattr(i, 'extra', False):
                continue
            # the form gives the current of an extra block. Without it, the catalogue may know the block
            known = {**{p: s['ma'] for p, s in self.cat.entries.get(i.block, {}).get('supply', {}).items()}, **i.load}
            by, open_ = OrderedDict(), []
            for p in sorted(set(self.cat.lib[i.block].supplies) - {'GND'}):
                net = i.nets.get(p)
                if net != vname and net not in rails:
                    continue                                  # another block makes this supply
                if p in known:
                    by[net] = by.get(net, 0) + known[p]
                else:
                    open_.append(f'{p} ({net})')
            for net, ma in by.items():
                if net == vname:
                    direct.append((i.name, ma))
                else:
                    rails[net]['ma'] += ma
                    rails[net]['loads'].append((i.name, ma))
            if open_:
                self.warnings.append(f'{i.name}: The current from {", ".join(open_)} is not known, so it is not in the power budget. Give it in the form as the load of this block.')
        for c in self.connectors:
            c['pins'] = [(t, n[0].nets[n[1]] if isinstance(n, tuple) else n) for t, n in c['pins']]
        regs = Regulators(self.cat, self.avoid, self.prefer, self.form['environment']['ambient_max_c'], pw['margin_pct'], pw['optimise_for'])
        inp = {'name': vname, 'vmin': vin['vmin'], 'vnom': vin['vnom'], 'vmax': vin['vmax'], 'imax_a': vin.get('imax_a'),
               'direct_a': sum(ma for _, ma in direct) / 1000}
        notes = {n: r.pop('note') for n, r in rails.items() if 'note' in r}
        try:
            tree = solve_tree(regs, inp, {n: (r['volts'], r['ma'] / 1000) for n, r in rails.items()})
        except PowerError as e:
            text = str(e)
            raise PowerError(' | '.join([text.split(' | ')[0]] + [t for n, t in notes.items() if f'{n} at ' in text] + text.split(' | ')[1:])) from None
        if inp['imax_a'] and tree['input_a'] > inp['imax_a']:
            raise PlanError(f'The board draws {tree["input_a"]:.2f} A, above the {inp["imax_a"]:g} A limit of the input')
        self.rails, self.input = rails, {**inp, 'direct': direct, 'amps': tree['input_a']}
        for n in tree['order']:
            t = tree['rails'][n]
            rails[n].update(t)
            i = self.inst['REG_' + clean(n).strip('_').removeprefix('P')] = Instance('REG_' + clean(n).strip('_').removeprefix('P'), t['block'], self.cat.entries[t['block']])
            r = i.entry['reg']
            i.nets[r['in']], i.nets[r['out']], i.vout = t['source'], n, rails[n]['volts']
            vmin, vnom, vmax = t['vin']
            ok = [x for x in (regs.evaluate(b, vmin, vnom, vmax, rails[n]['volts'], round(t['load'], 5))[1] for b in regs.names) if x and x['block'] != t['block']]
            self.decisions.append({'function': f'Regulator for {n}', 'chosen': t['block'],
                                   'where': {'from': t['source'], 'volts': rails[n]['volts'], 'amps': round(t['load'], 3)},
                                   'others': [{'block': x['block'], 'why': f'cost {x["cost"]:.2f} against {t["cost"]:.2f}'} for x in sorted(ok, key=lambda x: (x['cost'], x['block']))]
                                   + regs.reasons(vmin, vnom, vmax, rails[n]['volts'], round(t['load'], 5))})
        if vin['type'] == 'dc':
            raw = vname
            if vin['reverse_protection']:
                amps = max(tree['input_a'], vin.get('imax_a') or 0)
                b = self.pick_one('reverse_protection', {'volts': vin['vmax'], 'amps': round(amps, 3)})
                p = self.inst['INPUT'] = Instance('INPUT', b, self.cat.entries[b])
                if vin['vmin'] < p.entry['protect']['vmin']:
                    raise PlanError(f'{b} needs at least {p.entry["protect"]["vmin"]} V, the input goes down to {vin["vmin"]:g} V')
                raw = 'VIN_RAW'
                p.nets[p.entry['protect']['in']], p.nets[p.entry['protect']['out']] = raw, vname
            self.connectors.insert(0, {'name': 'POWER', 'title': 'Power input', 'style': 'terminal', 'pins': [('V+', raw), ('GND', 'GND')]})
            what = 'fuse' if vin['reverse_protection'] else 'fuse or surge protection'
            self.actions.append(f'POWER: No {what} was placed at the input. Add it if the {vin["vnom"]:g} V source is not already protected.')
            self.sources = [raw]
        else:
            self.sources = [vname]
            for i in self.inst.values():
                self.actions += [f'{i.name}: {a}' for a in i.entry.get('actions_powered', [])]
        # extra blocks may use only nets that exist, apart from nets that they share with each other
        nets = {}
        for i in self.inst.values():
            for net in set(i.nets.values()):
                nets.setdefault(net, []).append(i.name)
        for c in self.connectors:
            for _, net in c['pins']:
                nets.setdefault(net, []).append('connector')
        for i in self.inst.values():
            if getattr(i, 'extra', False):
                for port, net in i.nets.items():
                    if len(nets[net]) < 2 and net != 'GND':
                        self.warnings.append(f'{i.name}: net {net} on port {port} connects to nothing else.')

    def _single_use_rails(self):
        """Says so when a whole supply is there for one kind of block, because another block or another form could save it."""
        asked = {r['name'] for r in self.form['power']['rails']}
        for n, r in self.rails.items():
            users = [self.inst[x] for x, _ in r['loads'] if x in self.inst]
            if n in asked or not users or any(u.where.get('load_v') == r['volts'] for u in users) or len({u.block for u in users}) > 1:
                continue
            names = list(OrderedDict((u.name, 1) for u in users))
            fid = users[0].entry.get('function')
            r['why'] = f'needed only by {" and ".join(names)}'
            text = f'{n}: This supply is there only for {" and ".join(names)} ({r["ma"]:g} mA). It adds {self.cat.parts(r["block"])} parts.'
            if fid in self.cat.functions and fid != 'processor':
                keep = [(i.block, i.where) for i in self.inst.values() if i not in users and i.entry.get('function') in SHORT]
                free = [b for b in self.candidates(fid, users[0].where)[0] if n not in self.new_rails(keep + [(b, users[0].where)])]
                text += (f' {" and ".join(free)} would not need it, but cost{"s" if len(free) == 1 else ""} more or does not fit the processor.' if free else
                         ' No other block in the library that meets this requirement can do without it.')
            self.warnings.append(text)

    def _ranges(self):
        """Scales an analog input to the range that the form asks for, or says how little of its range the signal uses."""
        for i in self.inst.values():
            c = i.entry.get('scale')
            if not c:
                continue
            out, full, ask = i.entry['analog']['max_v'], i.entry['params'][c['param']], i.where.get(c['param'])
            unit = {'volts': 'V', 'amps': 'A'}[c['param']]
            if ask and 'resistor' in c and ask < full:
                r = e96_below(min(c['max_ohm'], c['top_ohm'] * out / (ask - out) if ask > out else c['max_ohm']))
                ohm = float(r[:-1]) * (1000 if r[-1] == 'k' else 1)
                full = out * (c['top_ohm'] + ohm) / ohm
                hz = (1 / ohm + 1 / c['top_ohm']) / (2 * math.pi * c['filter_f'])
                i.scale = {'resistor': r, 'full': round(full, 2), 'out': out, 'filter_hz': round(hz), 'unit': unit}
            for p in self.pinmap:
                if p['net'] in {i.nets.get(l) for l in i.entry['analog']['out']}:
                    p['use'] += f', {out:g} V at {full:.3g} {unit}'
            if ask and ask < 0.4 * full:
                self.warnings.append(f'{i.name}: {ask:g} {unit} gives only {out * ask / full:.2f} V at the ADC, because {i.block} reads up to {full:.3g} {unit}. '
                                     + ('Fit a larger shunt if you need more resolution.' if unit == 'A' else 'Fit a smaller series resistor pair if you need more resolution.'))

    def _pullups(self):
        for u, names in sorted(self.i2c.items()):
            real = [n for n in names if not self.inst[n].virtual]
            if real:
                self.inst[real[0]].fit_pullups.add(u)
            else:
                self.actions.append(f'{u}: only a header uses this bus. Fit pull-ups on the external board.')


def make_plan(catalog, form):
    return Planner(catalog, form).plan()
