import wl_blocks as B, rf_blocks as F
N, I = {}, {}
def A(n, title, info, kw, part, body): N[n] = f'{n} - {title}\n{body.strip()}'; I[n] = (info, kw + ' wireless transceiver module', part)
LINE = 'LINE: 50 ohm grounded coplanar line, 1.2 mm wide with 0.2 mm gap, for 2-layer FR4 of 1.6 mm. The top ground beside the line belongs to it. On a 4-layer board with 0.21 mm to the ground plane use 0.38 mm.'
MATCH = 'MATCHING: fit L1 = 0R, both shunt capacitors not fitted. Measure the antenna in the final housing, then choose the parts.'
PCBANT = 'ANTENNA: put the module at the board edge with the antenna pointing outwards. No copper on any layer in the marked area, no metal near it.'
ONE = 'SOURCE: single maker. The footprint fits only this module family.'
A('RF_WIFI_ESP32C3', 'Wi-Fi 4 (2.4 GHz) and Bluetooth LE 5 module, RISC-V processor, native USB.', 'Wi-Fi 4 and Bluetooth LE 5 module ESP32-C3-WROOM-02', 'wifi wlan bluetooth ble esp32 c3', B.C3, f'''
SUPPLY: 3.0 V to 3.6 V. Plan a source for at least 500 mA, transmit peaks are about 350 mA.
CONNECT: UART on W3_TXD and W3_RXD, or USB directly on W3_USB_DP and W3_USB_DM.
RESET: R1 and C1 delay EN by about 10 ms. EN low resets the module.
BOOT PINS: IO2, IO8 and IO9 (W3_BOOT) must be high at reset for normal start. W3_BOOT low at reset starts the loader. Do not pull IO2 or IO8 low from outside.
{PCBANT}
GPIO: all other pins have a label. In the layout these pads are left open for your own tracks.
{ONE}''')
A('RF_WIFI_ESP32S3', 'Wi-Fi 4 (2.4 GHz) and Bluetooth LE 5 module, dual core, native USB, many GPIO.', 'Wi-Fi 4 and Bluetooth LE 5 module ESP32-S3-WROOM-1', 'wifi wlan bluetooth ble esp32 s3', B.S3, f'''
SUPPLY: 3.0 V to 3.6 V. Plan a source for at least 500 mA.
CONNECT: UART on WS_TXD and WS_RXD, or USB on WS_USB_DP and WS_USB_DM.
RESET: R1 and C1 delay EN by about 10 ms.
BOOT PINS: WS_BOOT (IO0) high = normal start, low at reset = loader. IO45 and IO46 must be low or open at reset. IO3 selects the JTAG source, leave it open if not needed.
PSRAM: on N8R8 modules IO35, IO36 and IO37 are used inside the module. Do not connect them.
{PCBANT}
GPIO: all other pins have a label. In the layout these pads are left open for your own tracks.
{ONE}''')
A('RF_WIFI6_ESP32C6', 'Wi-Fi 6 (2.4 GHz), Bluetooth LE, Zigbee and Thread in one module, native USB.', 'Wi-Fi 6, Bluetooth LE, Zigbee and Thread module ESP32-C6-MINI-1', 'wifi 6 wlan bluetooth ble zigbee thread matter 802.15.4 esp32 c6', B.C6, f'''
SUPPLY: 3.0 V to 3.6 V. Plan a source for at least 500 mA.
CONNECT: UART on W6_TXD and W6_RXD, or USB on W6_USB_DP and W6_USB_DM.
RESET: R1 and C1 delay EN by about 10 ms.
BOOT PINS: W6_BOOT (IO9) high = normal start, low at reset = loader. IO8 must be high for the loader. IO4, IO5 and IO15 are also read at reset, leave them open during reset.
{PCBANT}
LAYOUT: the top ground under the module joins its ground pads and carries heat to the vias. The +3V3 track under the module is short and wide.
GPIO: all other pins have a label. In the layout these pads are left open for your own tracks.
{ONE}''')
A('RF_BLE_NRF52840', 'Bluetooth LE 5, Zigbee and Thread module, Arm Cortex-M4F, USB.', 'Bluetooth LE, Zigbee and Thread module with nRF52840', 'bluetooth ble zigbee thread 802.15.4 nrf52840', B.NRF, f'''
SUPPLY: 1.8 V to 3.6 V. VDD and VDDH are joined, so the internal high-voltage regulator is not used.
CONNECT: program over BN_SWDIO, BN_SWCLK, BN_RESET_N. UART on BN_TXD (P0.06) and BN_RXD (P0.08), any other pin works too.
USB: BN_VBUS takes 5 V from the USB connector, only needed for USB. R1 and R2 are in series with the data lines. Add an ESD part at the connector.
RESET: P0.18 has an internal pull-up when it is set up as reset pin.
32 kHz: P0.00 and P0.01 take a 32.768 kHz crystal for lower sleep current. Without it use the internal RC oscillator.
{PCBANT}
GPIO: all other pins have a label. In the layout these pads are left open. The six pads in the middle need vias.
SECOND VERSION: MDBT50Q-P1MV2 has a PCB antenna and the same pads. nRF52840 modules of other makers have other footprints.''')
A('RF_BLE_RN4871', 'Bluetooth LE module with UART commands, no firmware needed.', 'Bluetooth LE module RN4871 with UART command interface', 'bluetooth ble uart rn4871', B.RN, f'''
SUPPLY: 1.9 V to 3.6 V, below 20 mA.
CONNECT: host transmit to BR_RXD, host receive to BR_TXD, 115200 baud. Flow control on BR_RTS and BR_CTS is optional.
MODE: BR_MODE high = normal operation. Low at reset = firmware update.
{PCBANT} The rectangle inside the module outline must also stay free of tracks.
FIRMWARE: check the firmware version when you order, the last digits of the part number name it.
{ONE}''')
A('RF_ZIGBEE_XBEE3', 'Zigbee 3.0 module with UART, sets up the network without own firmware.', 'Zigbee 3.0 module Digi XBee 3 SMT', 'zigbee 802.15.4 xbee mesh', B.XB, f'''
SUPPLY: 2.1 V to 3.6 V. The PRO version draws up to 135 mA when it transmits.
CONNECT: host transmit to ZB_RXD, host receive to ZB_TXD, 9600 baud after delivery.
PINS: ZB_COMM low at start-up helps to join a network. ZB_ASSOC drives a status LED through a resistor. ZB_SLEEP_RQ high sends the module to sleep when pin sleep is on.
{PCBANT} The U.FL version needs no free area.
SOURCE: single maker. The SMT footprint also takes other Digi XBee radios (DigiMesh, 802.15.4, sub-GHz versions).
CHEAPER: RF_WIFI6_ESP32C6 and RF_BLE_NRF52840 also run Zigbee, with own firmware.''')
RFM = f'''CONNECT: SPI mode 0, up to 10 MHz.
{{}}
ANTENNA: U.FL connector J1. Never transmit without an antenna.
{MATCH}
{LINE}'''
A('RF_LORA_RFM95W', 'LoRa and FSK transceiver, 868 or 915 MHz, up to +20 dBm, SPI.', 'LoRa transceiver RFM95W (SX1276), 868/915 MHz', 'lora sx1276 rfm95 868 MHz 915 MHz fsk', B.RFM95, f'''
SUPPLY: 1.8 V to 3.7 V, 120 mA at +20 dBm.
{RFM.format("INTERRUPTS: LO_DIO0 is needed (packet sent, packet received). LO_DIO1 and LO_DIO2 are needed for LoRaWAN software." + chr(10) + "RESET: leave LO_RESET open or drive it low for at least 0.1 ms. It must float during power-up.")}
BAND: order the 868 MHz or the 915 MHz version for your region. Keep to the local power and duty cycle limits.
SECOND SOURCE: DreamLnk DL-RFM95 is sold as pin-compatible. Compare its drawing before you order. RFM69HCW fits the same pads but is not LoRa.''')
A('RF_LORAWAN_RAK3172', 'LoRaWAN module with AT commands, the LoRaWAN software is inside.', 'LoRaWAN module RAK3172 (STM32WLE5) with AT commands', 'lora lorawan rak3172 stm32wl 868 MHz 915 MHz', B.RAK, f'''
SUPPLY: 2.0 V to 3.6 V, 87 mA at +20 dBm on 868 MHz.
CONNECT: AT commands on LW_RXD and LW_TXD (UART2), 115200 baud. Old firmware uses 9600 baud.
BOOT: LW_BOOT0 high at reset starts the loader. R2 holds it low.
OWN FIRMWARE: program over LW_SWDIO, LW_SWCLK. All free pins have a label.
VERSION: order "NI" (no IPEX), only this one has the antenna signal on pin 12. For modules with an IPEX connector leave out the antenna parts.
BAND: 8 = 868 MHz group, 9 = 915 MHz group.
{MATCH}
{LINE}
{ONE}''')
A('RF_FSK_RFM69HCW', 'sub-GHz FSK and OOK transceiver, 868 or 915 MHz, up to +20 dBm, SPI.', 'FSK/OOK transceiver RFM69HCW, 868/915 MHz', 'fsk ook ism rfm69 868 MHz 915 MHz', B.RFM69, f'''
USE: simple private links, faster than LoRa (up to 300 kbit/s) with shorter range.
SUPPLY: 1.8 V to 3.6 V, 130 mA at +20 dBm.
{RFM.format("INTERRUPTS: FS_DIO0 is needed." + chr(10) + "RESET: FS_RESET is active high. R2 holds it low.")}
BAND: order the 868 MHz or the 915 MHz version for your region.
SECOND SOURCE: none with the same radio chip. The footprint is shared with the RFM95W.''')
A('RF_UWB_DWM3000', 'ultra-wideband module for distance measurement, channels 5 and 9, IEEE 802.15.4z.', 'Ultra-wideband transceiver module DWM3000', 'uwb ultra wideband ranging 802.15.4z dw3000', B.UWB, f'''
USE: distance between two modules to about 10 cm, indoor location.
SUPPLY: 2.5 V to 3.6 V for pins 6 and 7. Pin 5 is the supply of the digital pins. All three are joined here.
CONNECT: SPI mode 0. UW_IRQ needs R1 (100k) to ground. R3 keeps the chip select high.
RESET: drive UW_RESET_N low with an open-drain output only. Never drive it high.
WAKE UP: UW_WAKEUP high wakes the module from sleep.
{PCBANT} Leave 10 mm free around the antenna if possible.
{ONE} The pads are the same as on the older DWM1000, the radio is not compatible with it.''')
A('RF_NFC_ST25DV', 'NFC tag with I2C, a phone reads and writes the memory without contact.', 'NFC type 5 tag ST25DV04K with I2C and energy harvesting', 'nfc rfid iso15693 tag st25dv 13.56 MHz', B.NFC, f'''
USE: set up a device with a phone, read data with the device switched off.
SUPPLY: 1.8 V to 5.5 V.
COIL: connect a coil of about 4.8 uH to J1 or to NT_AC0 and NT_AC1 (28.5 pF inside the chip, 13.56 MHz). C1 is a tuning position, not fitted. A PCB coil can replace J1.
PCB COIL: no ground plane and no metal under the coil.
CONNECT: I2C on NT_SDA and NT_SCL. NT_GPO is an open-drain signal, it reports an NFC event.
PULL-UPS: leave out R2 and R3 when the bus already has them.
ENERGY: NT_VEH gives a few mA from the field of the phone.
SOURCE: single maker. ST25DV16K and ST25DV64K have more memory and the same pinout.
READER: this block is a tag, it cannot read other tags.''')
A('RF_GNSS_MAXM10S', 'GNSS receiver for GPS, Galileo, GLONASS and BeiDou, with supply for an active antenna.', 'GNSS receiver module MAX-M10S with active antenna supply', 'gnss gps galileo glonass beidou receiver max-m10', B.GN, f'''
RECEIVER ONLY: this block does not transmit.
SUPPLY: 3.3 V here. V_BCKP is joined to it. For a fast start after power-off give pin 6 its own backup battery.
CONNECT: UART on GN_TXD and GN_RXD, 9600 baud. I2C on GN_SDA and GN_SCL. GN_PPS gives one pulse per second.
ACTIVE ANTENNA: R1 and L1 feed 3.3 V to J1. C4 blocks it from the receiver input. For a passive antenna leave out L1.
SHORT CIRCUIT: R1 limits the current, but a permanent short overheats it.
{LINE}
SECOND SOURCE: none maker-independent. Older u-blox MAX-M8Q fits the same pads (its TX and RX work the same way, check the notes on pin 15 and 18). Other makers sell modules in this 9.7 x 10.1 mm size, compare the pinout.''')
A('RF_CELL_BG95', 'mobile network module, LTE Cat M1, NB-IoT and 2G, with SIM holder, level shifters and GNSS input.', 'LTE-M, NB-IoT and EGPRS module BG95-M3 with nano SIM and UART level shifters', 'cellular lte-m cat m1 nb-iot 2g egprs gsm gnss sim bg95', B.BG, f'''
POWER NETS: +3V8 and GND are global: rename them per instance. All other nets are local labels.
SUPPLY: 3.3 V to 4.3 V, 3.8 V typical. 2G needs peaks of 2.7 A. The voltage must not fall below 3.3 V during a peak.
HOST UART: CE_TXD and CE_RXD at the voltage on CE_VIO (1.8 V to 5 V). Q3 and Q4 shift the 1.8 V of the module. Good for 115200 baud.
ALL OTHER PINS are 1.8 V: STATUS, PSM_IND, NETLIGHT, RTS, CTS, DTR, RI. Do not connect them to 3.3 V directly.
SWITCH ON: CE_PWR_ON high for 0.5 s to 1 s. Same pin 0.65 s to 1.5 s switches off. CE_RESET high resets, only for emergencies.
USB: bring CE_USB_DP, CE_USB_DM, CE_USB_VBUS and CE_USB_BOOT to test points, they are needed for a firmware update.
OPEN PINS: 27, 51 and 84 must not be pulled up or down at start.
SIM: R11 to R13 and C11 to C13 filter the lines, D1 protects them. Short tracks, away from the antenna.
SIM HOLDER: the second part, GCT SIM8061, has the same pins, contact pads and pitch. Compare the position of its shell pads before you buy it.
ANTENNAS: J2 mobile network, J3 passive GNSS antenna. J2 has no ESD diode because 2G transmits up to +33 dBm. If users can touch the connector, add a part rated for that.
{MATCH} Same for L2, C16 and C17.
{LINE}
DATA SOURCE: pin rules and values from the Quectel BG95 hardware design V1.5. Compare with the newest version before production.
{ONE} Quectel BG950 is offered as successor. Check the approval of the module for your country and network.''')
