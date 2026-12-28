import rf_blocks as F
N, I = {}, {}
LINE = 'LINE: 50 ohm grounded coplanar line, 1.2 mm wide with 0.2 mm gap, for 2-layer FR4 of 1.6 mm (50.8 ohm calculated). For a 4-layer board with 0.21 mm to the first ground plane use 0.38 mm wide. Keep the ground plane under the line unbroken.'
def A(n, title, info, kw, part, body):
    N[n] = f'{n} - {title}\n{body.strip()}\n{LINE}'; I[n] = (info, kw + ' rf 50 ohm 868 MHz 915 MHz', part)
A('RF_ANT_MATCH', 'antenna connector with pi matching network and ESD protection, up to 2.5 GHz.', 'Pi matching network with U.FL connector and low-capacitance ESD diode', 'antenna matching pi network u.fl ipex esd', F.UFL, '''
CONNECT: radio on MA_RF. The antenna is on J1, or on MA_ANT for a chip or PCB antenna.
START: fit L1 = 0R, and C1 and C2 not fitted. Measure the antenna with a network analyser in the final housing, then choose the parts.
PARTS: every position takes a 0402 capacitor or inductor.
ESD: D1 adds 0.4 pF, which costs 0.01 dB at 868 MHz and 0.1 dB at 2.45 GHz (simulated). The TI part is 0.13 pF and allows up to +20 dBm.
LAYOUT: J1 near the board edge. Remove the ground plane under a chip antenna only as its data sheet says.''')
A('RF_ATTENUATOR', 'resistive pi attenuator, 10 dB, DC to about 3 GHz.', 'Pi attenuator 10 dB, 0402 resistors, with value table 3-20 dB', 'attenuator pad pi', F.rr(71.5), '''
USE: sets a level, improves the match between two stages, protects a receiver input.
VALUES: series R1 and both shunt resistors R2, R3 -
3 dB: 17.8R and 294R. 6 dB: 37.4R and 150R. 10 dB: 71.5R and 95.3R. 20 dB: 249R and 61.9R.
POWER: with 63 mW per 0402 resistor the limit is about +19 dBm at 10 dB.
SIMULATED: 10.07 dB.''')
A('RF_BIAS_TEE', 'bias tee, feeds an active antenna or an amplifier through the RF line. 300 MHz to 1.6 GHz, up to 100 mA.', 'Bias tee for active antennas, 300 MHz-1.6 GHz, 100 mA', 'bias tee active antenna gnss gps lna supply', F.CHK, '''
CONNECT: receiver on BT_RF (no DC), antenna on BT_RF_DC (RF plus DC), supply on BT_VDC (3 V to 5 V).
USE: GPS and other GNSS active antennas, amplifiers at the end of a cable.
LOSS: 0.24 dB at 315 MHz, 0.04 dB at 868 MHz, 0.02 dB at 1575 MHz (simulated, without the self resonance of L1).
SHORT CIRCUIT: R1 limits the current but overheats in a permanent short. If the cable can be shorted by users, feed BT_VDC from a current-limited switch.
R1: loses 0.1 V per 10 mA.
LAYOUT: L1 stands directly on the line, C2 at its other end.''')
A('RF_LPF', 'harmonic low-pass filter for 868 and 915 MHz transmitters, 5th order.', '5th order low-pass harmonic filter, 868/915 MHz, 0402 LC', 'low pass filter harmonic lpf', F.rl(10), '''
SIMULATED with real inductor losses (Q = 24): 0.8 dB at 868 MHz, 0.85 dB at 915 MHz. Second harmonic -24 dB at 1736 MHz and -27 dB at 1830 MHz, third harmonic -44 dB.
LOWER LOSS: use wire wound inductors (Murata LQW15AN, same size), about 0.4 dB less.
OTHER BANDS: multiply all values by 890 / f in MHz. 433 MHz: C1 = C3 = 6.8 pF, C2 = 13 pF, L1 = L2 = 20 nH.
PLACE: after the power amplifier or the switch, before the antenna matching.
LAYOUT: pads and tracks change the result. Check the finished board with a network analyser. Each capacitor has its own ground via next to its pad.''')
A('RF_SAW_BPF', 'SAW band-pass filter for the 863 to 870 MHz band.', 'SAW band-pass filter 863-870 MHz, 3x3 mm, 50 ohm', 'saw filter band pass receiver front end', F.SAW, '''
USE: in front of a receiver or LNA, against mobile phone signals and other strong transmitters.
FILTER: 50 ohm in and out. L1 and L2 are optional tuning positions and are not fitted. Typical loss 2.3 dB (data sheet).
OTHER BANDS: this 3.0 x 3.0 mm package with pin 2 in, pin 5 out is common. Parts for 315, 433 and 915 MHz exist. Check the pinout of every part before ordering.
SECOND SOURCE: SF2137E-2 is centred at 869 MHz, not 866.5 MHz. Check that its band fits.
POWER: only for receive or low power, usually +10 dBm to +15 dBm at most.
NOT SIMULATED: no model of the SAW filter is available.
LAYOUT: ground pads 1, 3, 4 and 6 each get their own vias. Input and output stay apart, otherwise signal leaks around the filter.''')
A('RF_BALUN', 'lumped balun, 50 ohm single-ended to 100 ohm differential, 868 / 915 MHz.', 'Lumped LC lattice balun 50 ohm to 100 ohm differential, 868/915 MHz', 'balun lattice differential', F.rl(13), '''
CONNECT: BL_SE is 50 ohm single-ended. BL_P and BL_N go to a 100 ohm differential input or output.
SIMULATED: both outputs are equal within 0.7 dB and 178 degrees apart at 868 MHz, and within 0.3 dB and 178 degrees at 915 MHz. Loss 0.3 dB.
OTHER IMPEDANCE: L = sqrt(50 x Zdiff) / (2 pi f), C = 1 / (2 pi f x sqrt(50 x Zdiff)).
DC: BL_N is connected to GND through L2, and BL_P has a DC path to BL_SE. Add 100 pF in series where the chip has a DC level on its RF pins.
RADIO CHIPS: many need a different impedance than 100 ohm. Use the network from their data sheet first.
LAYOUT: BL_P and BL_N have equal length.''')
A('RF_SPLITTER', 'two-way Wilkinson splitter and combiner, 868 / 915 MHz.', 'Lumped two-way Wilkinson power splitter / combiner 868/915 MHz', 'wilkinson splitter combiner divider', F.rl(13), '''
CONNECT: SP_COM is the common port, SP_1 and SP_2 are the two halves. It works in both directions.
SIMULATED: -3.4 dB per output at 868 MHz and 915 MHz (3.0 dB is the split itself). Isolation between the outputs 30 dB at 868 MHz and 27 dB at 915 MHz.
OTHER BANDS: multiply L and C by 890 / f in MHz.
POWER: as a splitter R1 stays cold. As a combiner of unequal signals R1 takes up to half the power, 63 mW at most.
LAYOUT: the two branches are symmetrical. Keep them so.''')
A('RF_GAIN_BLOCK', 'gain block amplifier 5 V, about 22 dB at 900 MHz, output up to +20 dBm.', 'RF gain block 5 V SOT-89, 22 dB at 900 MHz', 'gain block amplifier driver mmic', F.AMP, '''
CONNECT: GB_IN and GB_OUT are 50 ohm and DC blocked. GB_5V needs a clean 5 V supply, about 100 mA.
VALUES from the distributor data of the ADL5611 at 900 MHz: gain 22 dB, output 1 dB compression +21 dBm, 94 mA.
SECOND SOURCE: GVA-84+ has the same pinout, 5 V supply and similar gain. Its current is slightly higher.
BAND: with 68 nH and 100 pF good from 300 MHz to 1.6 GHz. For lower frequencies use a larger L1, C1 and C2.
INPUT LEVEL: 0 dBm gives the full output. Do not exceed the maximum input level of the data sheet.
HEAT: 0.5 W. The vias under the tab carry it away and must stay.
STABILITY: keep the vias at pin 2 and the tab directly at the pads.
NOT SIMULATED: the passives follow the usual application circuit.''')
A('RF_TR_SWITCH', 'transmit / receive antenna switch with PIN diodes, 868 / 915 MHz, up to +20 dBm.', 'PIN diode transmit/receive antenna switch 868/915 MHz, single control line', 'antenna switch pin diode transmit receive spdt', F.PIN, '''
CONNECT: transmitter on TR_TX, receiver on TR_RX, antenna on TR_ANT. TR_TXEN high (3.3 V, 10 mA) = transmit, low = receive.
HOW: in transmit both diodes conduct. D2 shorts the receiver side, and L1, C6 and C7 (a quarter wave) turn this short into an open circuit at the antenna.
SIMULATED: transmit loss 0.6 dB, receiver protected by 29 dB. Receive loss 0.6 dB, transmitter isolated by 18 dB.
CONTROL: TR_TXEN needs a pin that can supply 10 mA. For 5 V control change R1 to 330R.
POWER: up to +20 dBm. For more power increase the diode current, and check it.
CURRENT: 10 mA only while transmitting, zero in receive.
OTHER BANDS: L1 = 50 / (2 pi f), C6 = C7 = 1 / (2 pi f x 50), minus the 0.4 pF of the diode at C7.
LAYOUT: D2 and C7 have their own ground vias. Keep the TX and RX lines apart.''')
A('RF_DETECTOR', 'diode power detector for transmit level monitoring, -10 dBm to +13 dBm, 300 MHz to 1 GHz.', 'Schottky diode RF power detector, voltage doubler, -10 to +13 dBm', 'power detector envelope diode rssi schottky', F.DET, '''
CONNECT: signal on PD_RF, DC output on PD_OUT to an ADC or op amp with more than 1 Mohm input.
SIMULATED at 868 MHz: -10 dBm gives 37 mV, 0 dBm gives 0.33 V, +10 dBm gives 1.6 V.
BELOW -15 dBm the output is only about 1 mV. Use a logarithmic detector IC for that.
MAXIMUM: +15 dBm, because the diodes are rated 4 V.
MATCH: R2 terminates the line, so all power ends in the detector. To monitor a transmitter take the signal through a coupler or through 1 kohm from the line.
ACCURACY: the output changes with temperature and between parts. Calibrate at two levels, and measure the temperature if you need better than about 1 dB.
RESPONSE: about 20 us. For amplitude modulation use a smaller R3.
SECOND SOURCE: 1PS76SB17 has more capacitance and is less sensitive. Recalibrate when you change the part.
LAYOUT: C1, D1 and D2 as close together as possible.''')
