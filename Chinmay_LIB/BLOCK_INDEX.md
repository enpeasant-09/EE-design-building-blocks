# Block index

Made by `tools/block_index.py`. Do not edit by hand. Search it for a function or a part before you draw a new block.

144 blocks. "DNP" is the number of parts that are not fitted. "Nets" lists the net labels, internal ones included.

## Chinmay_ADC (6)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| ADC_DS16_ADS1115 | ADS1115IDGSR | 4-channel 16-bit delta-sigma ADC with I2C, RC filter per channel, address strap. | D16_A0, D16_A1, D16_A2, D16_A3, D16_ALERT, D16_IN0, D16_IN1, D16_IN2, D16_IN3, D16_SCL, D16_SDA | GND, VDDA | 2 | yes |  |
| ADC_DS24_ADS1220 | ADS1220IPWR | 24-bit delta-sigma ADC for RTD and bridge sensors, ratiometric reference resistor, SPI. | D24_A0, D24_A1, D24_CS_N, D24_DRDY_N, D24_MISO, D24_MOSI, D24_REFP, D24_RTD1, D24_RTD2, D24_RTD3, D24_SCLK | GND, VDDA, VDDD | 0 | yes |  |
| ADC_DS24_ADS131M04 | ADS131M04IPWR | 4-channel simultaneous 24-bit delta-sigma ADC for power metering, differential RC filters, SPI. | PM_A0N, PM_A0P, PM_A1N, PM_A1P, PM_A2N, PM_A2P, PM_A3N, PM_A3P, PM_CLKIN, PM_CS_N, PM_DRDY_N, PM_IN0N +11 more | GND, VDDA, VDDD | 0 | yes |  |
| ADC_ISO_AMC1306 | AMC1306M25DWVR | Isolated delta-sigma modulator for shunt current, +-250 mV, dual-sourced. | IM_CLK, IM_DATA, IM_SH_N, IM_SH_P | GND, GND_ISO, VDDD, VDD_ISO | 0 | yes |  |
| ADC_SAR12_MCP3208 | MCP3208-CI/SL | 8-channel 12-bit SAR ADC with SPI, RC filter per channel, supply or external reference. | M8_A0, M8_A1, M8_A2, M8_A3, M8_A4, M8_A5, M8_A6, M8_A7, M8_CS_N, M8_IN0, M8_IN1, M8_IN2 +9 more | GND, VDDA | 0 | yes |  |
| ADC_SAR16_ADS8860 | ADS8860IDGSR, TLV9061IDBVR, REF5025AIDR | 16-bit SAR ADC with driver op amp and 2.5 V reference, SPI, 100 kSPS, every IC dual-sourced. | S16_AVDD, S16_CONVST, S16_IN, S16_MISO, S16_SCLK, S16_VREF | GND, VDDA, VDDD | 0 | yes |  |

## Chinmay_BUCK (9)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| BUCK_LT8640S | LT8640SEV#PBF | BUCK LT8640S - 42V 6A Silent Switcher 2 synchronous buck | EN, FB, PG, RT, SS, SW, VIN, VOUT | GND | 0 | no |  |
| BUCK_LT8645S | LT8645SEV#PBF | BUCK LT8645S - 65V 8A Silent Switcher 2 synchronous buck | EN, FB, PG, RT, SS, SW, VIN, VOUT | GND | 0 | no |  |
| BUCK_LT8648S | LT8648SEV#PBF | BUCK LT8648S - 42V 15A Silent Switcher 2 synchronous buck | EN, FB, INTVCC, PG, RT, SS, SW, VC, VCRC, VIN, VOUT | GND | 0 | no |  |
| BUCK_MAX17503 | MAX17503ATP+ | BUCK MAX17503 - 4.5-60V 2.5A synchronous buck | BST, EN, FB, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | no |  |
| BUCK_MAX17506 | MAX17506ATP+, SIS468DN-T1-GE3 | BUCK MAX17506 - 4.5-60V 5A synchronous buck | BST, DL, DLG, EN, FB, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | no |  |
| BUCK_MAX17761 | MAX17761ATC+ | BUCK MAX17761 - 4.5-76V 1A synchronous buck | COMP, EN, FB, PG, RT, SS, SW, VCC, VIN, VOUT | GND | 0 | no |  |
| BUCK_MP8795H | MP8795HGLE-Z | BUCK MP8795H - 4-16V 20A synchronous buck | BST, CS, EN, FB, PG, REF, SW, VCC, VIN, VOUT | GND | 0 | no |  |
| BUCK_RAA211450 | RAA211450GSP#HA0 | BUCK RAA211450 - 4.5-42V 5A synchronous buck | BST, EN, FB, FS, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | no |  |
| BUCK_RAA211630 | RAA211630GSP#HA0 | BUCK RAA211630 - 4.5-60V 3A synchronous buck | BST, EN, FB, FS, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | no |  |

