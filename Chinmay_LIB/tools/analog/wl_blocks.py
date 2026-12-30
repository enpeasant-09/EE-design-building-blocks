"""Chinmay_RF design blocks, second part: wireless transceivers built around certified modules.
Run: KISYM=<symbols dir> python3 wl_blocks.py <repo root> [annotated twin dir]"""
import sys
from anasch import *
import anasch, opamp_blocks as O, rf_blocks as R, fet_blocks as F
def M(v, fp, mfr, mpn, mfr2, mpn2, d): return P(v, fp, mfr, mpn, mfr2, mpn2, d)
C3 = M('ESP32-C3-WROOM-02', 'Chinmay_Footprints:ESP32-C3-WROOM-02_Drill0.3mm', 'Espressif', 'ESP32-C3-WROOM-02-N4', 'Espressif', 'ESP32-C3-WROOM-02-H4', 'Wi-Fi 4 (2.4 GHz) and Bluetooth LE 5 module with PCB antenna')
S3 = M('ESP32-S3-WROOM-1', 'Chinmay_Footprints:ESP32-S3-WROOM-1_Drill0.3mm', 'Espressif', 'ESP32-S3-WROOM-1-N8R8', 'Espressif', 'ESP32-S3-WROOM-1-N8', 'Wi-Fi 4 (2.4 GHz) and Bluetooth LE 5 module, dual core, USB, PCB antenna')
C6 = M('ESP32-C6-MINI-1', 'Chinmay_Footprints:ESP32-C6-MINI-1', 'Espressif', 'ESP32-C6-MINI-1-N4', 'Espressif', 'ESP32-C6-MINI-1-H4', 'Wi-Fi 6 (2.4 GHz), Bluetooth LE, Zigbee and Thread module with PCB antenna')
NRF = M('MDBT50Q-1MV2', 'RF_Module:Raytac_MDBT50Q', 'Raytac', 'MDBT50Q-1MV2', 'Raytac', 'MDBT50Q-P1MV2', 'nRF52840 module: Bluetooth LE, Zigbee, Thread. Chip antenna (second part: PCB antenna, same pads)')
RN = M('RN4871', 'Chinmay_Footprints:Microchip_RN4871', 'Microchip', 'RN4871-I/RM140', 'Microchip', 'RN4871-I/RM130', 'Bluetooth LE module with UART command interface and chip antenna')
XB = M('XBee 3', 'Chinmay_Footprints:Digi_XBee_SMT', 'Digi', 'XB3-24Z8PS-J', 'Digi', 'XB3-24Z8US-J', 'Zigbee 3.0 module, 2.4 GHz, SMT (PCB antenna or U.FL version)')
RFM95 = M('RFM95W', 'Chinmay_Footprints:HOPERF_RFM9XW_SMD', 'HopeRF', 'RFM95W-868S2', 'DreamLnk', 'DL-RFM95', 'LoRa and FSK transceiver module, SX1276, 868/915 MHz, SPI, 16 x 16 mm')
RFM69 = M('RFM69HCW', 'Chinmay_Footprints:HOPERF_RFM9XW_SMD', 'HopeRF', 'RFM69HCW-868S2', 'HopeRF', 'RFM69HCW-915S2', 'FSK/OOK transceiver module, 868/915 MHz, +20 dBm, SPI, 16 x 16 mm')
RAK = M('RAK3172', 'Chinmay_Footprints:RAK3172', 'RAKwireless', 'RAK3172-8-SM-NI', 'RAKwireless', 'RAK3172-9-SM-NI', 'LoRaWAN module (STM32WLE5) with AT commands, 8 = 868 MHz, 9 = 915 MHz, RF on pin 12')
UWB = M('DWM3000', 'RF_Module:DWM1000', 'Qorvo', 'DWM3000TR13', 'Qorvo', 'DWM3000', 'Ultra-wideband transceiver module, channels 5 and 9, IEEE 802.15.4z, SPI, on-board antenna')
NFC = M('ST25DV04K', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'STMicroelectronics', 'ST25DV04K-IER6S3', 'STMicroelectronics', 'ST25DV16K-IER6S3', 'NFC type 5 tag with I2C and energy harvesting, SO-8')
BG = M('BG95-M3', 'Chinmay_Footprints:Quectel_BG95', 'Quectel', 'BG95M3LA-64-SGNS', 'Quectel', 'BG95-M3', 'LTE Cat M1 / NB2 / EGPRS and GNSS module')
GN = M('MAX-M10S', 'Chinmay_Footprints:ublox_MAX', 'u-blox', 'MAX-M10S-00B', 'u-blox', 'MAX-M8Q-0', 'GNSS receiver module GPS, Galileo, GLONASS, BeiDou, 9.7 x 10.1 mm')
SIM = M('nano SIM', 'Connector_Card:nanoSIM_Hinged_CUI_NSIM-2-C', 'CUI Devices', 'NSIM-2-C', 'GCT', 'SIM8061-6-1-14-00-A', 'Nano SIM card holder, hinged. Second part: same pinout, compare its land pattern before use')
BULK = M('100uF', 'Capacitor_SMD:C_1210_3225Metric', 'Murata', 'GRM32ER60J107ME20L', 'Samsung', 'CL32A107MQVNNNE', '100 uF 6.3 V X5R 1210')
SIMESD = M('SRV05-4', 'Package_TO_SOT_SMD:SOT-23-6', 'Semtech', 'SRV05-4.TCT', 'Littelfuse', 'SRV05-4HTG', 'Four-line ESD array, low capacitance, SOT-23-6, pin-compatible parts from many makers')
def _so8():
    """KiCad's ST25DV symbol is the UFDFPN8 one, pin 9 is its exposed pad. SO8 has pins 1 to 8 only, same order."""
    b = stock('RF_NFC:ST25DV04K-IER8C3').replace('RF_NFC:', '').replace('ST25DV04K-IER8C3', 'ST25DV04K-IER6S3')
    i = b.index('\t\t\t(pin no_connect line'); j = b.index('\n\t\t\t)\n', i) + 6; assert '(number "9"' in b[i:j] and b[i:j].count('(number ') == 1; b = b[:i] + b[j:]
    for k, v in (('Footprint', NFC['fp']), ('Description', NFC['desc']), ('ki_fp_filters', 'SOIC*3.9x4.9mm*P1.27mm*')): b = re.sub(rf'(\(property "{k}" )"[^"]*"', lambda m: f'{m[1]}"{v}"', b)
    return b
