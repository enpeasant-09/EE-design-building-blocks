"""per-block layout settings: interface nets on the left and right edge, decoupling pairs (cap pad next to supply pin), wide nets"""
from blocklayout import F, B
def dec(ic, vp, *caps, w=3): return [(c, 1, ic, vp, w if i == 0 else 1.2) for i, c in enumerate(caps)]
def shunt_pour(a, b):
    """5 A copper from the left edge to both shunt pads; the sense tracks start at the inner pad edges"""
    def hook(L, terms, full, dx, dy, E):
        L.keep += [(0, 0, dx + 1.25, dy - 1.2, 'all'), (0, dy + 1.2, dx + 1.25, E[3], 'all'), (0, 0, dx - .6, E[3], 'all')]        # tracks leave the shunt only between its pads
        for n in (a, b):
            m = full(n); p = next(p for p in L.fp['R1'].Pads() if p.GetNetname() == m); x, y = L.pos('R1', p.GetNumber()); s = 1 if y > dy else -1
            y0, y1 = sorted((dy + s * .95, dy + s * 5.4)); L.zone(m, [(.3, y0), (dx + 1.05, y0), (dx + 1.05, y1), (.3, y1)], prio=3)
            terms[m] = [(round(dx, 2), round(dy + s * 1.05, 2))] + [t for t in terms[m] if abs(t[0] - x) + abs(t[1] - y) > .01]
            L.text(n.split('_')[-1], 2.2, dy + s * 4.6, 1.0, .15)
    return hook