## Chinmay_CAN (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| CAN_MCP2518FD | MCP2518FD-E/SL, ECS-400-8-36CKM-TR, MCP2562FD-E/SN +2 more | SPI CAN FD node: MCP2518FD controller, reused 40 MHz crystal block and reused CAN_MCP2562FD transceiver block with EMC_CAN_FD front end. | 3V3, 5V, CANFD_CLKO, CANFD_CS_N, CANFD_INT1_N, CANFD_INT_N, CANFD_OSC1, CANFD_OSC2, CANFD_RXCAN, CANFD_SCK, CANFD_SDI, CANFD_SDO +7 more | GND | 8 | no | XTAL_40MHz_ECX2236, CAN_MCP2562FD, EMC_CAN_FD |
| CAN_MCP2562FD | MCP2562FD-E/SN, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | MCP2562FD-E/SN CAN FD transceiver with VIO, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions). | 3V3, 5V, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | no | EMC_CAN_FD |
| CAN_TCAN1044AV | TCAN1044AVDRQ1, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | TCAN1044AVDRQ1 CAN FD transceiver with VIO, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions). | 3V3, 5V, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | no | EMC_CAN_FD |
| CAN_TJA1057GT3 | TJA1057GT/3J, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | TJA1057GT/3J CAN FD transceiver with VIO, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions). | 3V3, 5V, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | no | EMC_CAN_FD |