SO8SYM = _so8(); EXTRA['Chinmay_RF:ST25DV04K-IER6S3'] = SO8SYM.replace('(symbol "ST25DV04K-IER6S3"', '(symbol "Chinmay_RF:ST25DV04K-IER6S3"', 1)
class W(R.R):
    def __init__(s, n, a, **k): super().__init__(n, a, paper=k.pop('paper', 'A3'), vdd=k.pop('vdd', '+3V3'))
    def mod(s, lib, part, x, y, m, ra, pre='U'):
        """module symbol; m: pin -> net name (label), '' = no connect, 'G' = GND, 'P' = supply port"""
        p = s.sym(lib, pre, x, y, part, ra=ra, va=(ra[0], ra[1] + .9)); xs = [q[0] for q in p.values()]; ys = [q[1] for q in p.values()]; done = set(); tops = []
        for k, n in m.items():
            q = p[k]
            if q in done: continue
            done.add(q)
            if n == 'G': s.G(*q)
            elif n == 'P': tops.append(q)
            elif n and q[1] == min(ys) and min(xs) < q[0] < max(xs): s.W(q, (q[0], q[1] - 3)); s.L(n, q[0], q[1] - 3, 90)
            elif n == '': s.nc(q[0] * U, q[1] * U)
            else:
                d = -2 if q[0] < x else 2; s.W(q, (q[0] + d, q[1])); s.L(n, q[0] + d, q[1], 180 if d < 0 else 0)
        for k, q in p.items():
            if k not in m and q not in done: raise Exception((s.name, 'pin not assigned', k))
        if tops:
            y0 = tops[0][1]; ym = y0 - 1; [s.W(q, (q[0], ym)) for q in tops]; xs = sorted(q[0] for q in tops); s.W((xs[0], ym), (xs[-1], ym)); s.PW(xs[0], ym)
        return p
    def pu(s, net, ohm, x, y, c_=None, dnp=False):
        d = r(ohm); s.PW(x, y); s.V('R', dict(d, value='DNP') if dnp else d, x, y, dnp=dnp); xr = x + (7 if c_ else 3); s.W((x, y + 3), (xr, y + 3)); s.L(net, xr, y + 3)
        if c_: s.cg(c(c_) if isinstance(c_, str) else c_, x + 4, y + 3)
    def dn(s, k, d, net, x, y, **o): s.W((x - 2, y), (x, y)); s.L(net, x - 2, y, 180); s.V(k, d, x, y, **o); s.G(x, y + 3)
    def ser(s, a, d, b, x, y, k='R'): s.L(a, x - 2, y, 180); s.W((x - 2, y), (x, y)); s.H(k, d, x, y); s.W((x + 3, y), (x + 5, y)); s.L(b, x + 5, y)
    def caps(s, x, y, ks, net=None):
        if net: s.L(net, x - 2, y, 180); s.W((x - 2, y), (x, y))
        else: s.PW(x, y)
        for i, k in enumerate(ks): s.cg(c(k) if isinstance(k, str) else k, x + 5 * i, y); s.W((x, y), (x + 5 * i, y))
    def ant(s, net, x, y, out=None, esd=True):
        """pi matching position, ESD diode and U.FL connector"""
        s.L(net, x, y, 180); s.line(y, x, x + 30, {x + 8: ('I', dict(R.rr(0), desc='0R 0402, replace with the matching part when needed'))}); s.sh('C', dict(R.rc(1.0), value='DNP'), x + 4, y, dnp=True); s.sh('C', dict(R.rc(1.0), value='DNP'), x + 14, y, dnp=True)
        if esd: s.sh('T', R.ESD, x + 20, y)
        j = s.sym('Connector:Conn_Coaxial', 'J', x + 32, y, R.UFL, ra=(x + 33.4, y - .4), va=(x + 33.4, y + .6)); s.G(*j['2']); s.L(out or net.split('_')[0] + '_ANT', x + 27, y, 90)
