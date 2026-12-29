import fet_blocks as F
N, I = {}, {}
def A(n, title, info, kw, part, body):
    N[n] = f'{n} - {title}\n{body.strip()}'; I[n] = (info, kw + ' mosfet discrete', part)
A('FET_LS_SWITCH', 'low-side switch for relays, solenoids, LEDs and small motors, up to 24 V and 2 A.', 'Low-side N-MOSFET switch with flyback diode and gate RC, 24 V 2 A, 3.3 V logic', 'low side switch relay solenoid flyback', F.NF, '''
CONNECT: the load goes from LS_VLOAD to LS_OUT. The switch closes to GND when LS_IN is high. It is off when LS_IN floats.
DRIVE: 3.3 V or 5 V logic. The switch reacts in about 0.2 us (simulated), so PWM to about 50 kHz is fine.
FLYBACK: D1 carries the coil current when Q1 turns off. For a resistive load D1 can stay unfitted.
RELEASE TIME: D1 slows down a relay or valve. For a fast release put a 12 V zener in series with D1. LS_OUT then reaches LS_VLOAD + 12 V, so keep LS_VLOAD at 12 V or less.
HEAT: at 2 A Q1 loses about 0.15 W. For more than 3 A use a DPAK MOSFET.
LAYOUT: keep the loop D1, C2, Q1 small. Wide copper for LS_OUT, LS_VLOAD and GND.''')
A('FET_HS_SWITCH', 'high-side load switch with soft start, 5 V to 20 V, up to 2 A.', 'High-side P-MOSFET load switch with soft start and logic enable, 5-20 V 2 A', 'high side load switch soft start inrush', F.PFT, '''
CONNECT: supply on HS_VIN, load on HS_VOUT. The switch is on when HS_EN is high (3.3 V or 5 V logic) and off when it floats.
SOFT START: C2 makes the output rise at about 13 V/ms with 12 V in (simulated), so a 100 uF load draws about 1.3 A while it charges. A larger C2 is slower. Keep C3 at least 20 times C2, so the output stays off when the supply is plugged in.
TURN OFF: takes about 20 ms, because R3 discharges C3. Not for PWM.
BELOW 5 V: change R4 to 10k, so the gate gets nearly the full input voltage. Do not do that above 10 V: Q2 allows 12 V from gate to source.
REVERSE CURRENT: the body diode of Q2 conducts from HS_VOUT to HS_VIN. Use FET_BIDIR_SWITCH to block both ways.
LAYOUT: wide copper from HS_VIN through Q2 to HS_VOUT. C2 and C3 beside the gate.''')
A('FET_BIDIR_SWITCH', 'high-side switch that blocks current in both directions, 5 V to 20 V, up to 2 A.', 'Bidirectional blocking high-side switch, two back-to-back P-MOSFETs, 5-20 V 2 A', 'bidirectional switch back to back battery disconnect reverse blocking', F.PFT, '''
CONNECT: BD_A and BD_B are equal. Either can be the source. The switch is on when BD_EN is high and off when it floats.
HOW: the two P-MOSFETs share their sources, so the body diodes point at each other and one always blocks.
USE: battery disconnect, or a supply that must not be fed back from the load.
LOSS: two MOSFETs in series, about 0.1 ohm in total: 0.1 V at 1 A.
SPEED: C2 slows the gate. On and off take a few ms. There is no controlled soft start: for more than 47 uF on the output use FET_HS_SWITCH.
BELOW 5 V: change R4 to 10k. Do not do that above 10 V: the MOSFETs allow 12 V from gate to source.
LAYOUT: wide copper through both MOSFETs. Share the heat between the two drain areas.''')
A('FET_POWER_MUX', 'automatic change-over from a 5 V main supply to a battery (one Li-ion cell), up to 1 A.', 'Automatic power path: main supply through Schottky, battery through P-MOSFET', 'power mux path battery backup change-over load sharing USB', F.PFT, '''
CONNECT: main supply (USB or adapter, 4.5 V to 5.5 V) on PM_VMAIN, battery (3 V to 4.2 V) on PM_VBAT, load on PM_VOUT.
HOW: with main present the load runs through D1 and Q1 is off. When main goes away R1 pulls the gate down and Q1 connects the battery.
OUTPUT: about 4.6 V from 5 V main at 1 A. From the battery the drop is about 0.1 V.
CHANGE-OVER: in simulation with a 4 V battery and 1 A the output dips to about 3.3 V for some microseconds. Add 47 uF on PM_VOUT if the load does not accept that.
RULE: main must stay above the battery voltage. If it can sag below it, the battery feeds PM_VOUT through the body diode of Q1.
NOT INCLUDED: battery protection and charging.
LAYOUT: wide copper for all three power nets.''')
A('FET_EFUSE', 'electronic fuse, trips at about 1.9 A and stays off, 6 V to 16 V.', 'Resettable electronic fuse with P-MOSFET, transistor current sense and latch, about 1.9 A, 6-16 V', 'efuse electronic fuse overcurrent protection latch short circuit', F.PFT, '''
CONNECT: supply on EF_VIN, load on EF_VOUT. EF_EN high turns it on.
TRIP: when the drop on R1 reaches the base voltage of Q2 and Q3, about 0.63 V, they pull the gate of Q1 up and Q3 and Q4 latch. I = 0.63 V / R1. Simulated 1.9 A.
ACCURACY: expect 1.5 A to 2.2 A over parts. The trip current falls by about 0.3 % per degC. For a precise limit use an op amp or an e-fuse IC.
RESET: the latch holds while EF_VIN is present. Remove EF_VIN for a second to reset. EF_EN alone does not reset it.
SHORT CIRCUIT: Q1 is off again after about 20 us (simulated). Until then only R1 and the supply limit the current.
START: the output rises at about 6 V/ms, so 47 uF draws 0.3 A on top of the load. Load plus charging current must stay below 1.4 A.
OTHER CURRENTS: R1 = 0.68R trips at 0.95 A, 1R at 0.6 A. Do not go above 2.5 A with this MOSFET. R1 loses 0.75 W at 1.5 A: give it copper.
LAYOUT: Keep R2, Q2, Q3 and C1 close to R1.''')
A('FET_POWER_LATCH', 'soft power button: a push button turns the supply on, the MCU keeps it on. 4 V to 10 V, up to 2 A.', 'Push-button soft power latch with P-MOSFET, MCU hold and button sense, 4-10 V', 'soft latch power button push button on off', F.PFT, '''
CONNECT: battery or supply on PL_VIN, the system on PL_VOUT, a push button from PL_BTN to GND.
ON: pressing the button turns Q1 on. The firmware must set PL_HOLD high while the button is still pressed.
OFF: the firmware sets PL_HOLD low after the button is released.
BUTTON: PL_SENSE needs a pull-up to the MCU supply (internal is fine). It reads low, about 0.2 V to 0.4 V, while the button is pressed. D1 keeps PL_VIN away from the MCU pin.
OFF CURRENT: only leakage, below 1 uA at room temperature.
MAXIMUM: 10 V, because nearly all of PL_VIN appears from gate to source of Q1, which allows 12 V.
ESD: if the button is reachable by users, add an ESD diode at PL_BTN.
LAYOUT: wide copper from PL_VIN through Q1 to PL_VOUT.''')
A('FET_I2C_SHIFT', 'two-channel bidirectional level shifter for I2C and other open-drain signals, 1.8 V to 5 V.', 'Bidirectional two-channel I2C level shifter with BSS138, 1.8-5 V', 'level shifter i2c smbus open drain bidirectional', F.BSS, '''
CONNECT: LV_VA is the LOWER supply (1.8 V to 3.3 V) with the SDA_A and SCL_A side. LV_VB is the higher supply (up to 5 V) with the SDA_B and SCL_B side.
SPEED: I2C at 100 kHz and 400 kHz. Simulated rise time 0.42 us with 100 pF per side, which is over the 0.3 us limit of 400 kHz mode. For 400 kHz with that much capacitance change the pull-ups to 2.2k.
PULL-UPS: R1 to R4 are part of the shifter and must stay fitted. Other pull-ups on the bus act in parallel.
AT 1.8 V: BSS138 parts with a high threshold (1.5 V maximum) are marginal. Choose one with 1.2 V maximum or less for production.
GATES: tied to the LV_VA supply and never driven, so they have no RC filter.
NOT FOR: push-pull signals above about 1 MHz (SPI, UART at high speed). Use a translator IC.
LAYOUT: put it where the two supply areas meet.''')
A('FET_GATE_DRIVER', 'gate driver for one N-MOSFET or IGBT from 3.3 V logic, 5 V to 15 V gate supply.', 'Discrete non-inverting MOSFET gate driver, complementary emitter follower, 3.3 V logic in, 5-15 V', 'gate driver totem pole emitter follower', F.NPB, '''
CONNECT: logic signal on GD_IN (3.3 V or 5 V, high = MOSFET on), gate supply on GD_VDRV, GD_GATE to the gate. The gate stays low when GD_IN floats.
SPEED: with 12 V and 3 nF the gate rises in 0.13 us, and the delay is 0.35 us on and 0.17 us off (simulated). Good to about 50 kHz with 20 nC to 40 nC MOSFETs.
LEVELS: the gate reaches GD_VDRV - 0.6 V and falls to about 0.5 V.
PEAK CURRENT: about 0.5 A, set by Q3, Q4 and R5. For large MOSFETs or more than 100 kHz use a driver IC.
GATE FILTER: R5 and C3 are the RC at the gate of the external MOSFET. If that sits more than 20 mm away, move R5, C3 and R6 next to its gate.
CURRENT: 5.5 mA from 12 V while the output is low.
LAYOUT: C4 and C5 at Q3. Keep the loop driver, gate, source, GND short and wide.''')
A('FET_HBRIDGE', 'full H-bridge for a DC motor, 6 V to 12 V, up to 1.5 A.', 'Discrete full H-bridge for DC motors, P/N MOSFET pairs, current sense resistor, 6-12 V 1.5 A', 'h-bridge motor driver dc motor full bridge', F.NF, '''
CONNECT: motor between HB_OUT_A and HB_OUT_B. All four inputs are active high and off when they float.
FORWARD: A_HI + B_LO. REVERSE: B_HI + A_LO. BRAKE: A_LO + B_LO. COAST: all low.
WARNING: A_HI and A_LO together short the supply, and so do B_HI and B_LO. Nothing in the hardware prevents it. Use timer outputs with a dead time of at least 10 us (the high side needs 3.3 us to turn off in simulation).
PWM: apply it to the LOW side input, up to about 20 kHz. Keep the high side static.
CURRENT SENSE: HB_ISENSE gives 0.1 V per A over R13. Add an RC filter before the ADC. It reads zero while the motor current freewheels.
RANGE: below 6 V the high side gets less than 3 V gate drive. Stay at 12 V or below: braking pushes HB_VM up and the MOSFETs are rated 30 V.
SUPPLY: add 100 uF or more near C7 for motors above 0.5 A.
LAYOUT: wide copper for HB_VM, both outputs and the sense path. C7, C8 and C9 next to Q2 and Q5.''')
A('FET_CC_SINK', 'voltage controlled constant current sink for LEDs, heaters and small electronic loads, 0 A to 2.5 A.', 'Linear constant-current sink, op amp plus N-MOSFET and 0.1R shunt, 0-2.5 A', 'constant current sink electronic load led driver linear', F.PWR, '''
CONNECT: the load from its supply to CC_LOAD. The control voltage goes to CC_SET. VDDA is 5 V.
SCALE: I = CC_SET x 0.99 A/V: 2.5 V gives 2.48 A. CC_ISENSE gives 0.1 V per A for an ADC.
HEAT: Q1 is linear. P = (voltage at CC_LOAD) x I. Keep it below 1 W with only the copper of this block, about 2 W with 6 cm2 of copper at the drain tab, more with a heatsink. 2.5 A at 5 V is 12.5 W: not possible without a heatsink.
MINIMUM: CC_LOAD needs about 0.5 V at 2.5 A.
SPEED: C1 filters the set point, settling takes about 0.5 ms. That gives a soft start.
STABILITY: R3, R5 and C2 keep the loop stable with the gate capacitance of Q1. Keep them if you change Q1.
OFFSET: the op amp offset of 1.6 mV is 16 mA. For small currents use a precision op amp or a larger R4.
SAFETY: CC_SET low is off, but the op amp offset can leave a few mA. Do not exceed the DC safe operating area of Q1.
LAYOUT: Kelvin connection from R4 to R5. Give the drain tab of Q1 copper on the top.''')
