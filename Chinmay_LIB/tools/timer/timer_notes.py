"""notes and block info for the timer family"""
import timer_blocks as T
F, O = T.F, T.O; N, I = {}, {}
def A(n, title, info, kw, part, body): N[n] = f'{n} - {title}\n{body.strip()}'; I[n] = (info, kw + ' timer', part)
SUPT = 'SUPPLY: VDD 2.25 V to 5.5 V.'; TBL = 'LAYOUT: R3 right at the SET pin, R1 and R2 at the DIV pin, no other tracks near them. C1 next to pin 5.'
SUPD = 'SUPPLY: VDD 3 V to 5.5 V.'; SIM = 'CHECKED: ngspice with generic MOSFET models. Verify on the bench before you rely on the limits.'
A('TMR_CLOCK_LTC6991', 'slow clock, 1 Hz as fitted, 1 ms to 9.5 h period.', 'Resistor-programmed low-frequency clock, 1 Hz fitted, 1 ms to 9.5 h', 'astable low frequency oscillator TimerBlox LTC6991', T.L1, f'''
PERIOD: T = NDIV x (R3 / 50k) x 1.024 ms. Fitted: NDIV 512, R3 95.3k = 1.0 s, 50 % duty.
CHANGE IT: keep R3 between 50k and 800k. NDIV is set by R1 / R2: 64 = 976k / 182k, 512 = 1M / 280k, 4096 = 1M / 392k.
RESET: LC_RST high holds the output low. The clock runs when it is low or open.
{SUPT}
{TBL}''')
A('TMR_VCO_LTC6990', 'voltage-controlled oscillator, 124 kHz to 10 kHz for 0 V to 2 V.', 'Voltage-controlled oscillator, 10-124 kHz for 0-2 V, falling slope', 'VCO oscillator TimerBlox LTC6990', T.L0, f'''
FREQUENCY: f = 1 MHz x 50k x I / (NDIV x 1 V) with I = 1 V / R3 + (1 V - VCTRL) / R7. NDIV is 8.
AS FITTED: 124 kHz at 0 V, 67 kHz at 1 V or with VO_CTRL open, 10 kHz at 2 V. A higher voltage gives a lower frequency.
LIMIT: keep VO_CTRL between 0 V and 2 V. Drive it from a low-impedance source, such as an op amp or a DAC.
FIXED CLOCK: leave out R7. Then f = 1 MHz x 50k / (8 x R3).
ENABLE: VO_EN low stops the output. It is on when open.
{SUPT}
{TBL} Keep VO_CTRL away from VO_OUT.''')
A('TMR_PWM_LTC6992', 'voltage-controlled PWM, 25 kHz, 0 % to 100 %.', 'Voltage-controlled PWM generator, 25 kHz, 0-1 V control', 'PWM generator dimmer motor fan TimerBlox LTC6992', T.L2, f'''
DUTY: D = (VMOD - 0.1 V) / 0.8 V. 0.1 V gives 0 %, 0.5 V gives 50 %, 0.9 V gives 100 %.
FREQUENCY: f = 1 MHz x 50k / (NDIV x R3). Fitted: NDIV 16, R3 124k = 25.2 kHz, above hearing.
CONTROL: PW_MOD is filtered by R4 and C1 (1.6 kHz). Open means 0 %. For a 0 V to 3.3 V source, add a divider in front.
{SUPT}
{TBL}''')
A('TMR_ONESHOT_LTC6993', 'one-shot, 1 ms pulse as fitted, 1 us to 34 s.', 'Resistor-programmed one-shot, 1 ms pulse fitted, rising edge', 'monostable one-shot pulse generator TimerBlox LTC6993', T.L3, f'''
PULSE: t = NDIV x (R3 / 50k) x 1 us. Fitted: NDIV 512, R3 97.6k = 1.0 ms.
TRIGGER: a rising edge on OS_TRIG starts one pulse. Edges during the pulse are ignored.
OTHER VERSIONS, same footprint: LTC6993-2 restarts on every edge, which makes a missing-pulse detector. LTC6993-3 and -4 are the same two with a falling edge.
CHANGE IT: keep R3 between 50k and 800k. R1 / R2 set NDIV, see the DIVCODE table in the data sheet.
{SUPT}
{TBL}''')
A('TMR_DELAY_LTC6994', 'edge delay and debounce, 20 ms as fitted.', 'Edge delay and debouncer, both edges, 20 ms fitted', 'delay debounce noise discriminator TimerBlox LTC6994', T.L4, f'''
DELAY: t = NDIV x (R3 / 50k) x 1 us. Fitted: NDIV 4096, R3 243k = 19.9 ms, on both edges.
DEBOUNCE: a pulse shorter than the delay never reaches DB_OUT. Suits a push button or a limit switch.
ONE EDGE ONLY: the LTC6994-1 has the same footprint and delays one edge.
SWITCH TO GND: add a pull-up at DB_IN. The block has a 100k pull-down for logic inputs.
{SUPT}
{TBL}''')
A('TMR_POR_LTC6995', 'power-on reset and long delay, 1 s as fitted.', 'Power-on reset and long start delay, 1 s fitted', 'power-on reset sequencer long timer TimerBlox LTC6995', T.L5, f'''
FUNCTION: PR_OUT is low at power-up and goes high after 1 s. It then stays high.
DELAY: half a period, t = NDIV x (R3 / 50k) x 0.512 ms = R3 / 190.7k in seconds at NDIV 512. Fitted 191k = 1.0 s.
HOW: R3 returns to the output. When PR_OUT is high, R3 has no current and the oscillator stops.
RESTART: pull PR_RST_N low, by logic, open drain or a button. The delay starts again when it goes high.
FREE RUNNING: connect R3 to GND to get a slow clock.
{SUPT}
{TBL}''')
A('TMR_ASTABLE_555', '555 oscillator, 1 kHz as fitted.', 'CMOS 555 astable, 1 kHz, 53 % duty', 'astable oscillator 555 TLC555', T.T555, '''
FREQUENCY: f = 1.44 / ((R3 + 2 x R4) x C2) = 986 Hz. Duty = (R3 + R4) / (R3 + 2 x R4) = 53 %.
CHANGE IT: scale R4 or C2. Keep R3 at 1k or more. C2 should be C0G.
ENABLE: AS_EN low stops the oscillator with the output low. It runs when open.
SUPPLY: VDD 2 V to 15 V for the timer. The fitted capacitors limit VDD to 12 V.
WHEN TO USE: cheapest option. Expect a few percent of error, from C2.
LAYOUT: C2 between pins 6 and 1, C1 at pin 5, C3 at pin 8.''')
A('TMR_ONESHOT_555', '555 one-shot, 10 ms as fitted.', 'CMOS 555 one-shot, 10 ms, falling edge', 'monostable one-shot 555 TLC555', T.T555, '''
PULSE: t = 1.1 x R3 x C2 = 10 ms.
TRIGGER: a falling edge on MS_TRIG_N. R4, C3 and R5 turn it into a 10 us pulse, so a long low level does not stretch the output. D1 stops the kick above VDD.
RESET: MS_RST_N low ends the pulse at once. Open means enabled.
SUPPLY: VDD 2 V to 15 V for the timer. The fitted capacitors limit VDD to 12 V.
LONG PULSES: use a counter or the LTC6993, not a large electrolytic capacitor.
LAYOUT: C2 between pins 6 and 1, C1 at pin 5, C4 at pin 8.''')
A('TMR_ONESHOT_74HC4538', 'two precise one-shots, 10 ms each as fitted.', 'Dual one-shot 74HC4538: one ignores new triggers, one restarts', 'monostable retriggerable missing pulse 74HC4538', T.H4538, '''
PULSE: t = 0.7 x R x C = 10 ms. R1, C1 for channel A, R6, C2 for channel B. Keep R between 2k and 1M.
CHANNEL A ignores triggers while its pulse runs.
CHANNEL B restarts on every trigger. With pulses faster than 10 ms, DM_Q_B stays high. When they stop it goes low: a missing-pulse detector.
TRIGGER: rising edge. RESET: DM_RST_N_A and DM_RST_N_B low end the pulse.
SUPPLY: VDD 3 V to 6 V. C1 and C2 are X7R, so expect up to 15 % drift. Use film or C0G for precision.
LAYOUT: C1 at pins 1 and 2, C2 at pins 14 and 15.''')
A('TMR_LONG_74HC4060', 'long timer, about 20 s as fitted, up to hours.', 'Long timer: RC oscillator with 14-stage divider, single run', 'long delay counter oscillator 74HC4060', T.H4060, '''
TIME: the oscillator runs at about 1 / (2.2 to 2.5 x R1 x C1) = 400 to 455 Hz. LT_Q14 goes high after 8192 clocks = 18 to 21 s.
SINGLE RUN: D1 stops the oscillator when LT_Q14 is high. Pulse LT_RST high to start again. Without D1 it runs for ever and all outputs are clocks.
TAPS: LT_Q4, Q8, Q10, Q12, Q13 divide by 16, 256, 1024, 4096, 8192.
CHANGE IT: R1 from 10k to 1M, R2 at least twice R1. LT_OSC takes an external clock if R1, R2 and C1 are left out.
POWER-UP: the counter can start at any count. Pulse LT_RST after power-up.
SUPPLY: VDD 3 V to 6 V.
LAYOUT: R1, R2 and C1 at pins 9, 10 and 11, away from the outputs.''')
A('TMR_SEQ_74HC4017', 'sequencer, 10 steps, one output high at a time.', 'Ten-step sequencer, one-hot outputs, 74HC4017', 'multistable sequencer ring counter decade 74HC4017', T.H4017, '''
FUNCTION: every rising edge on SQ_CLK moves the high level to the next output, SQ_Q0 to SQ_Q9, then back to SQ_Q0.
FEWER STEPS: connect SQ_MOD to the first output you do not want. SQ_MOD to SQ_Q4 gives 4 steps.
RESET: SQ_RST high returns to SQ_Q0. C1 and R4 do this at power-up, in about 10 ms.
HOLD: SQ_HOLD high ignores the clock. SQ_CARRY clocks the next 4017.
CLOCK: needs clean edges. Use any clock or one-shot block of this family.
SUPPLY: VDD 3 V to 6 V. Outputs give a few mA: add a MOSFET for a load.''')
A('TMR_WAKE_TPL5110', 'power-cycles a load every minute, 35 nA timer.', 'Nano-power wake-up timer with load switch, 1 min fitted', 'wake timer battery sensor load switch TPL5110', T.W110, '''
FUNCTION: every 60 s the timer turns Q1 on and powers WK_VOUT. The load sets WK_DONE high when finished and the power goes off.
NO DONE: the power goes off shortly before the next cycle.
INTERVAL: R2 22k = 60 s. 5.2k = 1 s, 11.3k = 10 s, 57.4k = 10 min, 124.9k = 1 h, 170k = 2 h. Use 1 %.
ONE SHOT: WK_MODE low gives a single power-on. Open means repeat.
MANUAL: WK_MAN to VDD for 20 ms or more, by a button, powers the load now.
SOFT START: C1 slows the gate. Keep the load capacitance below about 100 uF.
SUPPLY: VDD 2.5 V to 5.5 V with this MOSFET.
LAYOUT: R2 at pin 3 with no other tracks near it. Wide copper from VDD through Q1 to WK_VOUT.''')
A('TMR_WATCHDOG_TPL5010', 'watchdog with wake-up, 10 s as fitted, 35 nA.', 'Nano-power watchdog and wake timer, 10 s fitted', 'watchdog supervisor wake timer TPL5010', T.W10, '''
FUNCTION: WT_WAKE gives a 20 ms pulse every 10 s. Answer with a rising edge on WT_DONE.
MISSED: if WT_DONE does not come at least 20 ms before the next pulse, WT_RST_N goes low for 320 ms.
INTERVAL: R1 11.3k = 10 s. 5.2k = 1 s, 22k = 60 s, 57.4k = 10 min, 124.9k = 1 h, 170k = 2 h. Use 1 %.
MANUAL RESET: WT_MAN to VDD for 20 ms or more, by a button.
OUTPUT: WT_RST_N is open drain with a 100k pull-up, so it can share the reset line.
SUPPLY: VDD 1.8 V to 5.5 V.
LAYOUT: R1 at pin 3, no other tracks near it. C1 at pin 1.''')
A('TMR_RTC_DS3231M', 'real-time clock with I2C, alarms and battery input.', 'Real-time clock, 5 ppm, I2C, alarm output, battery backup', 'RTC timekeeping clock calendar I2C DS3231M', T.RTC, '''
FUNCTION: date and time, two alarms. 5 ppm is about 0.4 s per day. No crystal needed.
BATTERY: RT_VBAT to a 3 V coin cell. Without a battery connect RT_VBAT to GND.
I2C: address 0x68. R1 and R2 are not fitted. Fit them if the bus has no pull-ups.
ALARM: RT_INT_N goes low on an alarm, or gives a 1 Hz square wave. RT_32K is a 32 kHz clock. Both are open drain with a pull-up.
RESET: RT_RST_N is low when VDD fails and accepts a button to GND.
SUPPLY: VDD 2.3 V to 5.5 V.
LAYOUT: C2 at pin 2. Keep fast tracks away from the part.''')
A('TMO_ASTABLE', 'op-amp square wave, 1 kHz.', 'Op-amp relaxation oscillator, 1 kHz, 50 % duty', 'astable oscillator op amp Schmitt', O.GP1, f'''
FREQUENCY: f = 0.72 / (R4 x C1) = 1 kHz. Simulated 1.005 kHz at 3.3 V and at 5 V, 50 % duty.
WHY IT IS STABLE: R1, R2, R3 set the switching points to 1/3 and 2/3 of VDD, so the supply cancels.
CHANGE IT: scale R4 or C1. Good to about 50 kHz. Keep R4 above 10k.
{SUPD}
LAYOUT: C1 and R4 at pin 4, away from OA_OUT.''')
A('TMO_VCO', 'op-amp voltage-controlled oscillator, 1.5 kHz per volt.', 'Op-amp VCO, linear 1.5 kHz/V at 5 V, square and triangle outputs', 'VCO oscillator triangle op amp integrator', O.GP2, f'''
FREQUENCY: about 1.5 kHz per volt at VDD 5 V: 0.1 V = 150 Hz, 1 V = 1.5 kHz, 5 V = 7.4 kHz (simulated).
SUPPLY: the slope goes with 1 / VDD. At 3.3 V it is 2.3 kHz per volt. Use a regulated VDD.
OUTPUTS: OV_OUT square wave. OV_TRI triangle: load it with 100k or more.
HOW: U1A integrates the control voltage up or down, Q1 selects the direction, U1B switches at both ends.
RANGE: scale C4. Half the value gives twice the frequency.
{SUPD}
LAYOUT: C4 and R3 at pin 2, short. Keep OV_OUT away from them.''')
A('TMO_PWM', 'op-amp voltage-controlled PWM, 10 kHz.', 'Op-amp PWM generator, 10 kHz, control 0 V to VDD', 'PWM generator dimmer motor op amp', O.GP2, f'''
DUTY: D = VCTRL / VDD. Simulated at 3.3 V: 0.33 V = 10 %, 1.65 V = 50 %, 2.97 V = 90 %. 0 V = off, VDD = fully on.
OPEN INPUT: R5, R6, R7 hold it at 50 %. Use R6 not fitted for 0 % when open.
FREQUENCY: f = 0.72 / (R4 x C3) = 10 kHz. Stay below 20 kHz: the op amp needs about 0.5 us per edge.
OP_RAMP: test point for the ramp. Do not load it.
{SUPD}
LAYOUT: C3 and R4 at pins 2 and 6, away from OP_OUT.''')
A('TMO_ONESHOT', 'op-amp one-shot, 1 ms.', 'Op-amp one-shot, 1 ms, rising edge', 'monostable one-shot pulse op amp', O.GP1, f'''
PULSE: 1.02 ms at 3.3 V, 0.98 ms at 5 V (simulated). Scale R3 or C2.
TRIGGER: a rising edge on OO_TRIG from 3.3 V or 5 V logic, equal to VDD. The length of the trigger does not matter.
REST TIME: wait at least 5 ms between triggers (calculated). Earlier triggers give a different pulse length.
POWER-UP: C3 keeps the output low while VDD rises.
D2 clamps the timing node to the supply at both ends of the pulse.
{SUPD}
LAYOUT: C2, R3 and D2 at pin 3.''')
A('TMO_DELAY', 'op-amp delay and debounce, 20 ms.', 'Op-amp edge delay and debouncer, 20 ms on both edges', 'delay debounce op amp Schmitt', O.GP2, f'''
DELAY: t = 1.1 x R3 x C3 = 20 ms on both edges. Simulated 20.1 ms and 20.0 ms.
DEBOUNCE: a pulse shorter than the delay does not pass.
OUTPUTS: OD_OUT follows the input, OD_OUT_N is its inverse. Do not load OD_OUT_N with less than 10k.
INPUT: logic level equal to VDD. For a switch to GND add a 10k pull-up.
{SUPD}
LAYOUT: R3 and C3 at pin 2.''')
A('TMO_WATCHDOG', 'op-amp watchdog, 1.1 s.', 'Op-amp watchdog, reset low after 1.1 s without a pulse', 'watchdog missing pulse op amp', O.GP1, f'''
FUNCTION: every rising edge on OW_KICK empties C2. If none comes for 1.1 s (simulated), OW_RST_N goes low and stays low until the next edge.
STUCK INPUT: a constant high or constant low both count as missing.
POWER-UP: OW_RST_N is high at first, so the processor has 1.1 s to give the first pulse.
NOT A RESET PULSE: a processor held in reset cannot restart itself. For that, feed OW_RST_N into a one-shot block, or use TMR_WATCHDOG_TPL5010.
TIME: t = 1.1 x R5 x C2. C2 is X7R: expect 0.9 s to 1.4 s.
{SUPD}
LAYOUT: C2 and R5 at pin 4.''')
A('TMO_LATCH', 'op-amp set / reset latch.', 'Op-amp bistable, set and reset inputs, starts reset', 'bistable latch flip-flop set reset op amp', O.GP1, f'''
FUNCTION: a high pulse on OL_SET makes OL_Q high, a high pulse on OL_RST makes it low. It holds in between.
PULSE: 20 us or longer, level equal to VDD.
POWER-UP: starts with OL_Q low, because C2 lifts the threshold while VDD rises.
BOTH HIGH: not allowed, the result depends on the levels.
{SUPD}
LAYOUT: C1 at pin 3. Keep the inputs away from noisy tracks.''')
A('TMF_ASTABLE', 'MOSFET astable, 1 kHz.', 'Two-MOSFET astable multivibrator, 1 kHz', 'astable multivibrator mosfet discrete blinker', T.LV, f'''
FREQUENCY: 1 kHz typical, 0.82 ms to 1.22 ms over MOSFET threshold and supply (simulated). Use an IC when it has to be exact.
HOW: Q1 and Q2 switch each other through C1 and C2. Q3 is the output buffer.
CLAMP: the LEDs D2 and D3 hold each gate at 1.6 V, so the swing always starts at the same voltage. Without them the circuit does not oscillate properly.
START: D1 feeds R3 and R4 from the higher drain, so it cannot get stuck with both MOSFETs on.
CHANGE IT: scale C1 and C2 together. For an LED blinker use 1 uF.
{SUPD} Q1, Q2: threshold 1.1 V or less, no ESD diode at the gate.
{SIM}
LAYOUT: keep the two halves alike, C1 and C2 short.''')
A('TMF_VCO', 'MOSFET voltage-controlled oscillator, 2 kHz to 6 kHz.', 'MOSFET VCO, 2.5 V to 5 V control', 'VCO oscillator multivibrator mosfet discrete', T.LV, f'''
FREQUENCY at VDD 5 V: 2.5 V = 2.0 kHz, 3 V = 2.9 kHz, 4 V = 4.5 kHz, 5 V = 6.1 kHz (simulated).
RANGE: control from 2.5 V to 5 V. Lower voltages were not checked. The curve is monotonic but not accurate and shifts with the MOSFET threshold.
USE: tones, sirens, coarse control inside a loop. For a linear VCO use TMO_VCO or TMR_VCO_LTC6990.
HOW: Q3 is a source follower that sets the charging current of C1 and C2.
SUPPLY: VDD 5 V.
{SIM}
LAYOUT: keep the two halves alike, C1 and C2 short.''')
A('TMF_PWM', 'MOSFET PWM generator with trimmer, 10 kHz.', 'MOSFET PWM generator, trimmer 14 % to 86 %, 10 kHz', 'PWM generator dimmer multivibrator mosfet discrete', T.LV, f'''
DUTY: RV1 sets 14 % to 86 % (simulated at 5 V). The frequency is 10.5 kHz in the middle and 12 kHz at the ends.
HOW: RV1 moves resistance from one timing side to the other, so the sum stays the same.
CLAMP: the LEDs D2 and D3 hold each gate at 1.6 V, so the swing always starts at the same voltage.
OUTPUT: FP_OUT drives a logic input. For a load follow it with FET_LS_SWITCH.
{SUPD} Q1, Q2: threshold 1.1 V or less, no ESD diode at the gate.
{SIM}
LAYOUT: keep the two halves alike, C1 and C2 short.''')
A('TMF_ONESHOT', 'MOSFET one-shot, 1 ms.', 'MOSFET one-shot, 1 ms, rising edge', 'monostable one-shot pulse mosfet discrete', T.LV, f'''
PULSE: 1 ms typical, 0.84 ms to 1.2 ms over MOSFET threshold and supply (simulated). Scale C2 or R4.
TRIGGER: a rising edge on FO_TRIG, 3.3 V or 5 V. The length of the trigger does not matter.
HOW: Q1 pulls C2 down, Q3 turns off for the time of R4 and C2, and Q2 holds the state meanwhile.
CLAMP: the LED D1 holds the gate of Q3 at 1.6 V, so the pulse starts at the same voltage at any supply.
{SUPD} Q3: threshold 1.1 V or less, no ESD diode at the gate.
{SIM}
LAYOUT: C2, R4 and D1 at the gate of Q3.''')
A('TMF_DELAY', 'MOSFET delay and debounce, about 18 ms.', 'MOSFET edge delay and debouncer, about 18 ms', 'delay debounce schmitt mosfet discrete', F.BSS, f'''
DELAY: 18 ms on the rising edge, 16 ms to 19 ms on the falling edge (simulated over threshold and supply).
DEBOUNCE: a pulse shorter than the delay does not pass. FD_OUT follows the input.
HOW: Q1 and Q2 form a comparator with hysteresis. The divider R6, R7 sets the switching point, not the MOSFET threshold alone.
CHANGE IT: scale C1. 1 uF gives about 0.18 s.
CURRENT: 0.1 mA.
{SUPD}
{SIM}
LAYOUT: C1 at the gate of Q1. Q1 and Q2 close together.''')
A('TMF_WATCHDOG', 'MOSFET watchdog, about 0.85 s.', 'MOSFET watchdog, reset low after about 0.85 s without a pulse', 'watchdog missing pulse mosfet discrete', F.BSS, f'''
FUNCTION: every rising edge on FW_KICK empties C2. If none comes for 0.78 s to 0.86 s (simulated), FW_RST_N goes low until the next edge.
STUCK INPUT: a constant high or constant low both count as missing.
POWER-UP: FW_RST_N is high at first, so the processor has that time to give the first pulse.
NOT A RESET PULSE: a processor held in reset cannot restart itself. Feed FW_RST_N into a one-shot block for that.
TIME: scale C2 or R5. C2 is X7R: add 20 % tolerance.
{SUPD}
{SIM}
LAYOUT: C2 at the gate of Q2. Q2 and Q3 close together.''')
A('TMF_LATCH', 'MOSFET set / reset latch.', 'MOSFET bistable, set and reset inputs, starts reset', 'bistable latch flip-flop set reset mosfet discrete', F.BSS, f'''
FUNCTION: a high pulse on FL_SET makes FL_Q high, a high pulse on FL_RST makes it low. FL_Q_N is the inverse.
PULSE: 0.1 ms or longer (simulated), 3.3 V or 5 V logic.
POWER-UP: starts with FL_Q low, because C1 is larger than C2.
CURRENT: about 1 mA in either state, through R1 or R2. Use 47k for a battery, with slower edges.
OUTPUT: 4.7k pull-up. Drive a MOSFET or a logic input, not a load.
{SUPD}
{SIM}''')
