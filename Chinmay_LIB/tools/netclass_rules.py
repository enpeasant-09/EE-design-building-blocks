#!/usr/bin/env python3
"""Chooses the net class of every net in the design blocks and writes it into the schematics.

    python netclass_rules.py tag [block ...]      writes the directive labels and the table on the sheet (safe to repeat)
    python netclass_rules.py show [block ...]     prints the choice without writing

The first matching rule wins: BLOCK (one block), then FAMILY, then COMMON. A rule is (pattern, class). The pattern is matched
against the whole net name. "=Q.D|L" matches an unnamed net by the pins on it. Class None leaves the net in the Default class.
"""
import glob
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(REPO, 'Chinmay_BOARDGEN')]
from boardgen import library as L, sexpr as sx     # noqa: E402
import netclasses as nc                            # noqa: E402

NS = uuid.UUID('6f0f2f1e-7a51-5d3c-9c43-0b1f5f6f3c21')

# Where impedance and edge speed come from. "est." is an engineering estimate: check it before you rely on it.
UI = 'Rise time est. as 0.3 of the unit interval; the standard gives no single number.'
SOURCES = {
    'PCIE5': 'Impedance: 85 ohm as for Gen4, not confirmed in the Jetson Thor guide. ' + UI,
    'PCIE4': '85 ohm: block notes and NVIDIA DG-10931 table 7-10. ' + UI,
    'PCIE3': '85 ohm: block notes. ' + UI,
    'PCIECLK': 'Impedance: block notes (9FGL0241 and slots 85 ohm, other generators 100 ohm). HCSL edge est. 300 ps.',
    'USB3': '90 ohm: USB 3.2 and block notes. NVIDIA DG-10931 table 7-6 asks for 85 ohm +-15 %. ' + UI,
    'DP': '100 ohm preferred: NVIDIA DG-10931 table 9-3, HBR3 8.1 Gb/s. ' + UI,
    'HDMI2': '100 ohm: block notes. 42.5 ps is the shortest edge HDMI 2.0 allows at 6 Gb/s.',
    'CSI': '100 ohm: block notes. D-PHY at 1.5 to 2.5 Gb/s, shortest edge 50 ps.',
    'GBE': '100 ohm: TI DP83867 data sheet layout section. 1000BASE-T edge est. 4 ns.',
    'ETH100': '100 ohm: TI DP83825I and Microchip KSZ8081 layout notes. 100BASE-TX edge 3 to 5 ns.',
    'USB2HS': '90 ohm and 500 ps: USB 2.0, 480 Mb/s.',
    'USB2FS': '90 ohm and 4 ns: USB 2.0, 12 Mb/s.',
    'CANFD': '120 ohm: block notes, ISO 11898-2. TI TCAN1044A-Q1 edge 28 ns typical.',
    'RS485': '120 ohm: block notes. TI THVD1450 differential edge 3 ns typical at 50 Mb/s.',
    'DPAUX': '100 ohm, 1 Mb/s. Doubles as HDMI DDC.',
    'ANALOG': 'Slow analog pair. Route both nets together; no impedance target.',
    'SENSE': 'Kelvin sense pair of a shunt. Route both nets together from the shunt pads; no impedance target.',
    'NFC': '13.56 MHz coil. No impedance target.',
    'RF900': '50 ohm (100 ohm differential). 868/915 MHz, edge = 0.35 / f.',
    'GNSS': '50 ohm. 1575 MHz, edge = 0.35 / f.',
    'CELL': '50 ohm. Up to 2.2 GHz, edge = 0.35 / f.',
    'RF3G': '50 ohm. Up to 3 GHz, edge = 0.35 / f.',
    'RGMII': '50 ohm and 0.75 ns: TI DP83867 data sheet.',
    'RMII': '50 ohm: TI DP83825I data sheet. Edge 1 ns is the fastest that RMII allows.',
    'MDIO': '50 ohm: TI DP83867 data sheet. Edge est.',
    'ULPI': '50 ohm: block notes. 60 MHz, edge est. 1.5 ns.',
    'QSPI': '50 ohm with series resistor. 104 to 133 MHz, edge est. 1 ns.',
    'SDRAM': '50 ohm with series resistor on CLK. Single data rate up to 166 MHz, edge est. 1 ns. Keep data and address lengths within 10 mm.',
    'NAND': '50 ohm with series resistor. 25 ns cycle, edge est. 3 ns.',
    'SPI': '50 ohm. Up to 80 MHz, edge est. 3 ns.',
    'CLK': '50 ohm, 27 ohm series resistor at the oscillator. Edge est. 2 ns.',
    'I2S': '50 ohm. Edge est. 5 ns.',
    'DEBUG': '50 ohm. SWD and JTAG, edge est. 5 ns.',
    'CANTTL': '50 ohm. Logic side of the CAN transceiver, 10 ns.',
    'RS485TTL': '50 ohm. Logic side of the RS-485 transceiver, 2 ns typical.',
    'XTAL': 'Crystal net: as short as possible, nothing below it. No impedance target.',
    'GND': 'Pour a plane. Not routed as tracks.',
    'RAIL': 'Supply. Current is the design current of the block; for a buck input it is taken at the lowest input voltage.',
    'SW': 'Switch node. Short and wide, away from feedback and sense nets.',
    'GATE': 'Gate drive or bootstrap. Short loop, carries current pulses.',
}