def c3(a):
    s = W('RF_WIFI_ESP32C3', a); n = 'W3_'; m = {'1': 'P', '2': n + 'EN', '9': 'G', '12': n + 'TXO', '11': n + 'RXD', '13': n + 'USB_DM', '14': n + 'USB_DP', '8': n + 'BOOT', '7': n + 'IO8', '16': n + 'IO2'}
    for k, i in zip('18 17 15 3 4 5 6 10'.split(), (0, 1, 3, 4, 5, 6, 7, 10)): m[k] = f'{n}IO{i}'
    s.mod('RF_Module:ESP32-C3-WROOM-02', C3, 30, 24, m, (36.5, 32)); s.pu(n + 'EN', 10e3, 52, 15, '1U'); s.pu(n + 'BOOT', 10e3, 68, 15); s.pu(n + 'IO8', 10e3, 78, 15); s.pu(n + 'IO2', 10e3, 88, 15); s.ser(n + 'TXO', r(470), n + 'TXD', 54, 27); s.caps(70, 27, ['10U', '100N']); return s
def s3(a):
    s = W('RF_WIFI_ESP32S3', a); n = 'WS_'; m = {'2': 'P', '1': 'G', '3': n + 'EN', '27': n + 'BOOT', '37': n + 'TXO', '36': n + 'RXD', '13': n + 'USB_DM', '14': n + 'USB_DP'}
    for k, i in {4: 4, 5: 5, 6: 6, 7: 7, 8: 15, 9: 16, 10: 17, 11: 18, 12: 8, 15: 3, 16: 46, 17: 9, 18: 10, 19: 11, 20: 12, 21: 13, 22: 14, 23: 21, 24: 47, 25: 48, 26: 45, 28: 35, 29: 36, 30: 37, 31: 38, 32: 39, 33: 40, 34: 41, 35: 42, 38: 2, 39: 1}.items(): m[str(k)] = f'{n}IO{i}'
    s.mod('RF_Module:ESP32-S3-WROOM-1', S3, 30, 26, m, (36.5, 37)); s.pu(n + 'EN', 10e3, 52, 15, '1U'); s.pu(n + 'BOOT', 10e3, 68, 15); s.ser(n + 'TXO', r(470), n + 'TXD', 54, 27); s.caps(70, 27, ['10U', '10U', '100N']); return s
