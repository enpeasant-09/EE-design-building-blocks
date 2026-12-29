"""layout settings of the timer blocks. Add to layout_cfg.py of the analog tools: from timer_cfg import *"""
from layout_cfg import CFG, dec, C0
def _t(pfx, L, R, u, vp, c, *k, hot=(), **o): return dict(prefix=pfx, L=L + ['VDD'], R=R, pairs=(dec(u, vp, *c) if u else []) + list(k), w={n: 4 for n in hot}, **o)
def _p(a, pa, b, pb, w): return (a, pa, b, pb, w)
def _tb(pfx, i, c, *k, o='OUT', L=()): return _t(pfx, [i, *L], [o], 'U1', 5, c, _p('R3', 1, 'U1', 3, 5), _p('R1', 2, 'U1', 4, 3), _p('R2', 1, 'U1', 4, 3), *k, hot=['Net-(U1-SET)', 'Net-(U1-DIV)'])
CFG.update({
 'TMR_CLOCK_LTC6991': _tb('LC_', 'RST', ('C1', 'C2')), 'TMR_VCO_LTC6990': _tb('VO_', 'EN', ('C1', 'C2'), _p('R7', 2, 'U1', 3, 5), L=['CTRL']), 'TMR_PWM_LTC6992': _tb('PW_', 'MOD', ('C2', 'C3'), _p('C1', 1, 'U1', 1, 2)),
 'TMR_ONESHOT_LTC6993': _tb('OS_', 'TRIG', ('C1', 'C2')), 'TMR_DELAY_LTC6994': _tb('DB_', 'IN', ('C1', 'C2')), 'TMR_POR_LTC6995': _tb('PR_', 'RST_N', ('C1', 'C2')),
 'TMR_ASTABLE_555': _t('AS_', ['EN'], ['OUT'], 'U1', 8, ('C3', 'C4'), _p('C2', 1, 'U1', 6, 4), _p('C1', 2, 'U1', 5, 3)),
 'TMR_ONESHOT_555': _t('MS_', ['TRIG_N', 'RST_N'], ['OUT'], 'U1', 8, ('C4', 'C5'), _p('C2', 1, 'U1', 6, 4), _p('C1', 2, 'U1', 5, 3)),
 'TMR_ONESHOT_74HC4538': _t('DM_', ['TRIG_A', 'RST_N_A', 'TRIG_B', 'RST_N_B'], ['Q_A', 'Q_N_A', 'Q_B', 'Q_N_B'], 'U1', 16, ('C3', 'C4'), _p('C1', 2, 'U1', 2, 4), _p('C2', 2, 'U1', 14, 4), _p('R1', 2, 'U1', 2, 3), _p('R6', 2, 'U1', 14, 3)),
 'TMR_LONG_74HC4060': _t('LT_', ['RST', 'OSC'], ['Q4', 'Q8', 'Q10', 'Q12', 'Q13', 'Q14'], 'U1', 16, ('C2', 'C3'), _p('R2', 2, 'U1', 11, 4), _p('R1', 2, 'U1', 10, 3), _p('C1', 2, 'U1', 9, 3)),
 'TMR_SEQ_74HC4017': _t('SQ_', [f'Q{i}' for i in (5, 1, 0, 2, 6, 7, 3)], ['CLK', 'HOLD', 'RST', 'MOD', 'CARRY', 'Q9', 'Q4', 'Q8'], 'U1', 16, ('C2', 'C3')),
 'TMR_WAKE_TPL5110': _t('WK_', ['DONE', 'MAN', 'MODE'], ['VOUT'], 'U1', 1, ('C3', 'C4'), _p('R2', 1, 'U1', 3, 3), _p('C1', 2, 'Q1', 1, 2), width={'WK_VOUT': 1.0}),
 'TMR_WATCHDOG_TPL5010': _t('WT_', ['DONE', 'MAN'], ['WAKE', 'RST_N'], 'U1', 1, ('C1', 'C2'), _p('R1', 1, 'U1', 3, 3)),
 'TMR_RTC_DS3231M': _t('RT_', ['VBAT'], ['SCL', 'SDA', 'INT_N', '32K', 'RST_N'], 'U1', 2, ('C2', 'C3'), _p('C1', 1, 'U1', 6, 3)),
 'TMO_ASTABLE': _t('OA_', [], ['OUT'], 'U1', 5, ('C2', 'C3'), _p('C1', 1, 'U1', 4, 3)), 'TMO_VCO': _t('OV_', ['CTRL'], ['OUT', 'TRI'], 'U1', 8, ('C1', 'C2'), _p('C4', 1, 'U1', 2, 3), _p('C5', 1, 'Q1', 1, 2)),
 'TMO_PWM': _t('OP_', ['CTRL'], ['OUT', 'RAMP'], 'U1', 8, ('C1', 'C2'), _p('C3', 1, 'U1', 2, 3), _p('C4', 1, 'U1', 5, 2)), 'TMO_ONESHOT': _t('OO_', ['TRIG'], ['OUT'], 'U1', 5, ('C4', 'C5'), _p('C2', 1, 'U1', 3, 3), _p('C3', 2, 'U1', 4, 2)),
 'TMO_DELAY': _t('OD_', ['IN'], ['OUT', 'OUT_N'], 'U1', 8, ('C1', 'C2'), _p('C3', 1, 'U1', 2, 3)), 'TMO_WATCHDOG': _t('OW_', ['KICK'], ['RST_N'], 'U1', 5, ('C3', 'C4'), _p('C2', 1, 'U1', 4, 3)),
 'TMO_LATCH': _t('OL_', ['SET', 'RST'], ['Q'], 'U1', 5, ('C3', 'C4'), _p('C1', 1, 'U1', 3, 3), _p('C2', 2, 'U1', 4, 2)),
 'TMF_ASTABLE': _t('FA_', [], ['OUT'], 'Q3', 3, (), _p('C2', 1, 'Q1', 1, 2), _p('C1', 2, 'Q2', 1, 2), _p('C3', 1, 'Q3', 1, 2)), 'TMF_PWM': _t('FP_', [], ['OUT'], 'Q3', 3, (), _p('C2', 1, 'Q1', 1, 2), _p('C1', 2, 'Q2', 1, 2), _p('C3', 1, 'Q3', 1, 2)),
 'TMF_VCO': _t('FV_', ['CTRL'], ['OUT'], 'Q4', 3, (), _p('C2', 1, 'Q1', 1, 2), _p('C1', 2, 'Q2', 1, 2), _p('C3', 1, 'Q4', 1, 2), _p('C6', 1, 'Q3', 1, 2)), 'TMF_ONESHOT': _t('FO_', ['TRIG'], ['OUT'], 'Q3', 3, (), _p('C2', 2, 'Q3', 1, 2), _p('C3', 1, 'Q2', 1, 2)),
 'TMF_DELAY': _t('FD_', ['IN'], ['OUT'], 'Q3', 2, ('C3', 'C4'), _p('C1', 1, 'Q1', 1, 2), _p('C2', 1, 'Q3', 1, 2)), 'TMF_WATCHDOG': _t('FW_', ['KICK'], ['RST_N'], 'Q4', 2, ('C4', 'C5'), _p('C2', 1, 'Q2', 1, 2), _p('C3', 1, 'Q4', 1, 2)),
 'TMF_LATCH': _t('FL_', ['SET', 'RST'], ['Q', 'Q_N'], '', 0, (), _p('C1', 1, 'Q1', 1, 2), _p('C2', 1, 'Q2', 1, 2), _p('C3', 1, 'Q3', 1, 2), _p('C4', 1, 'Q4', 1, 2)),
})

for _n, _g in (('TMF_WATCHDOG', .9), ('TMO_ONESHOT', .9), ('TMR_VCO_LTC6990', .9), ('TMO_PWM', .8)): CFG[_n]['gap'] = _g
CFG['TMR_ONESHOT_74HC4538'].update(fixed=C0, aspect=1)
CFG['TMR_WAKE_TPL5110'].update(width={'WK_VOUT': 1.0, 'VDD': .8}, wide_first=1, gap=.85); CFG['TMR_WAKE_TPL5110']['pairs'] += [_p('C4', 1, 'Q1', 2, 3)]
CFG['TMR_ONESHOT_74HC4538']['gap'] = .9