PCIE4L, PCIE4, PCIE3 = 'HSML_PCIE4_85D_19ps', 'HSDIFF_PCIE4_85D_19ps', 'HSDIFF_PCIE3_85D_38ps'
PCIE5L = 'HSML_PCIE5_85D_10ps'
CK85, CK100 = 'HSDIFF_PCIECLK_85D_300ps', 'HSDIFF_PCIECLK_100D_300ps'
USB3, HS, FS = 'HSDIFF_USB3_90D_60ps', 'HSDIFF_USB2HS_90D_500ps', 'DIFF_USB2FS_90D_4ns'
DP, HDMI, CSI = 'HSML_DP_100D_37ps', 'HSML_HDMI2_100D_42p5ps', 'HSML_CSI_100D_50ps'
GBE, E100, AUX = 'HSML_GBE_100D_4ns', 'DIFF_ETH100_100D_3ns', 'DIFF_DPAUX_100D'
CAN, RS485, ANA, SENSE = 'DIFF_CANFD_120D_28ns', 'DIFF_RS485_120D_3ns', 'DIFF_ANALOG', 'DIFF_SENSE'
RF900, GNSS, CELL, RF3G = 'SE_RF900_50S_380ps', 'SE_GNSS_50S_220ps', 'SE_CELL_50S_160ps', 'SE_RF3G_50S_120ps'
RGMII, RMII, MDIO, ULPI = 'SE_RGMII_50S_750ps', 'SE_RMII_50S_1ns', 'SE_MDIO_50S_10ns', 'SE_ULPI_50S_1p5ns'
QSPI, NAND, SPI, CLK = 'SE_QSPI_50S_1ns', 'SE_NAND_50S_3ns', 'SE_SPI_50S_3ns', 'SE_CLK_50S_2ns'
SDRAM = 'SE_SDRAM_50S_1ns'
I2S, DEBUG, XTAL = 'SE_I2S_50S_5ns', 'SE_DEBUG_50S_5ns', 'SE_XTAL'
CANT, RS485T = 'SE_CANTTL_50S_10ns', 'SE_RS485TTL_50S_2ns'
GND, GATE = 'PWR_GND', 'PWR_GATE'


def rail(a=None):
    return 'PWR_RAIL' + nc.amps(a)


def sw(a=None):
    return 'PWR_SW' + nc.amps(a)


def buck(iout, iin):
    """iout: rated output. iin: input current at 3.3 V out, the lowest usable input voltage and 90 % efficiency."""
    return [('VOUT', rail(iout)), ('VIN', rail(iin)), ('SW', sw(iout)), ('VCC|INTVCC', rail(0.1)), ('BST|DL|DLG', GATE)]