def c6(a):
    s = W('RF_WIFI6_ESP32C6', a); n = 'W6_'; m = {'3': 'P', '1': 'G', '8': n + 'EN', '23': n + 'BOOT', '22': n + 'IO8', '31': n + 'TXO', '30': n + 'RXD', '17': n + 'USB_DM', '18': n + 'USB_DP'}
    for k, i in {12: 0, 13: 1, 5: 2, 6: 3, 9: 4, 10: 5, 15: 6, 16: 7, 19: 14, 20: 15, 24: 18, 25: 19, 26: 20, 27: 21, 28: 22, 29: 23}.items(): m[str(k)] = f'{n}IO{i}'
    for k in '4 7 21 32 33 34 35'.split(): m[k] = ''
    s.mod('RF_Module:ESP32-C6-MINI-1', C6, 30, 25, m, (36.5, 35)); s.pu(n + 'EN', 10e3, 52, 15, '1U'); s.pu(n + 'BOOT', 10e3, 68, 15); s.pu(n + 'IO8', 10e3, 78, 15); s.ser(n + 'TXO', r(470), n + 'TXD', 54, 27); s.caps(70, 27, ['10U', '100N']); return s
def nrf(a):
    s = W('RF_BLE_NRF52840', a); n = 'BN_'; pins = '3:P1.10 4:P1.11 5:P1.12 6:P1.13 7:P1.14 8:P1.15 9:P0.03 10:P0.29 11:P0.02 12:P0.31 13:P0.28 14:P0.30 16:P0.27 17:P0.00 18:P0.01 19:P0.26 20:P0.04 21:P0.05 23:P0.07 25:P1.08 26:P1.09 27:P0.11 29:P0.12 36:P0.14 37:P0.13 38:P0.16 39:P0.15 41:P0.17 42:P0.19 43:P0.21 44:P0.20 45:P0.23 46:P0.22 47:P1.00 48:P0.24 49:P0.25 50:P1.02 52:P0.09 54:P0.10 56:P1.04 57:P1.06 58:P1.07 59:P1.05 60:P1.03 61:P1.01'
    m = {'28': 'P', '30': 'P', '1': 'G', '31': '', '34': n + 'DM', '35': n + 'DP', '51': n + 'SWDIO', '53': n + 'SWCLK', '40': n + 'RESET_N', '22': n + 'TXD', '24': n + 'RXD'}
    for q in pins.split(): k, v = q.split(':'); m[k] = n + v.replace('.', '_')
    s.mod('RF_Module:MDBT50Q-1MV2', NRF, 32, 34, dict(m, **{'32': n + 'VBUS'}), (40.5, 51))
    s.ser(n + 'DM', r(27), n + 'USB_DM', 58, 20); s.ser(n + 'DP', r(27), n + 'USB_DP', 58, 25); s.caps(58, 31, ['1UH'], n + 'VBUS'); s.caps(74, 31, ['10U', '1U', '100N']); return s