SH = dict(fixed={'R1': (0, 0, 90)}, keep=[(-5.5, -5.6, 1.2, -2.3), (-5.5, 2.3, 1.2, 5.6), (-5.5, -5.6, -1.2, 5.6)])
CFG = {
 'AFE_VSENSE': dict(prefix='VS_', L=['IN', 'VDDA'], R=['OUT'], pairs=dec('U1', 5, 'C3', 'C4')),
 'AFE_DIFF': dict(prefix='DA_', L=['IN_P', 'IN_N'], R=['OUT', 'VREF', 'VDDA'], pairs=dec('U1', 5, 'C4', 'C5')),
 'AFE_ISENSE_LO': dict(prefix='ISL_', L=['LOAD', 'RTN'], R=['OUT', 'VREF', 'VDDA'], pour=('ISL_LOAD', 'ISL_RTN'), pairs=dec('U1', 5, 'C4', 'C5'), hook=shunt_pour('ISL_LOAD', 'ISL_RTN'), **SH),
 'AFE_ISENSE_HI': dict(prefix='ISH_', L=['IN', 'OUTP'], R=['OUT'], pour=('ISH_IN', 'ISH_OUTP'), pairs=dec('U1', 5, 'C4', 'C5'), hook=shunt_pour('ISH_IN', 'ISH_OUTP'), **SH),
 'AFE_INA3': dict(gap=.95, prefix='IA_', L=['IN_P', 'IN_N'], R=['OUT', 'VREF', 'VDDA'], pairs=dec('U1', 4, 'C5', 'C6', w=9)),
 'AFE_BRIDGE': dict(prefix='BR_', L=['IN_N', 'IN_P', 'EXC'], R=['OUT', 'VREF', 'VDDA'], pairs=dec('U1', 7, 'C5', 'C6')),
 'AFE_TIA': dict(prefix='TIA_', L=['PD_K'], R=['OUT', 'VDDA'], pairs=dec('U1', 5, 'C4', 'C5'), w={'TIA_PD_K': 4}, first=['TIA_PD_K']),
 'AFE_LPF4': dict(prefix='LP_', L=['IN', 'VDDA'], R=['OUT'], pairs=dec('U1', 8, 'C6', 'C7')),
 'AFE_NOTCH': dict(prefix='NF_', L=['IN', 'VDDA'], R=['OUT', 'VREF'], pairs=dec('U1', 8, 'C6', 'C7')),
 'AFE_RECT': dict(prefix='RC_', L=['IN', 'VREF'], R=['OUT', 'VDDA'], pairs=dec('U1', 8, 'C3', 'C4')),
 'AFE_CHARGE': dict(prefix='QA_', L=['IN', 'VREF'], R=['OUT', 'VDDA'], pairs=dec('U1', 8, 'C5', 'C6')),
 'AFE_ISRC': dict(prefix='CS_', L=['VREF', 'VDDA'], R=['OUT', 'SENSE'], pairs=dec('U1', 8, 'C3', 'C4')),
 'AFE_THERMOCOUPLE': dict(prefix='TC_', L=['P', 'N'], R=['OUT', 'CJ', 'VREF', 'VDDA'], names={'TC_P': 'TC+', 'TC_N': 'TC-'}, pairs=dec('U1', 8, 'C6', 'C7')),
 'AFE_RX_4_20MA': dict(prefix='LR_', L=['IN', 'VDDA'], R=['OUT'], pairs=dec('U1', 5, 'C3', 'C4'), width={'LR_IN': .6, 'Net-(D1-K)': .6}),
 'AFE_VMID': dict(prefix='VM_', L=['VDDA'], R=['OUT'], pairs=dec('U1', 5, 'C5', 'C6'), width={'VM_OUT': .4}),
 'AFE_SE2DIFF': dict(prefix='SD_', L=['IN', 'VCM', 'VDDA'], R=['OUT_P', 'OUT_N'], pairs=dec('U1', 8, 'C4', 'C5')),
}
def _k(*a): return [(a[0], 1, a[1], a[2], a[3])]
C0 = {'U1': (0, 0, 0)}
CFG.update({
 'ADC_SAR12_MCP3208': dict(prefix='M8_', L=[f'IN{i}' for i in range(8)], R=['VREF', 'SCLK', 'MISO', 'MOSI', 'CS_N', 'VDDA'], fixed=C0, aspect=1, pairs=dec('U1', 16, 'C1', 'C2') + dec('U1', 15, 'C4', 'C3') + _k('R1', 'U1', 12, 1.5)),
 'ADC_SAR16_ADS8860': dict(pw=.25, clr=.15, prefix='S16_', L=['IN', 'VDDA'], R=['VREF', 'VDDD', 'SCLK', 'MISO', 'CONVST'], fixed={'U2': (0, 0, 0)}, first=['S16_VREF'], width={'S16_VREF': .25}, pairs=dec('U2', 1, 'C5', w=6) + dec('U3', 6, 'C4') + dec('U2', 2, 'C2') + dec('U2', 10, 'C3') + dec('U1', 5, 'C6', 'C7') + dec('U3', 2, 'C8') + _k('C1', 'U2', 3, 3) + _k('R2', 'U2', 7, 1.5)),
 'ADC_DS16_ADS1115': dict(pw=.25, clr=.15, prefix='D16_', L=[f'IN{i}' for i in range(4)], R=['SCL', 'SDA', 'ALERT', 'VDDA'], pairs=dec('U1', 8, 'C1', 'C2')),
 'ADC_DS24_ADS1220': dict(pw=.25, clr=.15, prefix='D24_', L=['RTD1', 'RTD2', 'RTD3'], R=['SCLK', 'MOSI', 'MISO', 'CS_N', 'DRDY_N', 'VDDA', 'VDDD'], pairs=dec('U1', 12, 'C5', 'C6') + dec('U1', 13, 'C7', 'C8') + _k('R1', 'U1', 15, 1.5) + _k('C4', 'U1', 9, 1.5)),
 'ADC_DS24_ADS131M04': dict(gap=1.0, pw=.25, clr=.15, prefix='PM_', L=['IN0P', 'IN0N', 'IN1P', 'IN1N', 'IN2P', 'IN2N', 'IN3P', 'IN3N', 'VDDA'], R=['CLKIN', 'SCLK', 'MOSI', 'MISO', 'CS_N', 'DRDY_N', 'RESET_N', 'VDDD'], fixed=C0, aspect=1, pairs=dec('U1', 1, 'C2', 'C3') + dec('U1', 20, 'C4', 'C5') + dec('U1', 18, 'C1') + _k('R1', 'U1', 15, 1.5)),
 'ADC_ISO_AMC1306': dict(prefix='IM_', L=['VDD_ISO', 'SH_P', 'SH_N', 'GND_ISO'], R=['CLK', 'DATA', 'VDDD'], fixed=C0, names={'VDD_ISO': 'VISO', 'GND_ISO': 'GISO'}, iso=(-4.425, 4.425), keep=[(-4.425, -7, 4.425, 7)],
    pairs=dec('U1', 1, 'C3', 'C4') + dec('U1', 8, 'C5', 'C6') + _k('C1', 'U1', 2, 3) + _k('C2', 'U1', 3, 3) + _k('R1', 'U1', 6, 1.5)),
})
def pw(w, *n): return {k: w for k in n}
CFG.update({
 'FET_LS_SWITCH': dict(gap=.95, prefix='LS_', L=['IN'], R=['VLOAD', 'OUT'], width=pw(1.0, 'LS_VLOAD', 'LS_OUT'), gvias={('Q1', '2'): 3}, pairs=_k('C1', 'Q1', 1, 2)),
 'FET_HS_SWITCH': dict(prefix='HS_', L=['VIN', 'EN'], R=['VOUT'], width=pw(1.0, 'HS_VIN', 'HS_VOUT'), pairs=_k('C1', 'Q1', 1, 2) + _k('C5', 'Q2', 2, 1)),
 'FET_BIDIR_SWITCH': dict(prefix='BD_', L=['A', 'EN'], R=['B'], width=pw(1.0, 'BD_A', 'BD_B', 'BD_S'), pairs=_k('C1', 'Q1', 1, 2)),
 'FET_POWER_MUX': dict(prefix='PM_', L=['VMAIN', 'VBAT'], R=['VOUT'], width=pw(1.0, 'PM_VMAIN', 'PM_VBAT', 'PM_VOUT'), pairs=_k('C1', 'Q1', 1, 2)),
 'FET_EFUSE': dict(prefix='EF_', L=['VIN', 'EN'], R=['VOUT'], width=pw(1.0, 'EF_VIN', 'EF_VOUT', 'Net-(Q1-S)'), pairs=_k('C5', 'Q5', 1, 2)),
 'FET_POWER_LATCH': dict(prefix='PL_', L=['VIN', 'HOLD', 'BTN'], R=['VOUT', 'SENSE'], width=pw(1.0, 'PL_VIN', 'PL_VOUT'), pairs=_k('C4', 'Q2', 1, 2)),
 'FET_I2C_SHIFT': dict(prefix='LV_', L=['VA', 'SDA_A', 'SCL_A'], R=['VB', 'SDA_B', 'SCL_B'], width=pw(.4, 'LV_VA', 'LV_VB')),
 'FET_GATE_DRIVER': dict(prefix='GD_', L=['VDRV', 'IN'], R=['GATE'], width=pw(.6, 'GD_VDRV', 'GD_GATE', 'Net-(Q3-E)'), gvias={('Q4', '3'): 2}, pairs=_k('C5', 'Q3', 3, 4) + _k('C1', 'Q1', 1, 2) + _k('C2', 'Q2', 1, 2) + _k('C3', 'R5', 2, 2)),
 'FET_HBRIDGE': dict(prefix='HB_', L=['A_HI', 'A_LO', 'OUT_A', 'VM'], R=['B_HI', 'B_LO', 'OUT_B', 'ISENSE'], width=pw(1.0, 'HB_VM', 'HB_OUT_A', 'HB_OUT_B', 'HB_ISENSE'), gvias={('R13', '2'): 3}, aspect=1, gap=.8, wide_first=1, fixed={'Q2': (-5, -4, 270), 'Q3': (-5, 3, 90), 'Q5': (5, -4, 270), 'Q6': (5, 3, 90), 'R13': (0, 8, 0)}, pairs=_k('C3', 'Q3', 1, 2) + _k('C6', 'Q6', 1, 2) + _k('C2', 'Q2', 1, 2) + _k('C5', 'Q5', 1, 2)),
 'FET_CC_SINK': dict(prefix='CC_', L=['SET', 'VDDA'], R=['LOAD', 'ISENSE'], width={'CC_LOAD': 1.2, 'CC_ISENSE': 1.0}, gvias={('R4', '2'): 4}, pairs=dec('U1', 5, 'C3', 'C4') + _k('R4', 'Q1', 3, 3)),
})