BLOCK = {
    'BUCK_LT8640S': buck(6, 4), 'BUCK_LT8645S': buck(8, 5), 'BUCK_LT8648S': buck(15, 10), 'BUCK_MAX17503': buck(2.5, 2),
    'BUCK_MAX17506': buck(5, 4), 'BUCK_MAX17761': buck(1, 0.8), 'BUCK_MP8795H': buck(20, 15), 'BUCK_RAA211450': buck(5, 4),
    'BUCK_RAA211630': buck(3, 2),
    'LDO_AZ1117C': [('VIN|VOUT', rail(0.8))], 'LDO_LM1084': [('VIN|VOUT', rail(5))], 'LDO_LM1085': [('VIN|VOUT', rail(3))],
    'LDO_LM1086': [('VIN|VOUT', rail(1.5))], 'LDO_LT3080': [('VIN|VOUT', rail(1.1))], 'LDO_NCP1117': [('VIN|VOUT', rail(1))],
    'LDO_TLV1117': [('VIN|VOUT', rail(0.8))],
    # interfaces
    'EMC_CAN_FD': [('BUS_[HL]|TXR_[HL]', CAN)], 'EMC_RS485': [('BUS_[NP]|TXR_[NP]', RS485), ('VCC_485', rail(0.2))], 'EMC_ETH_MDI': [('MDI_.*', E100)],
    'EMC_USB2_HS': [('(BUS|TXR)_D[PM]', HS), ('BUS_VBUS', rail(0.5))],
    'ETH_SPI_W5500': [('ETH_[RT]D_[PN]|W_[RT]X[PN]2?', E100), ('3V3A?|ETH_[RT]CT', rail(0.2)), ('W_1V2O|W_TOCAP', rail(0.1))],
    'ETH_PHY_DP83867': [('MDI_.*', GBE), ('CLK_OUT', CLK), ('VDD.*', rail(0.2))],
    'USB_PHY_USB3300': [('USB_D[PM](_X)?', HS), ('USB_PHY_XI', CLK), ('3V3|USB_1V8A?', rail(0.1)), ('USB_VBUS', rail(0.5))],
    'PCIE_CLK_9FGL0241': [('REFCLK.*', CK85)],
    # processors
    'PROC_ESP32C5': [('3V3', rail(0.6))],
    'PROC_RP2350': [('VREG_LX', sw(0.3)), ('1V1', rail(0.3)), ('VREG_AVDD', rail(0.1)), ('3V3', rail(0.3))],
    'PROC_STM32H533': [('VCAP', rail(0.1)), ('3V3', rail(0.2))],
    # FPGA. Bank pins stay in Default: their class depends on what the board connects to them
    'FPGA_ARTIX7_35T': [('=U.SW|L', sw(3)), (r'\+5V', rail(5)), (r'\+[13]V[083]', rail(3))],
    'FPGA_ECP5_25F': [('=U.SW|L', sw(3)), (r'\+5V', rail(4)), (r'\+(1V1|3V3)', rail(3)), (r'\+2V5|VCCAUX', rail(0.3))],
    'FPGA_ICE40UP5K': [(r'\+.*|VCC.*', rail(0.3))],
    # GPU carrier
    'GPU_BRICK_12V': [('BK_12V', rail(50)), ('BK_48V(_RTN)?', rail(15))],
    'GPU_CSI_CAM': [('CM_[AB]_(CLK|D[0-3])_[PN]', CSI), ('CM_[AB]_MCLK', CLK), ('CM_[AB]_3V3', rail(0.5)), (r'\+3V3', rail(1)),
                    (r'\+1V8', rail(0.1))],
    'GPU_ETH_RJ45': [('ET_MDI.*', GBE), (r'\+3V3', rail(0.1))],
    'GPU_FAN': [('FN_VFAN', rail(1)), (r'\+.*', rail(0.1))], 'GPU_FAN5': [('F5_VFAN', rail(20)), (r'\+3V3', rail(0.1))],
    'GPU_HDMI': [('HM_(CK|D[0-2])C?_[PN]', HDMI), (r'\+5V|HM_5V', rail(0.5)), (r'\+.*', rail(0.1))],
    'GPU_HOTSWAP_24V': [('HL_VIN|HL_VOUT|=U.SENSE|R|Q.D', rail(8))],
    'GPU_HOTSWAP_48V': [('HH_VIN|HH_VOUT|=U.SENSE|R|Q.D', rail(15))],
    'GPU_M2_NVME': [('NV_CLK_[PN]', CK85), ('NV_(RX|TXC?)[0-3]_[PN]', PCIE4L), (r'\+3V3', rail(3))],
    'GPU_M2_WIFI': [('WF_CLK_[PN]', CK85), ('WF_(RX|TXC?)_[PN]', PCIE3), ('WF_USB_[PN]', HS), ('WF_I2S.*', I2S), (r'\+3V3', rail(2))],
    'GPU_PCIE_X16': [('PX_CLK_[PN]', CK85), (r'PX_(RX|TXC?)\d+_[PN]', PCIE4L), (r'\+12V', rail(6)), (r'\+3V3', rail(3)),
                     (r'\+3V3_AUX', rail(0.5))],
    'GPU_PWR_16PIN': [('GP_12V_(IN|OUT)', rail(50)), ('GP_K[NP]', SENSE), (r'\+3V3', rail(0.1))],
    'GPU_PWR_SEQ': [('PS_VIN', rail(0.1)), (r'\+.*', rail(0.1))], 'GPU_SMBUS8': [(r'\+3V3', rail(0.1))],
    'GPU_SOM_AGX': [(r'JA_UPHY_[RT]X\d+_[PN]', PCIE5L), (r'JA_UPHY_REFCLK\d_[PN]', CK85), ('JA_CSI.*_[PN]', CSI),
                    ('JA_DP_AUX.*', AUX), (r'JA_DP\d_D.*_[PN]', DP), (r'JA_USB\d_[PN]', HS), (r'JA_I2S.*|JA_MCLK\d+', I2S),
                    ('JA_UFS0_REF_CLK', CLK), ('JA_SGMII0_MD.*', MDIO), (r'JA_CAN\d_D.*', CANT),
                    ('VIN_HV', rail(12)), ('VIN_5V', rail()), ('VIN_3V3', rail())],
    'GPU_SOM_ORIN': [(r'JN_PCIE\d_CLK_[PN]', CK85), (r'JN_PCIE0_[RT]X\d_[PN]', PCIE4L), (r'JN_PCIE\d_[RT]X\d_[PN]', PCIE4),
                     ('JN_USBSS.*', USB3), (r'JN_USB\d_D_[PN]', HS), ('JN_CSI.*_[PN]', CSI), (r'JN_DP1_TXD\d_[PN]', DP),
                     (r'JN_DP\d_AUX_[PN]', AUX), ('JN_GBE_MDI.*', GBE), ('JN_I2S.*', I2S), (r'JN_CAM\d_MCLK', CLK),
                     ('JN_CAN_[RT]X', CANT), ('JN_DSI.*', None), ('VDD_IN', rail(8))],
    'GPU_USB3_A': [('U3_(RX|TXC?)_[PN]', USB3), ('U3_D[PM]', HS), (r'\+5V|U3_VBUS', rail(3))],
    'GPU_USBC_DEV': [('UC_D[PM]', HS), ('UC_VBUS', rail(0.1))],
    # radio
    'RF_ANT_MATCH': [('MA_.*', RF3G)], 'RF_ATTENUATOR': [('AT_.*', RF3G)],
    'RF_BALUN': [('BL_[PN]', 'HSDIFF_RF900_100D_380ps'), ('BL_SE', RF900)],
    'RF_BIAS_TEE': [('BT_RF(_DC)?', GNSS), ('BT_VDC|=L|C|R', rail(0.1))],
    'RF_CELL_BG95': [('CE_USB_D[PM]', HS), ('CE_ANT_GNSS|CE_RF_GNSS', GNSS), ('CE_ANT|CE_RF_MAIN', CELL), (r'\+3V8', rail(3)),
                     ('CE_USIM_VDD|CE_VDD_EXT|CE_VIO|CE_USB_VBUS', rail(0.1))],
    'RF_DETECTOR': [('PD_RF|=C|D.A|D.K', RF900)],
    'RF_GAIN_BLOCK': [('GB_IN|GB_OUT|=C|U.|=U.|C|L', GNSS), ('GB_5V', rail(0.1))],
    'RF_GNSS_MAXM10S': [('GN_ANT|GN_RF', GNSS), (r'\+3V3|GN_V.*', rail(0.1))],
    'RF_LPF': [('LP_.*|=L*2|C', RF900)], 'RF_SAW_BPF': [('SW_.*|=C|L|FL.*', RF900)], 'RF_SPLITTER': [('SP_.*', RF900)],
    'RF_TR_SWITCH': [('TR_TXEN', None), ('TR_.*', RF900), ('=D.K|L|C*2|=L|C*2|D.A|=C|D.A|L', RF900)],
    'RF_FSK_RFM69HCW': [('FS_ANT|FS_RF', RF900)], 'RF_LORAWAN_RAK3172': [('LW_ANT|LW_RF', RF900)], 'RF_LORA_RFM95W': [('LO_ANT|LO_RF', RF900)],
    'RF_NFC_ST25DV': [('NT_AC[01]', 'DIFF_NFC'), (r'\+3V3|NT_VEH', rail(0.1))],
    'RF_BLE_NRF52840': [('BN_(USB_)?D[PM]', FS), ('BN_VBUS', rail(0.1)), (r'\+3V3', rail(0.1))],
    'RF_WIFI6_ESP32C6': [(r'\+3V3', rail(0.5))], 'RF_WIFI_ESP32C3': [(r'\+3V3', rail(0.5))], 'RF_WIFI_ESP32S3': [(r'\+3V3', rail(0.5))],
    # converters
    'ADC_ISO_AMC1306': [('IM_SH_[PN]|=U.AINP|R|C|=U.AINN|R|C', SENSE), ('IM_CLK', CLK), ('IM_DATA|=U.DOUT|R', SPI)],
    'ADC_DS24_ADS131M04': [(r'PM_(A|IN)\d[PN]', ANA), ('PM_CLKIN', CLK)],
    # solar and other harvesting
    'BMS_BQ76952': [('BMS_BATP|BMS_PACKP|BMS_CD|BMS_PACKN', rail(15)), ('BMS_SR[PN]', SENSE), ('BMS_3V3|BMS_REG.*|BMS_BAT|BMS_BREG', rail(0.1))],
    'HARVEST_BQ25570': [('HARV_LB.*', sw(0.3)), ('HARV_(3V3|BAT|IN|VSTOR)', rail(0.3))],
    'IDEAL_LM74700': [('PV_IN|PV_OUT', rail(5))], 'IDEAL_PFET': [('IDEAL_IN|IDEAL_OUT', rail(5))],
    'MPPT_BQ24650': [('MPPT_SW', sw(4)), ('PV_IN|MPPT_VIN|VBAT|MPPT_SRP', rail(4)), ('MPPT_(BTST|HIDRV|LODRV)|=Q.G|R|C', GATE),
                     ('MPPT_REGN|MPPT_VCC', rail(0.1))],
    'BAL_TL431_4S': [(r'CBAL_(C|BAL)\d', rail(0.1))],
    'BOOST_FC_UC3843': [('FC_IN|FCB_VIN', rail(4)), ('FCB_SW', sw(5)), ('FC_OUT', rail(1)), ('FCB_GATE|FCB_OUT', GATE), ('FCB_VCC|FCB_VREF', rail(0.1)),
                        ('FCB_CS', rail(5))],
    'CHG_TL494': [('PV_IN|CHG_OUT', rail(4)), ('PGND', GND), ('TLC_SW', sw(4)), ('TLC_DRV|=Q.G|R*2|C|=Q.E*2|R|=Q.B*2|R*2', GATE),
                  ('TLC_V5|TLC_VOP', rail(0.1))],
    'GATEDRV_OPTO3120': [('GD_12V|GDI_VCC|GDI_VEE|GD_E', rail(0.2)), ('GDI_GATE|=U.VO*2|R|=R*2|C|Q.G', GATE)],
    'PIEZO_SSHI': [('PIEZO_(OUT|STORE)', rail(0.1)), ('PZH_(A|B|FLIP)', sw(0.1))],
    'RECT3_DUMP': [('GEN_DC|R3D_GEN_[ABC]', rail(5)), ('R3D_DUMP_SW', sw(6)), ('R3D_VDD', rail(0.1)), ('=Q.E*2|R|=R*2|C|Q.G|R3D_DRV', GATE)],
    'TEG_JFET': [('TEG_IN', rail(0.2)), ('TEG_(OUT|STORE)|TEGH_VHI', rail(0.1)), ('TEGH_DRAIN|TEGH_SEC|TEGH_AC', sw(0.1))],
    'TENG_LATCH': [('TENG_(OUT|STORE|HV|VHI)', rail(0.1)), ('TENG_SW|TENG_[AB]', sw(0.1))],
    # MOSFET blocks
    'FET_BIDIR_SWITCH': [('BD_[ABS]', rail(2))],
    'FET_CC_SINK': [('CC_LOAD|CC_ISENSE', rail(2.5)), ('VDDA', rail(0.1))],
    'FET_EFUSE': [('EF_VIN|EF_VOUT|=R*3|Q.S|C', rail(2))],
    'FET_GATE_DRIVER': [('GD_GATE|=Q.E*2|R', GATE), ('GD_VDRV', rail(0.5))],
    'FET_HBRIDGE': [('HB_VM|HB_ISENSE', rail(1.5)), ('HB_OUT_[AB]', sw(1.5))],
    'FET_HS_SWITCH': [('HS_VIN|HS_VOUT', rail(2))], 'FET_I2C_SHIFT': [('LV_V[AB]', rail(0.1))],
    'FET_LS_SWITCH': [('LS_VLOAD', rail(2)), ('LS_OUT', sw(2))], 'FET_POWER_LATCH': [('PL_VIN|PL_VOUT', rail(2))],
    'FET_POWER_MUX': [('PM_V.*', rail(1))],
    # op-amp blocks
    'AFE_BRIDGE': [('BR_IN_[PN]|=R|C*2|U.-|=R|C*2|U.+', ANA), ('BR_EXC', rail(0.1))],
    'AFE_DIFF': [('DA_IN_[PN]', ANA)], 'AFE_INA3': [('IA_IN_[PN]|=R|C*2|U.+', ANA)], 'AFE_THERMOCOUPLE': [('TC_[PN]', ANA)],
    'AFE_SE2DIFF': [('SD_OUT_[PN]', ANA)],
    'AFE_ISENSE_HI': [('ISH_IN|ISH_S|ISH_OUTP', rail(5)), ('ISH_VOP', rail(0.1))], 'AFE_ISENSE_LO': [('ISL_LOAD|ISL_RTN', rail(5))],
    'AFE_RX_4_20MA': [('LR_IN|=F|D.K|R*2', rail(0.1))],
    # power, motion, sensing and user interface blocks from tools/gap
    'BUCK_TPS563201': buck(3, 2.5), 'BUCK_TLV62569': buck(2, 1.6),
    'VTT_TPS51200': [('VTT', rail(3)), ('VDDQ', rail(3)), ('VTT_REF.*|VDD', rail(0.1))],
    'NEG_LMC7660': [('VPOS|VNEG', rail(0.1)), ('NEG_CAP_[NP]', sw(0.1))],
    'PWR_INPUT_DC': [('DCIN_(RAW|F|P)|VIN', rail(5)), ('DCIN_G', GATE)],
    'ISO_DCDC_1W': [('VDD', rail(0.3)), ('VDD_ISO', rail(0.2)), ('GND_ISO', GND)],
    'POE_PD_TPS2378': [('PD_[AB][12]|PD_VSS|VPOE', rail(0.8))],
    'LIN_TJA1021': [('VBAT|VDD|=D.K|C|U.VBAT', rail(0.1))],
    'PSRAM_QSPI_64Mb_APS6404L': [('PSRAM_(CK|CLK|CS_N|IO[0-3])', QSPI), ('VDD', rail(0.1))],
    'FRAM_SPI_2Mb_MB85RS2MTA': [('FRAM_(CK|SCLK|MISO|MOSI|CS_N)', SPI), ('VDD', rail(0.1))],
    'SDRAM_256Mb_IS42S16160J': [('SDR_(CK|CLK|DQ.*|A.*|BA.*|CS_N|RAS_N|CAS_N|WE_N|CKE)', SDRAM), ('VDD', rail(0.3))],
    'STEP_TMC2209': [('VM', rail(2)), ('STEP_O[AB][12]', sw(2)), ('STEP_BR[AB]', rail(2)), ('STEP_CP[IO]', GATE), ('VDD|STEP_(5VOUT|VCP)', rail(0.1))],
    'BLDC_DRV8313': [('VM', rail(2.5)), ('BL_OUT[1-3]', sw(2.5)), ('BL_ISENSE', rail(2.5)), ('BL_CP[HL]', GATE), ('VDD|BL_(V3P3|VCP)', rail(0.1))],
    'LOADCELL_NAU7802': [('LC_(S|IN)[NP]', ANA), ('LC_PGA_[NP]', None), ('VDD|LC_EXC', rail(0.1))],
    'LED_AL8860': [('VLED|LED_[AK]', rail(1)), ('LED_SW', sw(1))], 'LED_PCA9685': [('VDD', rail(0.4))],
    'MIC_ICS43434': [('MIC_(SCK|WS|SD)', I2S), ('VDD', rail(0.1))],
    'HAPTIC_DRV2605L': [('HAP_OUT[NP]', sw(0.3)), ('VDD', rail(0.3)), ('HAP_REG', rail(0.1))],
    'IMU_LSM6DSO': [('VDD', rail(0.1))], 'ENC_AS5600': [('VDD', rail(0.1))], 'TOF_VL53L1X': [('VDD', rail(0.1))],
    'MUX_74HC4051': [('VDD|MUX_VEE', rail(0.1))], 'SENS_NTC_4CH': [('VDDA', rail(0.1))],
    'TMR_WAKE_TPL5110': [('WK_VOUT|VDD', rail())], 'TMR_RTC_DS3231M': [('RT_VBAT', rail(0.1))],
}