def rn(a):
    s = W('RF_BLE_RN4871', a); n = 'BR_'; m = {'1': '', '2': 'G', '13': 'G', '14': 'P', '7': n + 'RXD', '8': n + 'TXD', '9': n + 'RTS', '11': n + 'CTS', '10': n + 'RESET_N', '16': n + 'MODE', '12': n + 'STATUS', '15': n + 'RX_IND', '3': '', '4': '', '5': '', '6': ''}
    s.mod('RF_Bluetooth:RN4871', RN, 28, 22, m, (32, 27.5)); s.pu(n + 'RESET_N', 10e3, 50, 15, '100N'); s.pu(n + 'MODE', 10e3, 66, 15); s.caps(50, 26, ['10U', '100N']); return s
def xb(a):
    s = W('RF_ZIGBEE_XBEE3', a); n = 'ZB_'; m = {'2': 'P', '27': '', '1': 'G', '11': 'G', '13': 'G', '22': 'G', '35': 'G', '3': n + 'TXD', '4': n + 'RXD', '29': n + 'RTS', '25': n + 'CTS', '10': n + 'SLEEP_RQ', '26': n + 'ON_SLEEP', '6': n + 'RESET_N', '28': n + 'ASSOC', '33': n + 'COMM', '36': ''}
    for k in '5 7 8 9 12 14 15 16 17 18 19 20 21 23 24 30 31 32 34 37'.split(): m[k] = ''
    s.mod('RF_ZigBee:XBee_SMT', XB, 34, 25, m, (43, 35.5)); s.pu(n + 'RESET_N', 10e3, 62, 15, '100N'); s.pu(n + 'COMM', 10e3, 78, 15); s.caps(62, 26, ['10U', '1U', '100N']); return s
def rfm(a, name, lib, part, n, rst):
    s = W(name, a); m = {'13': 'P', '1': 'G', '8': 'G', '10': 'G', '2': n + 'MISO', '3': n + 'MOSI', '4': n + 'SCK', '5': n + 'NSS', '6': n + 'RESET', '9': n + 'RF'}
    for k, i in zip('14 15 16 11 12 7'.split(), range(6)): m[k] = f'{n}DIO{i}'
    s.mod(lib, part, 26, 22, m, (28, 29)); s.pu(n + 'NSS', 100e3, 46, 14); s.dn('R', r(100e3), n + 'RESET', 60, 14) if rst else None; s.caps(72, 14, ['10U', '100N', R.rc(100)]); s.ant(n + 'RF', 48, 26); return s
def lora(a): return rfm(a, 'RF_LORA_RFM95W', 'RF_Module:RFM95W-868S2', RFM95, 'LO_', False)
def fsk(a): return rfm(a, 'RF_FSK_RFM69HCW', 'RF_Module:RFM69HCW', RFM69, 'FS_', True)
def rak(a):
    s = W('RF_LORAWAN_RAK3172', a); n = 'LW_'; m = {'24': 'P', '11': 'G', '1': n + 'RXD', '2': n + 'TXD', '21': n + 'BOOT0', '22': n + 'RESET_N', '12': n + 'RF', '7': n + 'SWDIO', '8': n + 'SWCLK', '4': n + 'TXD1', '5': n + 'RXD1', '9': n + 'SCL', '10': n + 'SDA'}
    for k, v in {6: 'PA1', 19: 'PA8', 20: 'PA9', 27: 'PB12', 29: 'PA0', 30: 'PB5', 3: 'PA15', 13: 'PA7', 14: 'PA6', 15: 'PA5', 16: 'PA4', 25: 'PA10', 26: 'PB2', 31: 'PB4', 32: 'PB3'}.items(): m[str(k)] = n + v
    s.mod('RF_Module:RAK3172-xx-8-SM-xI', RAK, 30, 25, m, (32, 37.2)); s.pu(n + 'RESET_N', 10e3, 54, 15, '100N'); s.dn('R', r(10e3), n + 'BOOT0', 72, 15); s.caps(80, 15, ['10U', '100N', R.rc(100)]); s.ant(n + 'RF', 54, 29); return s