## Chinmay_EMC (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| EMC_CAN_FD | ACT1210D-510-2P-TL00, ESD2CANFD24DBZRQ1 | CAN / CAN FD bus EMC front end: ESD2CANFD24 ESD, TDK ACT1210D-510 51 uH common mode choke with 0R bypass provision, split termination and bus-cap provisions (DN | BUS_H, BUS_L, CAN_SPLIT, TXR_H, TXR_L | GND | 7 | no |  |
| EMC_ETH_MDI | TPD4E05U06DQAR | 10/100 Ethernet MDI ESD protection: TI TPD4E05U06 4-channel 0.5 pF array on TX and RX pairs (PHY side of the magnetics). Embedded by SPI Ethernet blocks; reusab | MDI_RD_N, MDI_RD_P, MDI_TD_N, MDI_TD_P | GND | 0 | no |  |
| EMC_RS485 | ESD762DBZR, ACT1210D-510-2P-TL00 | RS-485/RS-422 pair EMC front end: ESD762 low-capacitance ESD/surge diode, ACT1210D common mode choke provision with 0R bypass, termination and fail-safe bias (D | BUS_N, BUS_P, TXR_N, TXR_P, VCC_485 | GND | 4 | no |  |
| EMC_USB2_HS | TPD2E2U06DCKR, ACM2012-900-2P-T002, SMF5.0CA | USB 2.0 high-speed EMC front end: TDK ACM2012-900 common mode filter provision with 0R bypass, TPD2E2U06 low-capacitance ESD on D+/D-, SMF5.0CA TVS on VBUS. Emb | BUS_DM, BUS_DP, BUS_VBUS, TXR_DM, TXR_DP | GND | 1 | no |  |

## Chinmay_ETH_SPI (1)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| ETH_SPI_W5500 | W5500, ECS-250-8-36CKM-TR, TPD4E05U06DQAR | WIZnet W5500 SPI Ethernet controller (hardwired TCP/IP, 10/100 MAC+PHY) per WIZnet RJ45-with-magnetics reference, reused 25 MHz crystal block and EMC_ETH_MDI ES | 3V3, 3V3A, ETH_INT_N, ETH_LED_ACT, ETH_LED_LINK, ETH_MISO, ETH_MOSI, ETH_PMODE0, ETH_PMODE1, ETH_PMODE2, ETH_RCT, ETH_RD_N +20 more | GND | 1 | no | XTAL_25MHz_ECX2236, EMC_ETH_MDI |

## Chinmay_LDO (7)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| LDO_AZ1117C | AZ1117CH-ADJTRG1 | LDO AZ1117C - 18V 1A (0.8A spec) adjustable LDO | ADJ, VIN, VOUT | GND | 0 | no |  |
| LDO_LM1084 | LM1084ISX-ADJ/NOPB | LDO LM1084 - 29V 5A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | no |  |
| LDO_LM1085 | LM1085ISX-ADJ/NOPB | LDO LM1085 - 29V 3A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | no |  |
| LDO_LM1086 | LM1086ISX-ADJ/NOPB | LDO LM1086 - 29V 1.5A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | no |  |
| LDO_LT3080 | LT3080EST#PBF | LDO LT3080 - 36V 1.1A single-resistor LDO | ADJ, VIN, VOUT | GND | 0 | no |  |
| LDO_NCP1117 | NCP1117STAT3G | LDO NCP1117 - 20V 1A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | no |  |
| LDO_TLV1117 | TLV1117IDCYR, S1B | LDO TLV1117 - 15V 800mA adjustable LDO | ADJ, VIN, VOUT | GND | 0 | no |  |

## Chinmay_MEMORY (10)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| EEPROM_I2C_256Kb_24LC256 | 24LC256T-I/SN | 256Kb (32Kx8) I2C EEPROM, 400 kHz, 2.5-5.5 V, SOIC-8 24LC256T-I/SN I2C EEPROM block with decoupling, address straps, WP and bus pull-up provision. board ID / ca | A0, A1, A2, SCL, SDA, VDD, WP | GND | 5 | no |  |
| EEPROM_I2C_2Kb_EUI48_24AA02E48 | 24AA02E48T-I/OT | 2Kb I2C EEPROM with pre-programmed EUI-48 MAC, SOT-23-5 24AA02E48T-I/OT I2C EEPROM block with decoupling, address straps, WP and bus pull-up provision. Ethernet | SCL, SDA, VDD | GND | 2 | no |  |
| EEPROM_I2C_64Kb_M24C64 | M24C64-RMN6TP | 64Kb (8Kx8) I2C EEPROM, 1 MHz, 1.8-5.5 V, SO8N M24C64-RMN6TP I2C EEPROM block with decoupling, address straps, WP and bus pull-up provision. parameter / event-l | E0, E1, E2, SCL, SDA, VDD, WP | GND | 5 | no |  |
| EEPROM_SPI_256Kb_AT25256B | AT25256B-SSHL-T | 256Kb (32Kx8) SPI EEPROM, 20 MHz, 1.8-5.5 V, SOIC-8 AT25256B-SSHL-T block with decoupling, CS# pull-up, CLK series termination and IO termination provision. fas | CS#, EE_CLK, EE_MISO, EE_MOSI, HOLD#, MISO, MOSI, SCK, VDD, WP# | GND | 0 | no |  |
| NAND_PAR_1Gb_W29N01HV | W29N01HVSINA | 1Gbit SLC NAND flash, x8 parallel (ONFI 1.0), 25 ns, 2.7-3.6 V, TSOP-48 12x20 W29N01HVSINA parallel NAND block: per-pin decoupling, RB# pull-up, WP# pull-down,  | ALE, CE#, CLE, IO0, IO1, IO2, IO3, IO4, IO5, IO6, IO7, NAND_ALE +17 more | GND | 0 | no |  |
| NAND_SPI_1Gb_GD5F1GQ5UE | GD5F1GQ5UEYIGR | 1Gbit SLC SPI NAND flash, on-die ECC, 133 MHz, 2.7-3.6 V, WSON-8 8x6 GD5F1GQ5UEYIGR block with decoupling, CS# pull-up, CLK series termination and IO terminatio | CLK, CS#, IO0, IO1, IO2, IO3, NAND_CLK, NAND_IO0, NAND_IO1, NAND_IO2, NAND_IO3, VDD | GND | 0 | no |  |
| NAND_SPI_1Gb_MX35LF1GE4AB | MX35LF1GE4AB-Z4I | 1Gbit SLC SPI NAND flash, on-die 4-bit ECC, 104 MHz, 2.7-3.6 V, WSON-8 8x6 MX35LF1GE4AB-Z4I block with decoupling, CS# pull-up, CLK series termination and IO te | CLK, CS#, IO0, IO1, IO2, IO3, NAND_CLK, NAND_IO0, NAND_IO1, NAND_IO2, NAND_IO3, VDD | GND | 0 | no |  |
| NOR_QSPI_128Mb_IS25LP128F | IS25LP128F-JBLE | 128Mbit Quad SPI/DTR NOR flash, 133 MHz, 2.3-3.6 V, -40..105 C, SOIC-8 208 mil IS25LP128F-JBLE block with decoupling, CS# pull-up, CLK series termination and IO | CLK, CS#, IO0, IO1, IO2, IO3, NOR_CLK, NOR_IO0, NOR_IO1, NOR_IO2, NOR_IO3, VDD | GND | 0 | no |  |
| NOR_QSPI_128Mb_MX25L12833F | MX25L12833FM2I-10G | 128Mbit Quad SPI NOR flash, 133 MHz, 2.7-3.6 V, 8-SOP 200 mil MX25L12833FM2I-10G block with decoupling, CS# pull-up, CLK series termination and IO termination p | CLK, CS#, IO0, IO1, IO2, IO3, NOR_CLK, NOR_IO0, NOR_IO1, NOR_IO2, NOR_IO3, VDD | GND | 0 | no |  |
| NOR_QSPI_128Mb_W25Q128JVS | W25Q128JVSIQ | 128Mbit Quad SPI NOR flash, 133 MHz, 2.7-3.6 V, SOIC-8 208 mil W25Q128JVSIQ block with decoupling, CS# pull-up, CLK series termination and IO termination provis | CLK, CS#, IO0, IO1, IO2, IO3, NOR_CLK, NOR_IO0, NOR_IO1, NOR_IO2, NOR_IO3, VDD | GND | 0 | no |  |

## Chinmay_MOSFET (10)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| FET_BIDIR_SWITCH | AO3401A, 2N7002LT1G | Bidirectional blocking high-side switch, two back-to-back P-MOSFETs, 5-20 V 2 A. | BD_A, BD_B, BD_EN, BD_S | GND | 0 | yes |  |
| FET_CC_SINK | IRLR024NTRPBF, TLV9061IDBVR | Linear constant-current sink, op amp plus N-MOSFET and 0.1R shunt, 0-2.5 A. | CC_ISENSE, CC_LOAD, CC_SET | GND, VDDA | 0 | yes |  |
| FET_EFUSE | AO3401A, MMBT3906LT1G, MMBT3904LT1G +1 more | Resettable electronic fuse with P-MOSFET, transistor current sense and latch, about 1.9 A, 6-16 V. | EF_EN, EF_VIN, EF_VOUT | GND | 0 | yes |  |
| FET_GATE_DRIVER | BC817-40LT1G, 2N7002LT1G, BC807-40LT1G | Discrete non-inverting MOSFET gate driver, complementary emitter follower, 3.3 V logic in, 5-15 V. | GD_GATE, GD_IN, GD_VDRV | GND | 0 | yes |  |
| FET_HBRIDGE | AO3400A, 2N7002LT1G, AO3401A | Discrete full H-bridge for DC motors, P/N MOSFET pairs, current sense resistor, 6-12 V 1.5 A. | HB_A_HI, HB_A_LO, HB_B_HI, HB_B_LO, HB_ISENSE, HB_OUT_A, HB_OUT_B, HB_VM | GND | 0 | yes |  |
| FET_HS_SWITCH | AO3401A, 2N7002LT1G | High-side P-MOSFET load switch with soft start and logic enable, 5-20 V 2 A. | HS_EN, HS_VIN, HS_VOUT | GND | 0 | yes |  |
| FET_I2C_SHIFT | BSS138LT1G | Bidirectional two-channel I2C level shifter with BSS138, 1.8-5 V. | LV_SCL_A, LV_SCL_B, LV_SDA_A, LV_SDA_B, LV_VA, LV_VB | GND | 0 | yes |  |
| FET_LS_SWITCH | AO3400A, SS34A | Low-side N-MOSFET switch with flyback diode and gate RC, 24 V 2 A, 3.3 V logic. | LS_IN, LS_OUT, LS_VLOAD | GND | 0 | yes |  |
| FET_POWER_LATCH | AO3401A, 2N7002LT1G, BAT54CLT1G | Push-button soft power latch with P-MOSFET, MCU hold and button sense, 4-10 V. | PL_BTN, PL_HOLD, PL_SENSE, PL_VIN, PL_VOUT | GND | 0 | yes |  |
| FET_POWER_MUX | AO3401A, SS34A | Automatic power path: main supply through Schottky, battery through P-MOSFET. | PM_VBAT, PM_VMAIN, PM_VOUT | GND | 0 | yes |  |

## Chinmay_OPAMP (16)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| AFE_BRIDGE | AD623ARZ | Bridge and strain gauge amplifier, gain 101, AD623 or INA126 in the standard AD620 pinout, filtered excitation. | BR_EXC, BR_IN_N, BR_IN_P, BR_OUT, BR_VREF | GND, VDDA | 0 | yes |  |
| AFE_CHARGE | TLV9062IDR, BAV199,215 | Charge amplifier for piezo sensors, 10 mV per pC, 16 Hz to 17 kHz, dual op amp. | QA_IN, QA_OUT, QA_VREF | GND, VDDA | 0 | yes |  |
| AFE_DIFF | OPA333AIDBVR | Difference amplifier, gain 10, 0.1 % resistors, reference input. | DA_IN_N, DA_IN_P, DA_OUT, DA_VREF | GND, VDDA | 0 | yes |  |
| AFE_INA3 | NCS4333DR2G | Three-op-amp instrumentation amplifier, gain 50.8 set by one resistor, buffered reference, SOIC-14 quad op amp. | IA_IN_N, IA_IN_P, IA_OUT, IA_REFB, IA_VREF | GND, VDDA | 0 | yes |  |
| AFE_ISENSE_HI | OPA197IDBVR, BZT52C12S-7-F, BSS84LT1G +1 more | High-side current sense for 5-36 V buses, 10 mOhm shunt, op amp and P-FET, 0.5 V per amp. | ISH_IN, ISH_OUT, ISH_OUTP, ISH_S, ISH_VOP | GND | 0 | yes |  |
| AFE_ISENSE_LO | OPA333AIDBVR | Low-side current sense, 10 mOhm shunt and gain 49.9, 0.5 V per amp, one-way or two-way. | ISL_LOAD, ISL_OUT, ISL_RTN, ISL_VREF | GND, VDDA | 0 | yes |  |
| AFE_ISRC | OPA2333AIDR | Precision 1 mA current source for RTDs, buffered Howland, zero-drift dual op amp, buffered sense output. | CS_OUT, CS_SENSE, CS_VREF | GND, VDDA | 0 | yes |  |
| AFE_LPF4 | TLV9062IDR | 4th-order Butterworth low-pass 1 kHz, unity gain Sallen-Key, dual op amp, anti-alias filter. | LP_IN, LP_OUT | GND, VDDA | 0 | yes |  |
| AFE_NOTCH | TLV9062IDR | 50 or 60 Hz notch filter, bootstrapped twin-T, Q 2.5, dual op amp. | NF_BOOT, NF_IN, NF_OUT, NF_VREF | GND, VDDA | 0 | yes |  |
| AFE_RECT | TLV9062IDR, BAV99,215 | Precision full-wave rectifier with averaging, calibrated for sine RMS, dual op amp. | RC_HALF, RC_IN, RC_OUT, RC_VREF | GND, VDDA | 0 | yes |  |
| AFE_RX_4_20MA | OPA333AIDBVR, SMBJ12A, BAV199,215 | 4-20 mA loop receiver, 100 ohm 0.1 % burden, resettable fuse, TVS, filter and zero-drift buffer. | LR_IN, LR_OUT | GND, VDDA | 0 | yes |  |
| AFE_SE2DIFF | TLV9062IDR | Single-ended to differential ADC driver, dual op amp, common-mode input, output filter. | SD_IN, SD_OUT_N, SD_OUT_P, SD_VCM | GND, VDDA | 0 | yes |  |
| AFE_THERMOCOUPLE | OPA2333AIDR | Thermocouple amplifier, gain 122, 0.5 V bias, open-wire detection, NTC cold junction, zero-drift dual op amp. | TC_CJ, TC_N, TC_OUT, TC_P, TC_VREF | GND, VDDA | 0 | yes |  |
| AFE_TIA | TLV9061IDBVR | Photodiode transimpedance amplifier, 1 V per uA, 34 kHz, single supply with 0.1 V pedestal. | TIA_OUT, TIA_PD_K, TIA_VB | GND, VDDA | 0 | yes |  |
| AFE_VMID | TLV9061IDBVR | Buffered half-supply reference, 10 mA, stable with capacitive load. | VM_OUT | GND, VDDA | 0 | yes |  |
| AFE_VSENSE | OPA333AIDBVR, BAV199,215 | DC voltage input 0-60 V to 0-2.4 V: divider, RC filter, clamp and zero-drift buffer. | VS_IN, VS_OUT | GND, VDDA | 0 | yes |  |

## Chinmay_RF (23)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| RF_ANT_MATCH | U.FL-R-SMT-1(10), PESD5V0F1BL,315 | Pi matching network with U.FL connector and low-capacitance ESD diode. | MA_ANT, MA_RF | GND | 2 | yes |  |
| RF_ATTENUATOR | RC0402FR-0771R5L | Pi attenuator 10 dB, 0402 resistors, with value table 3-20 dB. | AT_IN, AT_OUT | GND | 0 | yes |  |
| RF_BALUN | LQG15HS13NJ02D | Lumped LC lattice balun 50 ohm to 100 ohm differential, 868/915 MHz. | BL_N, BL_P, BL_SE | GND | 0 | yes |  |
| RF_BIAS_TEE | LQW18AN68NJ00D | Bias tee for active antennas, 300 MHz-1.6 GHz, 100 mA. | BT_RF, BT_RF_DC, BT_VDC | GND | 0 | yes |  |
| RF_BLE_NRF52840 | MDBT50Q-1MV2 | Bluetooth LE, Zigbee and Thread module with nRF52840. | BN_DM, BN_DP, BN_P0_00, BN_P0_01, BN_P0_02, BN_P0_03, BN_P0_04, BN_P0_05, BN_P0_07, BN_P0_09, BN_P0_10, BN_P0_11 +43 more | +3V3, GND | 0 | yes |  |
| RF_BLE_RN4871 | RN4871-I/RM140 | Bluetooth LE module RN4871 with UART command interface. | BR_CTS, BR_MODE, BR_RESET_N, BR_RTS, BR_RXD, BR_RX_IND, BR_STATUS, BR_TXD | +3V3, GND | 0 | yes |  |
| RF_CELL_BG95 | BG95M3LA-64-SGNS, 2N7002LT1G, MMBT3904LT1G +2 more | LTE-M, NB-IoT and EGPRS module BG95-M3 with nano SIM and UART level shifters. | CE_ADC0, CE_ADC1, CE_ANT, CE_ANT_GNSS, CE_CTS_1V8, CE_DTR_1V8, CE_NETLIGHT, CE_PON_TRIG, CE_PSM_IND, CE_PWRKEY, CE_PWR_ON, CE_RESET +23 more | +3V8, GND | 4 | yes | RF_ANT_MATCH (twice, without ESD diode at the main antenna) |
| RF_DETECTOR | BAT1503WE6327HTSA1 | Schottky diode RF power detector, voltage doubler, -10 to +13 dBm. | PD_OUT, PD_RF | GND | 0 | yes |  |
| RF_FSK_RFM69HCW | RFM69HCW-868S2, PESD5V0F1BL,315 | FSK/OOK transceiver RFM69HCW, 868/915 MHz. | FS_ANT, FS_DIO0, FS_DIO1, FS_DIO2, FS_DIO3, FS_DIO4, FS_DIO5, FS_MISO, FS_MOSI, FS_NSS, FS_RESET, FS_RF +1 more | +3V3, GND | 2 | yes | RF_ANT_MATCH |
| RF_GAIN_BLOCK | ADL5611ARKZ-R7 | RF gain block 5 V SOT-89, 22 dB at 900 MHz. | GB_5V, GB_IN, GB_OUT | GND | 0 | yes |  |
| RF_GNSS_MAXM10S | MAX-M10S-00B, PESD5V0F1BL,315 | GNSS receiver module MAX-M10S with active antenna supply. | GN_ANT, GN_EXTINT, GN_LNA_EN, GN_PPS, GN_RESET_N, GN_RF, GN_RXD, GN_SCL, GN_SDA, GN_TXD, GN_VB, GN_VRF | +3V3, GND | 0 | yes |  |
| RF_LORAWAN_RAK3172 | RAK3172-8-SM-NI, PESD5V0F1BL,315 | LoRaWAN module RAK3172 (STM32WLE5) with AT commands. | LW_ANT, LW_BOOT0, LW_PA0, LW_PA1, LW_PA10, LW_PA15, LW_PA4, LW_PA5, LW_PA6, LW_PA7, LW_PA8, LW_PA9 +15 more | +3V3, GND | 2 | yes | RF_ANT_MATCH |
| RF_LORA_RFM95W | RFM95W-868S2, PESD5V0F1BL,315 | LoRa transceiver RFM95W (SX1276), 868/915 MHz. | LO_ANT, LO_DIO0, LO_DIO1, LO_DIO2, LO_DIO3, LO_DIO4, LO_DIO5, LO_MISO, LO_MOSI, LO_NSS, LO_RESET, LO_RF +1 more | +3V3, GND | 2 | yes | RF_ANT_MATCH |
| RF_LPF | LQG15HS10NJ02D | 5th order low-pass harmonic filter, 868/915 MHz, 0402 LC. | LP_IN, LP_OUT | GND | 0 | yes |  |
| RF_NFC_ST25DV | ST25DV04K-IER6S3 | NFC type 5 tag ST25DV04K with I2C and energy harvesting. | NT_AC0, NT_AC1, NT_GPO, NT_SCL, NT_SDA, NT_VEH | +3V3, GND | 1 | yes |  |
| RF_SAW_BPF | TA0801A | SAW band-pass filter 863-870 MHz, 3x3 mm, 50 ohm. | SW_IN, SW_OUT | GND | 2 | yes |  |
| RF_SPLITTER | LQG15HS13NJ02D | Lumped two-way Wilkinson power splitter / combiner 868/915 MHz. | SP_1, SP_2, SP_COM | GND | 0 | yes |  |
| RF_TR_SWITCH | RN142SMT2R | PIN diode transmit/receive antenna switch 868/915 MHz, single control line. | TR_ANT, TR_RX, TR_TX, TR_TXEN | GND | 0 | yes |  |
| RF_UWB_DWM3000 | DWM3000TR13 | Ultra-wideband transceiver module DWM3000. | UW_CS_N, UW_EXTON, UW_IRQ, UW_MISO, UW_MOSI, UW_RESET_N, UW_RXLED, UW_RXOK, UW_SCK, UW_SFD, UW_TXLED, UW_WAKEUP | +3V3, GND | 0 | yes |  |
| RF_WIFI6_ESP32C6 | ESP32-C6-MINI-1-N4 | Wi-Fi 6, Bluetooth LE, Zigbee and Thread module ESP32-C6-MINI-1. | W6_BOOT, W6_EN, W6_IO0, W6_IO1, W6_IO14, W6_IO15, W6_IO18, W6_IO19, W6_IO2, W6_IO20, W6_IO21, W6_IO22 +12 more | +3V3, GND | 0 | yes |  |
| RF_WIFI_ESP32C3 | ESP32-C3-WROOM-02-N4 | Wi-Fi 4 and Bluetooth LE 5 module ESP32-C3-WROOM-02. | W3_BOOT, W3_EN, W3_IO0, W3_IO1, W3_IO10, W3_IO2, W3_IO3, W3_IO4, W3_IO5, W3_IO6, W3_IO7, W3_IO8 +5 more | +3V3, GND | 0 | yes |  |
| RF_WIFI_ESP32S3 | ESP32-S3-WROOM-1-N8R8 | Wi-Fi 4 and Bluetooth LE 5 module ESP32-S3-WROOM-1. | WS_BOOT, WS_EN, WS_IO1, WS_IO10, WS_IO11, WS_IO12, WS_IO13, WS_IO14, WS_IO15, WS_IO16, WS_IO17, WS_IO18 +26 more | +3V3, GND | 0 | yes |  |
| RF_ZIGBEE_XBEE3 | XB3-24Z8PS-J | Zigbee 3.0 module Digi XBee 3 SMT. | ZB_ASSOC, ZB_COMM, ZB_CTS, ZB_ON_SLEEP, ZB_RESET_N, ZB_RTS, ZB_RXD, ZB_SLEEP_RQ, ZB_TXD | +3V3, GND | 0 | yes |  |

## Chinmay_RS485 (3)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| RS485_ADM3065E | ADM3065EBRZ, ESD762DBZR, ACT1210D-510-2P-TL00 | ADM3065EBRZ half-duplex 50 Mbit/s RS-485 transceiver with direction straps and reused EMC_RS485 bus front end. | A, A_X, B, B_X, RS485_DE, RS485_DI, RS485_RE_N, RS485_RO, VCC_485 | GND | 5 | no | EMC_RS485 |
| RS485_THVD1450 | THVD1450DR, ESD762DBZR, ACT1210D-510-2P-TL00 | THVD1450DR half-duplex 50 Mbit/s RS-485 transceiver with direction straps and reused EMC_RS485 bus front end. | A, A_X, B, B_X, RS485_DE, RS485_DI, RS485_RE_N, RS485_RO, VCC_485 | GND | 5 | no | EMC_RS485 |
| RS485_THVD1451 | THVD1451DR, ESD762DBZR, ACT1210D-510-2P-TL00 | THVD1451 full-duplex 50 Mbit/s RS-485/RS-422 transceiver with EMC_RS485 front ends on both pairs. | A, A_X, B, B_X, RS485_DI, RS485_RO, VCC_485, Y, Y_X, Z, Z_X | GND | 8 | no | EMC_RS485 x2 |

## Chinmay_USB2UART (9)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| USB2UART_CH340C | CH340C, USBLC6-2SC6 | USB2UART CH340C | +3V3, CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS | GND | 0 | no |  |
| USB2UART_CH340G | CH340G, USBLC6-2SC6, ECS-120-8-36-CKM-TR | USB2UART CH340G | +3V3, CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, XI, XO | GND | 0 | no |  |
| USB2UART_CH343P | CH343P, USBLC6-2SC6 | USB2UART CH343P | CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | no |  |
| USB2UART_CP2102N | CP2102N-A02-GQFN28R, USBLC6-2SC6 | USB2UART CP2102N | CTS_N, DTR_N, RST_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VBUS_SENSE, VIO_3V3 | GND | 0 | no |  |
| USB2UART_CP2108 | CP2108-B03-GMR, USBLC6-2SC6 | USB2UART CP2108 | CTS0_N, CTS1_N, CTS2_N, CTS3_N, RST_N, RTS0_N, RTS1_N, RTS2_N, RTS3_N, RXD0, RXD1, RXD2 +10 more | GND | 0 | no |  |
| USB2UART_FT230XS | FT230XS-R, USBLC6-2SC6 | USB2UART FT230XS | CTS_N, FT_DM, FT_DP, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | no |  |
| USB2UART_FT231XS | FT231XS-R, USBLC6-2SC6 | USB2UART FT231XS | CTS_N, DTR_N, FT_DM, FT_DP, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | no |  |
| USB2UART_FT232RNL | FT232RNL-REEL, USBLC6-2SC6 | USB2UART FT232RNL | CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | no |  |
| USB2UART_MCP2221A | MCP2221AT-I/ST, USBLC6-2SC6 | USB2UART MCP2221A | RST_N, RXD, SCL, SDA, TXD, USB_DM, USB_DP, VBUS | +3V3, GND | 0 | no |  |

## Chinmay_USB_PHY (1)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| USB_PHY_USB3300 | USB3300-EZK, ECS-2520MV-240-BN-TR, ACM2012-900-2P-T002 +2 more | Microchip USB3300 ULPI USB 2.0 Hi-Speed PHY with internal regulators, reused 24 MHz XO block and reused EMC_USB2_HS front end (CMC provision, ESD, VBUS TVS). | 3V3, ULPI_CLK, ULPI_D0, ULPI_D1, ULPI_D2, ULPI_D3, ULPI_D4, ULPI_D5, ULPI_D6, ULPI_D7, ULPI_DIR, ULPI_NXT +15 more | GND | 1 | no | XO_24MHz_ECS2520MV, EMC_USB2_HS |

## Chinmay_WD_RST (17)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| WD_RST_ADM8613 | ADM8613Y232ACBZ-R7, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST ADM8613 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MAX16056 | MAX16056ATA31+T, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MAX16056 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MAX6369 | MAX6369KA+T, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MAX6369 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MCP1316 | MCP1316T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1316 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MCP1316M | MCP1316MT-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1316M | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MCP1318 | MCP1318T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1318 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MCP1320 | MCP1320T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1320 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_MCP1321 | MCP1321T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1321 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_STM6822 | STM6822TWY6F, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST STM6822 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_STM6823 | STM6823TWY6F, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST STM6823 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_STM6824 | STM6824TWY6F, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST STM6824 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_TPS35 | TPS35CA40KAGDDFR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS35 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_TPS3823 | TPS3823-33DBVR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3823 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_TPS3824 | TPS3824-33DBVR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3824 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_TPS3828 | TPS3828-33DBVR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3828 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_TPS3850 | TPS3850G33DRCR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3850 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | no |  |
| WD_RST_TPS3851 | TPS3851G33SDRBR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3851 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | no |  |

## Chinmay_XTAL (24)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| XO_100MHz_ECS2520MV | ECS-2520MV-1000-BN-TR | 100 MHz HCMOS oscillator ECS ECS-2520MV-1000-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. PCIe ref (non-SSC) / FPGA. | CLK, OE, VDD | GND | 0 | no |  |
| XO_125MHz_ECS2520MV | ECS-2520MV-1250-BN-TR | 125 MHz HCMOS oscillator ECS ECS-2520MV-1250-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. GbE / SERDES / FPGA. | CLK, OE, VDD | GND | 0 | no |  |
| XO_12MHz_ECS2520MV | ECS-2520MV-120-BN-TR | 12 MHz HCMOS oscillator ECS ECS-2520MV-120-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. USB PHY ref, MCU clock. | CLK, OE, VDD | GND | 0 | no |  |
| XO_24MHz_ECS2520MV | ECS-2520MV-240-BN-TR | 24 MHz HCMOS oscillator ECS ECS-2520MV-240-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. USB hubs / SoC ref. | CLK, OE, VDD | GND | 0 | no |  |
| XO_25MHz_ECS2520MV | ECS-2520MV-250-BN-TR | 25 MHz HCMOS oscillator ECS ECS-2520MV-250-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. Ethernet PHY / switch ref. | CLK, OE, VDD | GND | 0 | no |  |
| XO_26MHz_ECS2520MV | ECS-2520MV-260-BN-TR | 26 MHz HCMOS oscillator ECS ECS-2520MV-260-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. RF / GNSS ref. | CLK, OE, VDD | GND | 0 | no |  |
| XO_33p3333MHz_ECS2520MV | ECS-2520MV-333.3-BN-TR | 33.3333 MHz HCMOS oscillator ECS ECS-2520MV-333.3-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. PCI / FPGA / legacy bus. | CLK, OE, VDD | GND | 0 | no |  |
| XO_48MHz_ECS2520MV | ECS-2520MV-480-BN-TR | 48 MHz HCMOS oscillator ECS ECS-2520MV-480-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. USB 48 MHz ref. | CLK, OE, VDD | GND | 0 | no |  |
| XO_50MHz_ECS2520MV | ECS-2520MV-500-BN-TR | 50 MHz HCMOS oscillator ECS ECS-2520MV-500-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. RMII 50 MHz ref, FPGA. | CLK, OE, VDD | GND | 0 | no |  |
| XTAL_12MHz_ECX2236 | ECS-120-8-36-CKM-TR | 12 MHz crystal (ECS ECS-120-8-36-CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). USB FS/HS PHYs, CH340G, NXP, RP2040. | XIN, XOUT | GND | 1 | no |  |
| XTAL_16MHz_ECX2236 | ECS-160-8-36CKM-TR | 16 MHz crystal (ECS ECS-160-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). AVR, STM32, nRF, CAN FD. | XIN, XOUT | GND | 1 | no |  |
| XTAL_19p2MHz_ECX2236 | ECS-192-8-36CKM-TR | 19.2 MHz crystal (ECS ECS-192-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Cellular / Qualcomm, i.MX ref. | XIN, XOUT | GND | 1 | no |  |
| XTAL_20MHz_ECX2236 | ECS-200-8-36CKM-TR | 20 MHz crystal (ECS ECS-200-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). MCUs, Sub-GHz radios. | XIN, XOUT | GND | 1 | no |  |
| XTAL_24MHz_ECX2236B2 | ECS-240-8-36B2-CKM-TR | 24 MHz crystal (ECS ECS-240-8-36B2-CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). USB hubs, i.MX, cameras, SoCs. | XIN, XOUT | GND | 1 | no |  |
| XTAL_24p576MHz_ECX2236B2 | ECS-245.7-10-36B2-CTM-TR | 24.576 MHz crystal (ECS ECS-245.7-10-36B2-CTM-TR) Pierce network: 15 pF C0G load caps, 0R Rext, 1M Rf (DNP). Audio (48 kHz family), I2S/TDM. | XIN, XOUT | GND | 1 | no |  |
| XTAL_25MHz_ECX2236 | ECS-250-8-36CKM-TR | 25 MHz crystal (ECS ECS-250-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Ethernet PHYs / switches. | XIN, XOUT | GND | 1 | no |  |
| XTAL_26MHz_ECX2236 | ECS-260-8-36CKM-TR | 26 MHz crystal (ECS ECS-260-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Wi-Fi / BT, GNSS, ESP32-C2. | XIN, XOUT | GND | 1 | no |  |
| XTAL_27MHz_ECX2236 | ECS-270-8-36CKM-TR | 27 MHz crystal (ECS ECS-270-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Video (BT.656), display bridges. | XIN, XOUT | GND | 1 | no |  |
| XTAL_32MHz_ECX2236 | ECS-320-8-36CKM-TR | 32 MHz crystal (ECS ECS-320-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). nRF52/53/54, BLE radios, STM32WB. | XIN, XOUT | GND | 1 | no |  |
| XTAL_32p768kHz_ECX31B | ECS-.327-7-34B-TR | 32.768 kHz crystal (ECS ECS-.327-7-34B-TR) Pierce network: 10 pF C0G load caps, 0R Rext, 1M Rf (DNP). RTC / LSE, low-power timers. | XIN, XOUT | GND | 0 | no |  |
| XTAL_38p4MHz_ECX2236B2 | ECS-384-8-36B2-CTN-TR | 38.4 MHz crystal (ECS ECS-384-8-36B2-CTN-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Cellular / Wi-Fi 6 / LTE modems. | XIN, XOUT | GND | 1 | no |  |
| XTAL_40MHz_ECX2236 | ECS-400-8-36CKM-TR | 40 MHz crystal (ECS ECS-400-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). ESP32, WLAN, RF transceivers. | XIN, XOUT | GND | 1 | no |  |
| XTAL_48MHz_ECX2236B | ECS-480-10-36B-CKM-TR | 48 MHz crystal (ECS ECS-480-10-36B-CKM-TR) Pierce network: 15 pF C0G load caps, 0R Rext, 1M Rf (DNP). USB (crystal-based 48 MHz), FPGA. | XIN, XOUT | GND | 1 | no |  |
| XTAL_8MHz_ECX33Q | ECS-80-8-33Q-JES-TR | 8 MHz crystal (ECS ECS-80-8-33Q-JES-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). STM32 HSE, CAN, AVR. | XIN, XOUT | GND | 1 | no |  |