FAMILY = {
    'CAN': [('CAN[HL](_X)?', CAN), ('CANFD_OSC[12]', XTAL), ('CANFD_CLKO', CLK), ('CANFD_(SCK|SDI|SDO|CS_N)', SPI),
            ('CANFD_[RT]XCAN|CAN_[RT]XD', CANT), ('5V', rail(0.1)), ('3V3', rail(0.1))],
    'RS485': [('[ABYZ](_X)?', RS485), ('RS485_(DI|RO)', RS485T), ('VCC_485', rail(0.2))],
    'ETH_SPI': [('ETH_(MISO|MOSI|SCLK|SCS_N)', SPI)],
    'ETH_PHY': [('MDI_.*', E100), ('VDD.*', rail(0.1))],
    'USB2UART': [('(USB|FT)_D[PM]', FS), ('VBUS|VIO_3V3', rail(0.1))],
    'PCIE_CLK': [('REFCLK.*', CK100), (r'CLK\d_[PN]_DEV', CK100), ('VDD.*', rail(0.2))],
    'EEPROM': [('SCK|MISO|MOSI|EE_.*|CS#', SPI), ('VDD', rail(0.1))],
    'NOR': [('(NOR_)?(CLK|IO[0-3])|CS#', QSPI), ('VDD', rail(0.1))],
    'NAND': [('(NAND_)?(CLK|IO[0-3])|CS#', QSPI), ('VDD', rail(0.1))],
    'XTAL': [('CLK', CLK), ('VDD', rail(0.1))],
    'PROC_CORE': [('USB_D[PM](_CHIP)?', FS), ('3V3', rail(0.1)), (r'VREF\+', rail(0.1)), ('OSC_(IN|OUT)', XTAL), ('VTREF', None)],
    'FPGA': [('(A7|ECP|ICE)_(CLK)|=X.OUT|R', CLK), ('(A7|ECP|ICE)_(FCS|FD[0-3]|CCLK)', QSPI), ('VCCADC', rail(0.1))],
    'ADC': [('.*_(SCLK|MISO|MOSI)|.*DOUT.*|=U.Dout|R|=U.SDO|R|=U.DOUT|R|=U.DOUT/~{DRDY}|R', SPI), ('VDD.*|.*_AVDD', rail(0.1)), ('GND_ISO', GND)],
    'RF': [('.*_(SCK|MISO|MOSI|NSS|CS_N)', SPI), ('.*USB_D[PM]', FS), (r'\+3V3', rail(0.2))],
    'OPAMP': [('VDDA', rail(0.1))], 'TIMER': [('VDD', rail(0.1))], 'WD_RST': [(r'\+3V3', rail(0.1))],
}