def uwb(a):
    s = W('RF_UWB_DWM3000', a); n = 'UW_'; m = {'5': 'P', '6': 'P', '7': 'P', '8': 'G', '17': n + 'CS_N', '18': n + 'MOSI', '19': n + 'MISO', '20': n + 'SCK', '22': n + 'IRQ', '3': n + 'RESET_N', '2': n + 'WAKEUP', '1': n + 'EXTON', '15': n + 'RXOK', '14': n + 'SFD', '13': n + 'RXLED', '12': n + 'TXLED', '11': '', '10': '', '9': '', '4': ''}
    s.mod('RF_Module:DWM3000', UWB, 30, 25, m, (32, 37)); s.dn('R', r(100e3), n + 'IRQ', 54, 15); s.dn('R', r(100e3), n + 'WAKEUP', 66, 15); s.pu(n + 'CS_N', 100e3, 74, 15); s.caps(54, 26, ['10U', '100N', '100N']); return s
def nfc(a):
    s = W('RF_NFC_ST25DV', a, paper='A4'); n = 'NT_'; m = {'8': 'P', '4': 'G', '5': n + 'SDA', '6': n + 'SCL', '7': n + 'GPO', '1': n + 'VEH', '2': n + 'AC0', '3': n + 'AC1'}
    q = s.mod('Chinmay_RF:ST25DV04K-IER6S3', NFC, 26, 20, m, (28, 23.6)); s.uid(); s.uid(); s.pu(n + 'GPO', 10e3, 42, 13); s.pu(n + 'SDA', 4700, 52, 13); s.pu(n + 'SCL', 4700, 62, 13)
    s.L(n + 'AC0', 40, 24, 180); s.W((40, 24), (52, 24)); s.V('C', dict(R.rc(10), value='DNP'), 44, 24, dnp=True); s.L(n + 'AC1', 40, 27, 180); s.W((40, 27), (52, 27)); j = s.sym('Connector_Generic:Conn_01x02', 'J', 54, 25, dict(R.UFL, value='coil', fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', mpn='M20-9990245', mfr='Harwin', mpn2='61300211121', mfr2='Wurth Elektronik', desc='Antenna coil connection, 2 pins 2.54 mm'), ra=(55.5, 25), va=(55.5, 26)); s.W(j['1'], (52, j['1'][1]), (52, 24)); s.W(j['2'], (52, j['2'][1]), (52, 27)); s.caps(64, 24, ['100N']); s.caps(74, 24, ['100N'], n + 'VEH'); return s
def cell(a):
    s = W('RF_CELL_BG95', a, paper='A2', vdd='+3V8'); n = 'CE_'
    m = {'32': 'P', '52': 'P', '3': 'G', '47': 'G', '8': n + 'USB_VBUS', '9': n + 'USB_DP', '10': n + 'USB_DM', '15': n + 'PWRKEY', '17': n + 'RST', '29': n + 'VDD_EXT', '34': n + 'RXD_1V8', '35': n + 'TXD_1V8', '36': n + 'CTS_1V8', '37': n + 'RTS_1V8', '30': n + 'DTR_1V8', '39': n + 'RI_1V8', '1': n + 'PSM_IND', '20': n + 'STATUS', '21': n + 'NETLIGHT', '24': n + 'ADC0', '2': n + 'ADC1', '75': n + 'USB_BOOT', '96': n + 'PON_TRIG', '43': n + 'USIM_VDD', '44': n + 'USIM_RST', '45': n + 'USIM_DATA', '46': n + 'USIM_CLK', '49': n + 'RF_GNSS', '60': n + 'RF_MAIN'}
    G = '31 48 50 54 55 58 59 61 62 67 68 69 70 71 72 73 74 79 80 81 82 89 90 91 100 101 102 33 53'.split()
    for k in map(str, range(1, 103)):
        if k not in m and k not in G: m[k] = ''
    s.mod('RF_GSM:BG95-M3', BG, 30, 36, m, (40, 58))
    s.caps(58, 14, [BULK, BULK, '1U', '100N', R.rc(33), R.rc(10)])
    def od(x, y, inp, out):   # open-drain driver with RC at the gate
        s.L(n + inp, x - 2, y, 180); s.W((x - 2, y), (x, y)); s.H('R', r(1e3), x, y); q = s.sym('Transistor_FET:2N7002', 'Q', x + 14, y, F.NS, ra=(x + 16, y - .5), va=(x + 16, y + .5)); g = q['1']; s.W((x + 3, y), g); s.cg(c('10N'), x + 5, y); s.V('R', r(100e3), x + 9, y); s.G(x + 9, y + 3); s.G(*q['2']); s.W(q['3'], (q['3'][0], q['3'][1] - 1)); s.L(n + out, q['3'][0], q['3'][1] - 1, 0)
    od(58, 24, 'PWR_ON', 'PWRKEY'); od(82, 24, 'RESET', 'RST')
    def lv(x, y, emi, col, pull):   # NPN level shifter
        q = s.sym('Transistor_BJT:MMBT3904', 'Q', x, y, F.NPN, ra=(x + 2, y - .5), va=(x + 2, y + .5)); b, e, k = q['1'], q['2'], q['3']; s.L(n + 'VDD_EXT', b[0] - 6, b[1], 180); s.W((b[0] - 6, b[1]), (b[0] - 5, b[1])); s.H('R', r(4700), b[0] - 5, b[1]); s.W((b[0] - 2, b[1]), b)
        s.W(e, (e[0], e[1] + 1), (e[0] + 3, e[1] + 1)); s.L(n + emi, e[0] + 3, e[1] + 1); s.V('R', r(10e3), k[0], k[1] - 5); s.W((k[0], k[1] - 2), k); s.L(n + pull, k[0], k[1] - 5, 90); s.W((k[0], k[1] - 1), (k[0] + 3, k[1] - 1)); s.L(n + col, k[0] + 3, k[1] - 1)
    lv(66, 41, 'TXD_1V8', 'TXD', 'VIO'); lv(90, 41, 'RXD', 'RXD_1V8', 'VDD_EXT')
    s.dn('R', r(100e3), n + 'PON_TRIG', 102, 36); s.dn('C', c('1U'), n + 'VDD_EXT', 114, 36)
    y = 52; s.caps(58, y, ['100N'], n + 'USIM_VDD'); s.L(n + 'USIM_VDD', 66, y, 90); s.V('R', r(15e3), 66, y); s.W((66, y + 3), (69, y + 3)); s.L(n + 'SIM_IO', 69, y + 3)
    for i, k in enumerate(('RST', 'CLK', 'DATA')):
        o = n + 'SIM_' + dict(DATA='IO').get(k, k); s.ser(n + 'USIM_' + k, dict(R.rr(22)), o, 82, y + 4 * i); s.dn('C', R.rc(33), o, 98 + 7 * i, y)
    j = s.sym('Connector:SIM_Card_Shielded', 'J', 132, y + 4, SIM, ra=(135, y - 2), va=(135, y + 9.5)); 
    for k, o in (('1', 'USIM_VDD'), ('2', 'SIM_RST'), ('3', 'SIM_CLK'), ('7', 'SIM_IO')): q = j[k]; s.W(q, (q[0] - 2, q[1])); s.L(n + o, q[0] - 2, q[1], 180)
    s.nc(j['6'][0] * U, j['6'][1] * U); q = j['5']; s.W(q, (q[0] - 1, q[1])); s.G(q[0] - 1, q[1]); s.G(*j['SH'])
    e = s.sym('Power_Protection:SRV05-4', 'D', 156, y + 4, SIMESD, ra=(159.5, y), va=(159.5, y + 1)); s.G(*e['2']); q = e['5']; s.W(q, (q[0], q[1] - 1)); s.L(n + 'USIM_VDD', q[0], q[1] - 1, 90); s.nc(e['6'][0] * U, e['6'][1] * U)
    for k, o in (('1', 'SIM_RST'), ('3', 'SIM_CLK'), ('4', 'SIM_IO')): q = e[k]; d = -2 if q[0] < 156 else 2; s.W(q, (q[0] + d, q[1])); s.L(n + o, q[0] + d, q[1], 180 if d < 0 else 0)
    s.ant(n + 'RF_MAIN', 58, 68, n + 'ANT', esd=False); s.ant(n + 'RF_GNSS', 98, 68, n + 'ANT_GNSS'); return s
def gnss(a):
    s = W('RF_GNSS_MAXM10S', a); n = 'GN_'; m = {'8': 'P', '7': 'P', '6': 'P', '1': 'G', '2': n + 'TXD', '3': n + 'RXD', '16': n + 'SDA', '17': n + 'SCL', '4': n + 'PPS', '5': n + 'EXTINT', '9': n + 'RESET_N', '18': '', '15': '', '13': n + 'LNA_EN', '11': n + 'RF', '14': n + 'VRF'}
    p = s.mod('RF_GPS:MAX-M10S', GN, 26, 22, dict(m, **{'14': n + 'VRF'}), (28, 30)); s.caps(48, 13, ['10U', '100N']); s.ser(n + 'VRF', r(10), n + 'VB', 64, 13); s.dn('C', R.rc(100), n + 'VB', 78, 13)
    y = 27; s.L(n + 'RF', 46, y, 180); s.line(y, 46, 74, {48: ('C', R.rc(47))}); s.V('I', CHKG, 56, y - 3 - 1); s.W((56, y - 1), (56, y)); s.L(n + 'VB', 56, y - 4, 90); s.sh('T', R.ESD, 62, y); j = s.sym('Connector:Conn_Coaxial', 'J', 76, y, R.UFL, ra=(77.4, y - .4), va=(77.4, y + .6)); s.G(*j['2']); s.L(n + 'ANT', 70, y, 90); return s
CHKG = R.CHK
BLOCKS = {'RF_WIFI_ESP32C3': c3, 'RF_WIFI_ESP32S3': s3, 'RF_WIFI6_ESP32C6': c6, 'RF_BLE_NRF52840': nrf, 'RF_BLE_RN4871': rn, 'RF_ZIGBEE_XBEE3': xb, 'RF_LORA_RFM95W': lora, 'RF_LORAWAN_RAK3172': rak, 'RF_FSK_RFM69HCW': fsk, 'RF_UWB_DWM3000': uwb, 'RF_NFC_ST25DV': nfc, 'RF_GNSS_MAXM10S': gnss, 'RF_CELL_BG95': cell}
if __name__ == '__main__':
    from wl_notes import N, I
    O.REUSE = {**dict.fromkeys(('RF_LORA_RFM95W', 'RF_LORAWAN_RAK3172', 'RF_FSK_RFM69HCW'), 'RF_ANT_MATCH'), 'RF_CELL_BG95': 'RF_ANT_MATCH (twice, without ESD diode at the main antenna)'}
    O.SUP = 'POWER NETS: +3V3 and GND are global: rename them per instance. All other nets are local labels with a block prefix.'; O.emit('RF', BLOCKS, N, I, *sys.argv[1:])
    open(sys.argv[1] + '/Chinmay_RF/Chinmay_RF.kicad_sym', 'w', encoding='utf-8').write('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n\t' + SO8SYM.strip() + '\n)\n')