COMMON = [
    ('GND', GND), (r'\+3V3', rail(0.1)),
    ('RGMII_.*', RGMII), ('RMII_.*', RMII), ('MDC|MDIO', MDIO), ('ULPI_(CLK|D[0-7]|DIR|NXT|STP)', ULPI),
    ('(NOR_|QSPI_)(CLK|SCLK|IO[0-3]|SD[0-3]|SS)', QSPI),
    ('(.*_)?(SWCLK|SWDIO|SWO|TCK|TMS|TDI|TDO|JTAG_CLK|JTAG_TD[IO])', DEBUG),
    (r'(.*_)?SPI\d_(CLK|SCK|MISO|MOSI|CS\d_N)', SPI),
    ('(.*_)?(XI|XO|XIN|XOUT)|=.*Y.*', XTAL),
]
NAND_PAR = [('(NAND_)?(IO[0-7]|ALE|CLE|CE#|RE#|WE#)', NAND)]


def signature(net):
    """Pins on a net in short form: U.SW|L*2|C"""
    seen = {}
    for sym, num, name, typ in net.pins:
        r = str(sx.prop(sym, 'Reference')).rstrip('?0123456789')
        k = r if r in ('R', 'C', 'L', 'FB', 'Y', 'F', 'SW', 'JP', 'RV', 'BT', 'H', 'RT', 'TH') else f'{r}.{name}'
        seen[k] = seen.get(k, 0) + 1
    return seen


def _pins(rule, sig):
    if rule == '.*Y.*':
        return 'Y' in sig
    want = {}
    for p in rule.split('|'):
        k, _, n = p.partition('*') if not p.endswith('*') else (p, '', '')
        want[k] = want.get(k, 0) + int(n or 1)
    if any(k.endswith('.*') for k in want):
        a, b = {k.split('.')[0] for k in want}, {k.split('.')[0] for k in sig}
        return a == b
    return want == sig


def _alternatives(pattern):
    """'A|B|=U.SW|L|=X' -> name pattern 'A|B' and pin patterns ['U.SW|L', 'X']"""
    head, *tails = re.split(r'(?:^|\|)=', pattern)
    return head, tails


def choose(block, net):
    names = sorted(net.power) + sorted(net.labels)
    fam = block.family.replace('Chinmay_', '')
    rules = BLOCK.get(block.name, []) + (NAND_PAR if block.name.startswith('NAND_PAR') else []) + FAMILY.get(fam, []) + COMMON
    sig = signature(net)
    if not names and sum(sig.values()) < 2:
        return None
    for pat, cls in rules:
        head, tails = _alternatives(pat)
        if head and any(re.fullmatch(head, n) for n in names):
            return cls
        if not names and any(_pins(t, sig) for t in tails):
            return cls
        if names and '.*Y.*' in tails and 'Y' in sig and 'GND' not in names:
            return cls
    return None


# --- writing -----------------------------------------------------------------------------------------------------
def anchors(tree):
    """Every point where a net can be reached: [(rank, x, y, kind, name-or-pin)]"""
    pts = {}
    for k in L.LABELS:
        for l in sx.kids(tree, k):
            pts.setdefault(('L', str(l[1])), []).append(tuple(float(v) for v in sx.kid(l, 'at')[1:4]))
    pins, ports = L.lib_pins(sx.kid(tree, 'lib_symbols')), L.power_symbols(sx.kid(tree, 'lib_symbols'))
    for s in sx.kids(tree, 'symbol'):
        lib, unit = L.lib_name(s), int(sx.val(s, 'unit', 1))
        style = int(sx.val(s, 'body_style', sx.val(s, 'convert', 1)))
        for r in pins.get(lib, ()):
            if r[0] in (0, unit) and r[1] in (0, style):
                x, y = (v / 10000 for v in L.pin_position(s, r[5], r[6]))
                if lib in ports:
                    if not L.is_flag(s):
                        pts.setdefault(('P', str(sx.prop(s, 'Value'))), []).append((x, y, 0.0))
                else:
                    for num in L.expand_number(r[2]):
                        pts.setdefault(('U', sx.val(s, 'uuid'), num), []).append((x, y, 0.0))
    return pts


def _keys(net):
    return ([('L', l) for l in sorted(net.labels)] + [('P', p) for p in sorted(net.power)]
            + [('U',) + k for k in sorted((str(sx.val(p[0], 'uuid')), str(p[1])) for p in net.pins)])


def points(tree, net, pts=None):
    """[(x, y)] of the labels, ports and pins of a net, the best place for a directive label first."""
    pts = pts or anchors(tree)
    return [a[:2] for k in _keys(net) for a in pts.get(k, ())]


def unnamed(net):
    return 'net at ' + ' '.join(sorted(signature(net)))


def _num(v):
    return f'{round(v, 4):g}' if abs(v) < 1e5 else str(v)


def _fields(c):
    out = [('Stage', f'{c["stage_number"]} {nc.STAGE_TITLE[c["stage"]]}')]
    if c['impedance_ohm']:
        out.append(('Impedance', f'{c["impedance_ohm"]:g} ohm ' + ('differential' if c['differential'] else 'single-ended')))
    if c['rise_time_ps']:
        out.append(('Rise time', rise(c)))
    if c['current_a']:
        out.append(('Current', f'{c["current_a"]:g} A'))
    return out


def rise(c):
    t = c['rise_time_ps']
    return '' if not t else f'{t:g} ps' if t < 1000 else f'{t / 1000:g} ns'


def _flag(name, cls, x, y, rot):
    return _flag_text(cls, x, y, rot, uuid.uuid5(NS, name))


def flag(cls, x, y, rot, uid):
    """The directive label as a parsed expression."""
    return sx.parse(_flag_text(cls, x, y, rot, uid))


def _flag_text(cls, x, y, rot, uid):
    c = nc.parse(cls)
    prop = lambda k, v: (f'\t\t(property "{k}" "{v}" (at {_num(x)} {_num(y)} 0) (hide yes) (show_name no) (do_not_autoplace no) '
                         '(effects (font (size 1.27 1.27) (italic yes))))\n')
    return (f'\t(netclass_flag "" (length 1.27) (shape dot) (at {_num(x)} {_num(y)} {rot}) (effects (font (size 1.27 1.27)))\n'
            f'\t\t(uuid "{uid}")\n' + ''.join(prop(k, v) for k, v in [('Netclass', cls)] + _fields(c)) + '\t)\n')


def table(rows, extra=None):
    """rows: {class: [net names]} -> text for the sheet"""
    out = ['NET CLASSES - the autorouter reads stage, impedance and speed from the class of each net']
    for cls in sorted(rows, key=lambda k: nc.order(nc.parse(k))):
        c, nets = nc.parse(cls), sorted(rows[cls], key=lambda s: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)])
        facts = ', '.join(v for k, v in _fields(c) if k != 'Stage')
        line = f'{c["stage_number"]}  {cls}' + (f'  ({facts})' if facts else '') + ': '
        for i, n in enumerate(nets):
            add = n + (', ' if i < len(nets) - 1 else '')
            if len(line) + len(add) > 150:
                out.append(line.rstrip())
                line = '      '
            line += add
        out.append(line)
    if extra:
        out.append(extra)
    out.append('Other nets: Default class. Slow single-ended signals, no impedance target, routed last.')
    return '\n'.join(out)


def _nl(s):
    return s.replace('\n', '\\n')


_OURS = re.compile(r'\t\(netclass_flag "".*?\n\t\)\n', re.S)
_TABLE = re.compile(r'\t\(text "NET CLASSES - .*?\n\t\)\n', re.S)


def _end(text, start):
    """Index after the bracket that opens at start."""
    depth, i, quoted = 0, start, False
    while True:
        ch = text[i]
        if quoted:
            if ch == '\\':
                i += 1
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
            if not depth:
                return i + 1
        i += 1


def _bottom(tree):
    """Left edge and lowest point of everything on the sheet, for the table below it."""
    xs, ys = [], []
    for e in tree:
        if not isinstance(e, list) or e[0] in ('lib_symbols', 'netclass_flag'):
            continue
        if e[0] == 'text' and str(e[1]).startswith('NET CLASSES'):
            continue
        a = sx.kid(e, 'at')
        if a:
            x, y = float(a[1]), float(a[2])
            if e[0] == 'text':
                font = sx.kid(sx.kid(e, 'effects'), 'font')
                size = float(sx.kid(font, 'size')[1])
                rows = str(e[1]).replace('\\n', '\n').count('\n') + 1
                just = sx.kid(sx.kid(e, 'effects'), 'justify') or []
                h = rows * size * 1.62
                y = y + (h if 'top' in just else 0 if 'bottom' in just else h / 2)
            elif e[0] == 'symbol':
                y += 7.62
            xs.append(x)
            ys.append(y)
        for p in sx.kids(sx.kid(e, 'pts') or [], 'xy'):
            xs.append(float(p[1]))
            ys.append(float(p[2]))
        for k in ('start', 'end'):
            p = sx.kid(e, k)
            if p:
                xs.append(float(p[1]))
                ys.append(float(p[2]))
    return min(xs), max(ys)


PAPER = {'A5': (210, 148), 'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841)}


def _page(tree):
    p = sx.kid(tree, 'paper')
    w, h = PAPER.get(str(p[1])) or (float(p[2]), float(p[3]))
    return (h, w) if 'portrait' in p else (w, h)


def _boxes(tree):
    """Rough outline (x1, y1, x2, y2) of everything on the sheet, title block included."""
    w, h = _page(tree)
    out, reach = [(w - 120, h - 45, w, h)], {}
    for (kind, *k), pts in anchors(tree).items():
        for x, y, rot in pts:
            if kind == 'U':
                reach.setdefault(k[0], []).append((x, y))
            else:
                n = 2 + 1.2 * len(k[0])                  # text runs away from its anchor; ports can point up or down
                dx, dy = {0: (n, 0), 90: (0, -n), 180: (-n, 0), 270: (0, n)}[int(rot) % 360] if kind == 'L' else (0, 0)
                m = 2 if kind == 'L' else 8
                out.append((min(x, x + dx) - m, min(y, y + dy) - m, max(x, x + dx) + m, max(y, y + dy) + m))
    out += [(min(x for x, _ in v) - 6, min(y for _, y in v) - 6, max(x for x, _ in v) + 12, max(y for _, y in v) + 6) for v in reach.values()]
    for s in sx.kids(tree, 'symbol'):
        for q in sx.kids(s, 'property'):
            hidden = 'yes' in (sx.kid(q, 'hide') or sx.kid(sx.kid(q, 'effects') or [], 'hide') or [])
            if not hidden and str(q[2]):
                x, y = (float(v) for v in sx.kid(q, 'at')[1:3])
                n = 1.2 * len(str(q[2]))
                out.append((x - n / 2, y - 2, x + n, y + 2))
    for t in sx.kids(tree, 'text'):
        if not str(t[1]).startswith('NET CLASSES'):
            x, y = (float(v) for v in sx.kid(t, 'at')[1:3])
            size = float(sx.kid(sx.kid(sx.kid(t, 'effects'), 'font'), 'size')[1])
            rows = str(t[1]).split('\n')
            out.append((x - 1, y - len(rows) * size * 1.62, x + size * max(map(len, rows)), y + len(rows) * size * 1.62))
    return out


def _spot(tree, note):
    """Top left corner for the table: below the drawing, or in a free area when it would leave the page there."""
    x, y = _bottom(tree)
    rows = note.split('\n')
    (pw, ph), w, h = _page(tree), 1.2 * max(map(len, rows)), 2.06 * len(rows)
    if y + 7.62 + h < ph - 12:
        return x, y + 7.62
    boxes = _boxes(tree)
    for y0 in range(15, int(ph - 12 - h), 3):
        for x0 in range(15, int(pw - 12 - w), 5):
            if not any(x0 < b[2] and x0 + w > b[0] and y0 < b[3] and y0 + h > b[1] for b in boxes):
                return x0, y0
    raise SystemExit('no free place for the net class table')


def assign(block):
    """[(net, class, shown name)] for every net that gets a class"""
    out = []
    for n in block.nets:
        cls = choose(block, n)
        if cls:
            if not nc.parse(cls):
                raise SystemExit(f'{block.name}: bad class name {cls}')
            shown = sorted(n.power) or sorted(n.labels)
            out.append((n, cls, shown[0] if shown else unnamed(n)))
    return out


def tag(block):
    with open(block.path, encoding='utf-8', newline='') as f:
        raw = f.read()
    crlf = '\r\n' in raw
    text = _TABLE.sub('', _OURS.sub('', raw.replace('\r\n', '\n')))
    pts, rows, flags = anchors(block.tree), {}, []
    for n, cls, shown in assign(block):
        x, y, rot = pts[_keys(n)[0]][0]
        key = '/'.join([block.name] + (sorted(n.power) + sorted(n.labels) or ['%s:%s' % min((str(sx.val(p[0], 'uuid')), str(p[1])) for p in n.pins)]))
        flags.append((key, cls, x, y, 90 if rot % 180 else 0))
        rows.setdefault(cls, []).append(shown)
    words = table(rows)
    x, y = _spot(block.tree, words)
    snap = lambda v: round(v / 1.27) * 1.27
    note = (f'\t(text "{_nl(words)}" (exclude_from_sim no) (at {_num(snap(x))} {_num(snap(y))} 0)\n'
            f'\t\t(effects (font (size 1.27 1.27)) (justify left top)) (uuid "{uuid.uuid5(NS, block.name + "/table")}")\n\t)\n')
    i = _end(text, text.index('(lib_symbols'))
    nl = text.index('\n', i) + 1
    text = text[:nl] + note + ''.join(_flag(*f) for f in sorted(flags)) + text[nl:]
    with open(block.path, 'w', encoding='utf-8', newline='') as f:
        f.write(text.replace('\n', '\r\n') if crlf else text)
    return len(flags)


def blocks(only=()):
    for p in sorted(glob.glob(os.path.join(glob.escape(REPO), 'Chinmay_*', '**', '*.kicad_block', '*.kicad_sch'), recursive=True)):
        name = os.path.basename(p)[:-len('.kicad_sch')]
        if not only or name in only:
            yield L.Block(name, p, os.path.basename(os.path.dirname(os.path.dirname(p)))[:-len('.kicad_blocks')])


def main(argv):
    if argv[:1] == ['tag']:
        t = [tag(b) for b in blocks(argv[1:])]
        print(f'{sum(t)} nets tagged in {len(t)} blocks')
    elif argv[:1] == ['show']:
        for b in blocks(argv[1:]):
            got = assign(b)
            print(f'\n## {b.name}')
            rows = {}
            for _, c, s in got:
                rows.setdefault(c, []).append(s)
            for c in sorted(rows, key=lambda k: nc.order(nc.parse(k))):
                print(f'  {c}: ' + ', '.join(rows[c]))
            ids = {id(n) for n, _, _ in got}
            rest = [' '.join(sorted(n.power | n.labels)) or '~' + '|'.join(signature(n)) for n in b.nets
                    if id(n) not in ids and (n.power or n.labels or len(n.pins) > 1)]
            print('  Default: ' + ', '.join(rest))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
