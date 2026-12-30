# Block index

Made by `tools/block_index.py`. Do not edit by hand. Search it for a function or a part before you draw a new block.

245 blocks. "DNP" is the number of parts that are not fitted. "Nets" lists the net labels, internal ones included.

## Chinmay_ADC (6)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| ADC_DS16_ADS1115 | ADS1115IDGSR | 4-channel 16-bit delta-sigma ADC with I2C, RC filter per channel, address strap. | D16_A0, D16_A1, D16_A2, D16_A3, D16_ALERT, D16_IN0, D16_IN1, D16_IN2, D16_IN3, D16_SCL, D16_SDA | GND, VDDA | 2 | yes |  |
| ADC_DS24_ADS1220 | ADS1220IPWR | 24-bit delta-sigma ADC for RTD and bridge sensors, ratiometric reference resistor, SPI. | D24_A0, D24_A1, D24_CS_N, D24_DRDY_N, D24_MISO, D24_MOSI, D24_REFP, D24_RTD1, D24_RTD2, D24_RTD3, D24_SCLK | GND, VDDA, VDDD | 0 | yes |  |
| ADC_DS24_ADS131M04 | ADS131M04IPWR | 4-channel simultaneous 24-bit delta-sigma ADC for power metering, differential RC filters, SPI. | PM_A0N, PM_A0P, PM_A1N, PM_A1P, PM_A2N, PM_A2P, PM_A3N, PM_A3P, PM_CLKIN, PM_CS_N, PM_DRDY_N, PM_IN0N +11 more | GND, VDDA, VDDD | 0 | yes |  |
| ADC_ISO_AMC1306 | AMC1306M25DWVR | Isolated delta-sigma modulator for shunt current, +-250 mV, dual-sourced. | IM_CLK, IM_DATA, IM_SH_N, IM_SH_P | GND, GND_ISO, VDDD, VDD_ISO | 0 | yes |  |
| ADC_SAR12_MCP3208 | MCP3208-CI/SL | 8-channel 12-bit SAR ADC with SPI, RC filter per channel, supply or external reference. | M8_A0, M8_A1, M8_A2, M8_A3, M8_A4, M8_A5, M8_A6, M8_A7, M8_CS_N, M8_IN0, M8_IN1, M8_IN2 +9 more | GND, VDDA | 0 | yes |  |
| ADC_SAR16_ADS8860 | ADS8860IDGSR, TLV9061IDBVR, REF5025AIDR | 16-bit SAR ADC with driver op amp and 2.5 V reference, SPI, 100 kSPS, every IC dual-sourced. | S16_AVDD, S16_CONVST, S16_IN, S16_MISO, S16_SCLK, S16_VREF | GND, VDDA, VDDD | 0 | yes |  |

## Chinmay_BUCK (11)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| BUCK_LT8640S | LT8640SEV#PBF | BUCK LT8640S - 42V 6A Silent Switcher 2 synchronous buck | EN, FB, PG, RT, SS, SW, VIN, VOUT | GND | 0 | yes |  |
| BUCK_LT8645S | LT8645SEV#PBF | BUCK LT8645S - 65V 8A Silent Switcher 2 synchronous buck | EN, FB, PG, RT, SS, SW, VIN, VOUT | GND | 0 | yes |  |
| BUCK_LT8648S | LT8648SEV#PBF | BUCK LT8648S - 42V 15A Silent Switcher 2 synchronous buck | EN, FB, INTVCC, PG, RT, SS, SW, VC, VCRC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_MAX17503 | MAX17503ATP+ | BUCK MAX17503 - 4.5-60V 2.5A synchronous buck | BST, EN, FB, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_MAX17506 | MAX17506ATP+, SIS468DN-T1-GE3 | BUCK MAX17506 - 4.5-60V 5A synchronous buck | BST, DL, DLG, EN, FB, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_MAX17761 | MAX17761ATC+ | BUCK MAX17761 - 4.5-76V 1A synchronous buck | COMP, EN, FB, PG, RT, SS, SW, VCC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_MP8795H | MP8795HGLE-Z | BUCK MP8795H - 4-16V 20A synchronous buck | BST, CS, EN, FB, PG, REF, SW, VCC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_RAA211450 | RAA211450GSP#HA0 | BUCK RAA211450 - 4.5-42V 5A synchronous buck | BST, EN, FB, FS, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_RAA211630 | RAA211630GSP#HA0 | BUCK RAA211630 - 4.5-60V 3A synchronous buck | BST, EN, FB, FS, PG, SS, SW, VCC, VIN, VOUT | GND | 0 | yes |  |
| BUCK_TLV62569 | TLV62569DBVR | 2.5 to 5.5 V input, 2 A synchronous buck with an output of 0.8 to 3.3 V, SOT-23-5. | EN, FB, SW | GND, VIN, VOUT | 0 | yes |  |
| BUCK_TPS563201 | TPS563201DDCR | 4.5 to 17 V input, 3 A synchronous buck with an output of 1.0 to 5 V, SOT-23-6. | EN, FB, SW | GND, VIN, VOUT | 0 | yes |  |

## Chinmay_CAN (5)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| CAN_MCP2518FD | MCP2518FD-E/SL, ECS-400-8-36CKM-TR, MCP2562FD-E/SN +2 more | SPI CAN FD node: MCP2518FD controller, reused 40 MHz crystal block and reused CAN_MCP2562FD transceiver block with EMC_CAN_FD front end. | 3V3, 5V, CANFD_CLKO, CANFD_CS_N, CANFD_INT1_N, CANFD_INT_N, CANFD_OSC1, CANFD_OSC2, CANFD_RXCAN, CANFD_SCK, CANFD_SDI, CANFD_SDO +7 more | GND | 8 | yes | XTAL_40MHz_ECX2236, CAN_MCP2562FD, EMC_CAN_FD |
| CAN_MCP2562FD | MCP2562FD-E/SN, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | MCP2562FD-E/SN CAN FD transceiver with VIO, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions). | 3V3, 5V, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | yes | EMC_CAN_FD |
| CAN_TCAN1044AV | TCAN1044AVDRQ1, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | TCAN1044AVDRQ1 CAN FD transceiver with VIO, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions). | 3V3, 5V, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | yes | EMC_CAN_FD |
| CAN_TCAN3413 | TCAN3413DR, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | TCAN3413DR CAN FD transceiver with VIO, single 3.3 V supply, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions | 3V3, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | yes | EMC_CAN_FD |
| CAN_TJA1057GT3 | TJA1057GT/3J, ESD2CANFD24DBZRQ1, ACT1210D-510-2P-TL00 | TJA1057GT/3J CAN FD transceiver with VIO, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions). | 3V3, 5V, CANH, CANH_X, CANL, CANL_X, CAN_RXD, CAN_SPLIT, CAN_STB, CAN_TXD | GND | 7 | yes | EMC_CAN_FD |

## Chinmay_EMC (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| EMC_CAN_FD | ACT1210D-510-2P-TL00, ESD2CANFD24DBZRQ1 | CAN / CAN FD bus EMC front end: ESD2CANFD24 ESD, TDK ACT1210D-510 51 uH common mode choke with 0R bypass provision, split termination and bus-cap provisions (DN | BUS_H, BUS_L, CAN_SPLIT, TXR_H, TXR_L | GND | 7 | yes |  |
| EMC_ETH_MDI | TPD4E05U06DQAR | 10/100 Ethernet MDI ESD protection: TI TPD4E05U06 4-channel 0.5 pF array on TX and RX pairs (PHY side of the magnetics). Embedded by SPI Ethernet blocks; reusab | MDI_RD_N, MDI_RD_P, MDI_TD_N, MDI_TD_P | GND | 0 | yes |  |
| EMC_RS485 | ESD762DBZR, ACT1210D-510-2P-TL00 | RS-485/RS-422 pair EMC front end: ESD762 low-capacitance ESD/surge diode, ACT1210D common mode choke provision with 0R bypass, termination and fail-safe bias (D | BUS_N, BUS_P, TXR_N, TXR_P, VCC_485 | GND | 4 | yes |  |
| EMC_USB2_HS | TPD2E2U06DCKR, ACM2012-900-2P-T002, SMF5.0CA | USB 2.0 high-speed EMC front end: TDK ACM2012-900 common mode filter provision with 0R bypass, TPD2E2U06 low-capacitance ESD on D+/D-, SMF5.0CA TVS on VBUS. Emb | BUS_DM, BUS_DP, BUS_VBUS, TXR_DM, TXR_DP | GND | 1 | yes |  |

## Chinmay_ETH_PHY (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| ETH_PHY_DP83825I | DP83825IRMQR, ECS-250-8-36B2-CKM-TR | Texas Instruments DP83825I ultra-small low-power 10/100 RMII Ethernet PHY, WQFN-24 3x3 0.4 mm pitch (leader/follower RMII). 25 MHz crystal (leader) giving 50 MH | LED0, MDC, MDIO, MDI_RDM, MDI_RDP, MDI_TDM, MDI_TDP, PHY_INT_N, PHY_RST_N, RBIAS, RMII_CRS_DV, RMII_REF_CLK +10 more | GND | 0 | yes |  |
| ETH_PHY_DP83867 | DP83867IRRGZR, ECS-250-8-36B2-CKM-TR | Texas Instruments DP83867IR robust 10/100/1000 Ethernet PHY with RGMII (QFN-48 RGZ 7x7), MDC/MDIO, 25 MHz crystal, RBIAS 11k, 1 uF + 0.1 uF per supply pin on 2. | CLK_OUT, GPIO0, GPIO1, JTAG_CLK, JTAG_TDI, JTAG_TDO, JTAG_TMS, LED0, LED1, LED2, MDC, MDIO +30 more | GND | 5 | yes |  |
| ETH_PHY_KSZ8081RNA | KSZ8081RNACA-TR, ECS-250-8-36B2-CKM-TR | Microchip KSZ8081RNA 10/100 RMII Ethernet PHY (25 MHz mode, REF_CLK out at 50 MHz), QFN-24 4x4. MAC-side RMII + MDC/MDIO, 25 MHz crystal, REXT, decoupling. MDI  | LED0, MDC, MDIO, MDI_RXM, MDI_RXP, MDI_TXM, MDI_TXP, PHY_INT_N, PHY_RST_N, REXT, RMII_CRS_DV, RMII_REF_CLK +11 more | GND | 0 | yes |  |
| ETH_PHY_LAN8720A | LAN8720A-CP-TR, ECS-250-8-36B2-CKM-TR | Microchip LAN8720A small-footprint 10/100 RMII Ethernet PHY with HP Auto-MDIX, QFN-24 4x4. MAC-side RMII + SMI, 25 MHz crystal, RBIAS 12.1k, decoupling. MDI pin | LED1, LED2, MDC, MDIO, MDI_RXN, MDI_RXP, MDI_TXN, MDI_TXP, PHY_RST_N, RBIAS, RMII_CRS_DV, RMII_REF_CLK +11 more | GND | 0 | yes |  |

## Chinmay_ETH_SPI (1)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| ETH_SPI_W5500 | W5500, ECS-250-8-36CKM-TR, TPD4E05U06DQAR | WIZnet W5500 SPI Ethernet controller (hardwired TCP/IP, 10/100 MAC+PHY) per WIZnet RJ45-with-magnetics reference, reused 25 MHz crystal block and EMC_ETH_MDI ES | 3V3, 3V3A, ETH_INT_N, ETH_LED_ACT, ETH_LED_LINK, ETH_MISO, ETH_MOSI, ETH_PMODE0, ETH_PMODE1, ETH_PMODE2, ETH_RCT, ETH_RD_N +20 more | GND | 1 | yes | XTAL_25MHz_ECX2236, EMC_ETH_MDI |

## Chinmay_FPGA (3)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| FPGA_ARTIX7_35T | XC7A35T-1FTG256C, TLV62569DBVR, W25Q128JVSIQ +1 more | AMD Artix-7 XC7A35T FPGA core in FTG256: 33k logic cells, 1.0 V, 1.8 V and 3.3 V bucks from 5 V in the required order, 128 Mbit x4 configuration flash (reused N | A7_CCLK, A7_CLK, A7_DONE, A7_FCS, A7_FD0, A7_FD1, A7_FD2, A7_FD3, A7_INIT_B, A7_IO_0_14, A7_IO_0_15, A7_IO_0_34 +171 more | +1V0, +1V8, +3V3, +5V, GND, VCCADC | 3 | yes | NOR_QSPI_128Mb_W25Q128JVS, XO_50MHz_ECS2520MV |
| FPGA_ECP5_25F | LFE5U-25F-6TG144C, TLV62569DBVR, TLV75525PDBVR +2 more | Lattice ECP5 LFE5U-25F FPGA core in TQFP-144: 24k LUTs, 1.1 V and 3.3 V bucks and 2.5 V LDO from 5 V in the required order, 128 Mbit configuration flash (reused | ECP_CCLK, ECP_CFG0, ECP_CFG1, ECP_CFG2, ECP_CLK, ECP_DONE, ECP_FCS, ECP_FD0, ECP_FD1, ECP_INITN, ECP_OSC_EN, ECP_PB13A +103 more | +1V1, +2V5, +3V3, +5V, GND, VCCAUX | 0 | yes | NOR_QSPI_128Mb_W25Q128JVS, XO_25MHz_ECS2520MV |
| FPGA_ICE40UP5K | ICE40UP5K-SG48I, TLV75512PDBVR, TLV75533PDBVR +3 more | Lattice iCE40UP5K FPGA core: 5280 LUTs, 1.2 V and 3.3 V LDOs from 5 V in the required order, 128 Mbit configuration flash (reused NOR block), 12 MHz oscillator  | ICE_CCLK, ICE_CDONE, ICE_CLK, ICE_CRESET, ICE_FCS, ICE_FD0, ICE_FD1, ICE_FD2, ICE_FD3, ICE_IOB_0a, ICE_IOB_13b, ICE_IOB_16a +35 more | +1V2, +3V3, +5V, GND, VCCIO0, VCCIO2, VCCPLL, VCC_VPP | 0 | yes | NOR_QSPI_128Mb_W25Q128JVS, XO_12MHz_ECS2520MV |

## Chinmay_GPU (18)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| GPU_BRICK_12V | DRQ-12/50-L48NB-C, LTV-217-B-G, BSS138LT1G +1 more | Isolated 48 V to 12 V 600 W quarter-brick supply for one GPU. Supply ports and GND are global nets: rename them per instance. | BK_12V, BK_48V, BK_48V_RTN, BK_EN, BK_LEDK, BK_ONOFF, BK_TRIM | +3V3, GND | 2 | yes |  |
| GPU_CSI_CAM | FH12-22S-0.5SH(55), BSS138LT1G, TCA9546APWR | Two MIPI CSI camera ports with I2C switch. Supply ports and GND are global nets: rename them per instance. | CM_A_3V3, CM_A_CLK_N, CM_A_CLK_P, CM_A_D0_N, CM_A_D0_P, CM_A_D1_N, CM_A_D1_P, CM_A_D2_N, CM_A_D2_P, CM_A_D3_N, CM_A_D3_P, CM_A_MCLK +27 more | +1V8, +3V3, GND | 0 | yes |  |
| GPU_ETH_RJ45 | JK0654219NL | Gigabit Ethernet jack with magnetics for a module with a built-in PHY. Supply ports and GND are global nets: rename them per instance. | ET_ACT_N, ET_CT1, ET_CT2, ET_CT3, ET_CT4, ET_LA1, ET_LA2, ET_LINK_N, ET_MDI0_N, ET_MDI0_P, ET_MDI1_N, ET_MDI1_P +5 more | +3V3, GND | 0 | yes |  |
| GPU_FAN | 0470531000, BSS138LT1G | 4-pin fan port with 1.8 V to 3.3 V level shifters. Supply ports and GND are global nets: rename them per instance. | FN_PWM, FN_PWM_FAN, FN_TACH, FN_TACH_FAN, FN_TACH_R, FN_VFAN | +1V8, +3V3, GND | 0 | yes |  |
| GPU_FAN5 | EMC2305-1-AP-TR | Five-fan controller with closed-loop speed control. Supply ports and GND are global nets: rename them per instance. | F5_ADDR, F5_ALERT_N, F5_CLK, F5_PWM1, F5_PWM2, F5_PWM3, F5_PWM4, F5_PWM5, F5_SCL, F5_SDA, F5_T1, F5_T2 +9 more | +3V3, GND | 0 | yes |  |
| GPU_HDMI | 10029449-001RLF, BSS138LT1G, TPD4E05U06DQAR +2 more | HDMI output from the DisplayPort pins of a Jetson module. Supply ports and GND are global nets: rename them per instance. | HM_5V, HM_CEC, HM_CKC_N, HM_CKC_P, HM_CK_N, HM_CK_P, HM_D0C_N, HM_D0C_P, HM_D0_N, HM_D0_P, HM_D1C_N, HM_D1C_P +14 more | +1V8, +3V3, +5V, GND | 0 | yes |  |
| GPU_HOTSWAP_24V | LM5069MM-2/NOPB, IPB020N10N5LFATMA1, SMBJ30A +2 more | Hot-swap and inrush limiter for a 24 V robot battery, 11 A limit. Supply ports and GND are global nets: rename them per instance. | HL_OFF, HL_OVLO, HL_PGD, HL_PWR, HL_TIMER, HL_UVLO, HL_VIN, HL_VOUT | +3V3, GND | 0 | yes |  |
| GPU_HOTSWAP_48V | LM5069MM-2/NOPB, IPB020N10N5LFATMA1, SMCJ60A +2 more | Hot-swap and inrush limiter for a 48 V server bus, 18 A limit. Supply ports and GND are global nets: rename them per instance. | HH_OFF, HH_OVLO, HH_PGD, HH_PWR, HH_TIMER, HH_UVLO, HH_VIN, HH_VOUT | +3V3, GND | 0 | yes |  |
| GPU_M2_NVME | 1-2199230-6, LTST-C190GKT | M.2 key M socket for an NVMe SSD, PCIe x4. Supply ports and GND are global nets: rename them per instance. | NV_CLKREQ_N, NV_CLK_N, NV_CLK_P, NV_LED_N, NV_PEDET, NV_PERST_N, NV_RX0_N, NV_RX0_P, NV_RX1_N, NV_RX1_P, NV_RX2_N, NV_RX2_P +20 more | +3V3, GND | 0 | yes |  |
| GPU_M2_WIFI | 2199230-6, LTST-C190GKT, LTST-C190YKT | M.2 key E socket for Wi-Fi and Bluetooth. Supply ports and GND are global nets: rename them per instance. | WF_ALERT_N, WF_CLKREQ_N, WF_CLK_N, WF_CLK_P, WF_I2C_SCL, WF_I2C_SDA, WF_I2S_DIN, WF_I2S_DOUT, WF_I2S_FS, WF_I2S_SCK, WF_LED1_N, WF_LED2_N +18 more | +3V3, GND | 0 | yes |  |
| GPU_PCIE_X16 | 10018784-10203TLF | PCI Express x16 slot for a GPU card with AC capacitors. Supply ports and GND are global nets: rename them per instance. | PX_CLKREQ_N, PX_CLK_N, PX_CLK_P, PX_PERST_N, PX_PRSNT_N, PX_RX0_N, PX_RX0_P, PX_RX10_N, PX_RX10_P, PX_RX11_N, PX_RX11_P, PX_RX12_N +92 more | +12V, +3V3, +3V3_AUX, GND | 0 | yes |  |
| GPU_PWR_16PIN | 10164279-124121LF, INA238AIDGSR | 12V-2x6 600 W output for a GPU card with power measurement. Supply ports and GND are global nets: rename them per instance. | GP_12V_IN, GP_12V_OUT, GP_ALERT_N, GP_CABLE_N, GP_KN, GP_KP, GP_PWR_STABLE, GP_SCL, GP_SDA, GP_SENSE0, GP_SENSE1 | +3V3, GND | 0 | yes |  |
| GPU_PWR_SEQ | SN74LVC1G175DBVR, L78L33ABUTR, SN74LVC2G14DBVR +3 more | Power button, reset, recovery and start-up sequence for a Jetson module. Supply ports and GND are global nets: rename them per instance. | PS_BTN, PS_CARRIER_EN, PS_CLR_N, PS_FORCE_RECOVERY_N, PS_LONG_N, PS_POWER_EN, PS_PRESS, PS_Q, PS_SHUTDOWN_REQ_N, PS_SYS_RESET_N, PS_VG, PS_VIN | +3V3_AON, GND | 1 | yes |  |
| GPU_SMBUS8 | TCA9548APWR, TCA9555PWR | Eight-channel SMBus switch with presence and power-good inputs for GPU cards. Supply ports and GND are global nets: rename them per instance. | SM_A0, SM_INT_N, SM_PRSNT0_N, SM_PRSNT1_N, SM_PRSNT2_N, SM_PRSNT3_N, SM_PRSNT4_N, SM_PRSNT5_N, SM_PRSNT6_N, SM_PRSNT7_N, SM_PWROK0, SM_PWROK1 +25 more | +3V3, GND | 0 | yes |  |
| GPU_SOM_AGX | 2034560003, BAT54CLT1G | Jetson AGX Thor module connector with input capacitors, clock battery and spacers. Supply ports and GND are global nets: rename them per instance. | JA_CAN0_DIN, JA_CAN0_DOUT, JA_CAN1_DIN, JA_CAN1_DOUT, JA_CAN2_DIN, JA_CAN2_DOUT, JA_CAN3_DIN, JA_CAN3_DOUT, JA_CARRIER_POWER_ON, JA_CSI0_CLK_N, JA_CSI0_CLK_P, JA_CSI0_D0_N +390 more | GND, VIN_3V3, VIN_5V, VIN_HV | 0 | yes |  |
| GPU_SOM_ORIN | 2309413-1, BAT54CLT1G | Jetson Orin NX and Orin Nano module socket with input capacitors, clock battery and spacers. Supply ports and GND are global nets: rename them per instance. | JN_CAM0_MCLK, JN_CAM0_PWDN, JN_CAM1_MCLK, JN_CAM1_PWDN, JN_CAM_I2C_SCL, JN_CAM_I2C_SDA, JN_CAN_RX, JN_CAN_TX, JN_CLK_32K_OUT, JN_CSI0_CLK_N, JN_CSI0_CLK_P, JN_CSI0_D0_N +172 more | GND, VDD_IN | 0 | yes |  |
| GPU_USB3_A | 0483930003, TPD4E05U06DQAR, USBLC6-2SC6 +1 more | USB 3.2 Gen 1 type A host port with power switch and ESD protection. Supply ports and GND are global nets: rename them per instance. | U3_DM, U3_DP, U3_EN, U3_OC_N, U3_RX_N, U3_RX_P, U3_TXC_N, U3_TXC_P, U3_TX_N, U3_TX_P, U3_VBUS | +3V3, +5V, GND | 0 | yes |  |
| GPU_USBC_DEV | USB4105-GF-A, USBLC6-2SC6, BSS138LT1G | USB-C device port for flashing a Jetson module. Supply ports and GND are global nets: rename them per instance. | UC_CC1, UC_CC2, UC_DM, UC_DP, UC_VBUS, UC_VBUS_DET_N | GND | 0 | yes |  |

## Chinmay_LDO (7)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| LDO_AZ1117C | AZ1117CH-ADJTRG1 | LDO AZ1117C - 18V 1A (0.8A spec) adjustable LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |
| LDO_LM1084 | LM1084ISX-ADJ/NOPB | LDO LM1084 - 29V 5A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |
| LDO_LM1085 | LM1085ISX-ADJ/NOPB | LDO LM1085 - 29V 3A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |
| LDO_LM1086 | LM1086ISX-ADJ/NOPB | LDO LM1086 - 29V 1.5A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |
| LDO_LT3080 | LT3080EST#PBF | LDO LT3080 - 36V 1.1A single-resistor LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |
| LDO_NCP1117 | NCP1117STAT3G | LDO NCP1117 - 20V 1A adjustable LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |
| LDO_TLV1117 | TLV1117IDCYR, S1B | LDO TLV1117 - 15V 800mA adjustable LDO | ADJ, VIN, VOUT | GND | 0 | yes |  |

## Chinmay_LIN (1)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| LIN_TJA1021 | TJA1021T/20/CM,118, 1N4148WS-E3-08, PESD1LIN,115 | LIN bus port with TJA1021: slave by default, master with two more parts, wake-up, regulator control and ESD protection. | LIN_BUS, LIN_INH, LIN_RXD, LIN_SLP_N, LIN_TXD, LIN_WAKE_N | GND, VBAT, VDD | 2 | yes |  |

## Chinmay_MEMORY (13)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| EEPROM_I2C_256Kb_24LC256 | 24LC256T-I/SN | 256Kb (32Kx8) I2C EEPROM, 400 kHz, 2.5-5.5 V, SOIC-8 24LC256T-I/SN I2C EEPROM block with decoupling, address straps, WP and bus pull-up provision. board ID / ca | A0, A1, A2, SCL, SDA, VDD, WP | GND | 5 | yes |  |
| EEPROM_I2C_2Kb_EUI48_24AA02E48 | 24AA02E48T-I/OT | 2Kb I2C EEPROM with pre-programmed EUI-48 MAC, SOT-23-5 24AA02E48T-I/OT I2C EEPROM block with decoupling, address straps, WP and bus pull-up provision. Ethernet | SCL, SDA, VDD | GND | 2 | yes |  |
| EEPROM_I2C_64Kb_M24C64 | M24C64-RMN6TP | 64Kb (8Kx8) I2C EEPROM, 1 MHz, 1.8-5.5 V, SO8N M24C64-RMN6TP I2C EEPROM block with decoupling, address straps, WP and bus pull-up provision. parameter / event-l | E0, E1, E2, SCL, SDA, VDD, WP | GND | 5 | yes |  |
| EEPROM_SPI_256Kb_AT25256B | AT25256B-SSHL-T | 256Kb (32Kx8) SPI EEPROM, 20 MHz, 1.8-5.5 V, SOIC-8 AT25256B-SSHL-T block with decoupling, CS# pull-up, CLK series termination and IO termination provision. fas | CS#, EE_CLK, EE_MISO, EE_MOSI, HOLD#, MISO, MOSI, SCK, VDD, WP# | GND | 0 | yes |  |
| FRAM_SPI_2Mb_MB85RS2MTA | MB85RS2MTAPNF-G-BDERE1 | 2 Mbit (256K x 8) SPI FRAM: no write delay and more than 10^13 write cycles, SOIC-8, with decoupling, pull-ups and CLK series termination. | FRAM_CK, FRAM_CS_N, FRAM_HOLD_N, FRAM_MISO, FRAM_MOSI, FRAM_SCLK, FRAM_WP_N | GND, VDD | 0 | yes |  |
| PSRAM_QSPI_64Mb_APS6404L | APS6404L-3SQR-SN | 64 Mbit (8M x 8) QSPI PSRAM: extra RAM for a microcontroller on six pins, SOIC-8, with decoupling, CS pull-up and CLK series termination. | PSRAM_CK, PSRAM_CLK, PSRAM_CS_N, PSRAM_IO0, PSRAM_IO1, PSRAM_IO2, PSRAM_IO3 | GND, VDD | 0 | yes |  |
| SDRAM_256Mb_IS42S16160J | IS42S16160J-7TLI | 256 Mbit (16M x 16, 32 MB) SDRAM for a microcontroller or FPGA with an SDRAM port, TSOP-II-54 from three makers, with decoupling and CLK series termination. | SDR_A0, SDR_A1, SDR_A10, SDR_A11, SDR_A12, SDR_A2, SDR_A3, SDR_A4, SDR_A5, SDR_A6, SDR_A7, SDR_A8 +28 more | GND, VDD | 0 | yes |  |
| NAND_PAR_1Gb_W29N01HV | W29N01HVSINA | 1Gbit SLC NAND flash, x8 parallel (ONFI 1.0), 25 ns, 2.7-3.6 V, TSOP-48 12x20 W29N01HVSINA parallel NAND block: per-pin decoupling, RB# pull-up, WP# pull-down,  | ALE, CE#, CLE, IO0, IO1, IO2, IO3, IO4, IO5, IO6, IO7, NAND_ALE +17 more | GND | 0 | yes |  |
| NAND_SPI_1Gb_GD5F1GQ5UE | GD5F1GQ5UEYIGR | 1Gbit SLC SPI NAND flash, on-die ECC, 133 MHz, 2.7-3.6 V, WSON-8 8x6 GD5F1GQ5UEYIGR block with decoupling, CS# pull-up, CLK series termination and IO terminatio | CLK, CS#, IO0, IO1, IO2, IO3, NAND_CLK, NAND_IO0, NAND_IO1, NAND_IO2, NAND_IO3, VDD | GND | 0 | yes |  |
| NAND_SPI_1Gb_MX35LF1GE4AB | MX35LF1GE4AB-Z4I | 1Gbit SLC SPI NAND flash, on-die 4-bit ECC, 104 MHz, 2.7-3.6 V, WSON-8 8x6 MX35LF1GE4AB-Z4I block with decoupling, CS# pull-up, CLK series termination and IO te | CLK, CS#, IO0, IO1, IO2, IO3, NAND_CLK, NAND_IO0, NAND_IO1, NAND_IO2, NAND_IO3, VDD | GND | 0 | yes |  |
| NOR_QSPI_128Mb_IS25LP128F | IS25LP128F-JBLE | 128Mbit Quad SPI/DTR NOR flash, 133 MHz, 2.3-3.6 V, -40..105 C, SOIC-8 208 mil IS25LP128F-JBLE block with decoupling, CS# pull-up, CLK series termination and IO | CLK, CS#, IO0, IO1, IO2, IO3, NOR_CLK, NOR_IO0, NOR_IO1, NOR_IO2, NOR_IO3, VDD | GND | 0 | yes |  |
| NOR_QSPI_128Mb_MX25L12833F | MX25L12833FM2I-10G | 128Mbit Quad SPI NOR flash, 133 MHz, 2.7-3.6 V, 8-SOP 200 mil MX25L12833FM2I-10G block with decoupling, CS# pull-up, CLK series termination and IO termination p | CLK, CS#, IO0, IO1, IO2, IO3, NOR_CLK, NOR_IO0, NOR_IO1, NOR_IO2, NOR_IO3, VDD | GND | 0 | yes |  |
| NOR_QSPI_128Mb_W25Q128JVS | W25Q128JVSIQ | 128Mbit Quad SPI NOR flash, 133 MHz, 2.7-3.6 V, SOIC-8 208 mil W25Q128JVSIQ block with decoupling, CS# pull-up, CLK series termination and IO termination provis | CLK, CS#, IO0, IO1, IO2, IO3, NOR_CLK, NOR_IO0, NOR_IO1, NOR_IO2, NOR_IO3, VDD | GND | 0 | yes |  |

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

## Chinmay_MOTION (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| BLDC_DRV8313 | DRV8313PWPR | Three half bridges for a brushless motor, gimbal motor or solenoids, 8 to 60 V, 2.5 A peak, with current sense and overcurrent flag. | BL_CPH, BL_CPL, BL_EN1, BL_EN2, BL_EN3, BL_FAULT_N, BL_ILIM, BL_IN1, BL_IN2, BL_IN3, BL_ISENSE, BL_OC_N +7 more | GND, VDD, VM | 0 | yes |  |
| ENC_AS5600 | AS5600-ASOM | Magnetic angle sensor, 12 bit over one turn, I2C and analog or PWM output, for motor shafts and knobs. | ENC_DIR, ENC_OUT, ENC_SCL, ENC_SDA | GND, VDD | 2 | yes |  |
| IMU_LSM6DSO | LSM6DSOTR | 6-axis motion sensor (accelerometer and gyroscope) on I2C or SPI, with two interrupt outputs. | IMU_CS, IMU_INT1, IMU_INT2, IMU_SCL, IMU_SDA, IMU_SDO | GND, VDD | 2 | yes |  |
| STEP_TMC2209 | TMC2209-LA-T | Silent stepper motor driver, 5 to 28 V, 1 A RMS per phase as set (up to 1.7 A), STEP and DIR inputs or UART control. | STEP_5VOUT, STEP_BRA, STEP_BRB, STEP_CPI, STEP_CPO, STEP_DIAG, STEP_DIR, STEP_EN_N, STEP_INDEX, STEP_MS1, STEP_MS2, STEP_OA1 +7 more | GND, VDD, VM | 0 | yes |  |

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

## Chinmay_PCIE_CLK (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| PCIE_CLK_9FGL0241 | 9FGL0241DKILF, ECS-250-8-36B2-CKM-TR | Renesas 9FGL0241D 2-output 3.3 V PCIe Gen 1-6 clock generator (CC, SRNS, SRIS), 24-VFQFPN. 25 MHz crystal, integrated LP-HCSL outputs, per-output OE# (CLKREQ#), | OE0_N, OE1_N, PWRGD_PD_N, REFCLK0_N, REFCLK0_P, REFCLK1_N, REFCLK1_P, SADR_REF, SMB_SCL, SMB_SDA, SS_EN, VDD33 +2 more | GND | 0 | yes |  |
| PCIE_CLK_9FGV0241 | 9FGV0241AKILF, ECS-250-8-36B2-CKM-TR | Renesas 9FGV0241 2-output 1.8 V PCIe Gen 1-4 clock generator, 24-VFQFPN. 25 MHz crystal, integrated Zo=100R LP-HCSL outputs (no termination parts), SMBus, per-o | OE0_N, OE1_N, PWRGD_PD_N, REFCLK0_N, REFCLK0_P, REFCLK1_N, REFCLK1_P, SADR_REF, SMB_SCL, SMB_SDA, SS_EN, VDD18 +2 more | GND | 0 | yes |  |
| PCIE_CLK_PI6C557-03B | PI6C557-03BLE, FL2500047 | Diodes PI6C557-03B PCIe 3.0 clock generator, 2 HCSL outputs (25/100/125/200 MHz), 3.3 V, TSSOP-16. 25 MHz crystal, IREF 475R, 33R series (RS) and 49.9R (RT) per | CLK0_N_DEV, CLK0_P_DEV, CLK1_N_DEV, CLK1_P_DEV, IREF, OE, REFCLK0_N, REFCLK0_P, REFCLK1_N, REFCLK1_P, S0, S1 +5 more | GND | 1 | yes |  |
| PCIE_CLK_Si52112-B5 | Si52112-B5-GM2, ABM8AIG-25.000MHZ-12-R40-2Z-T3 | Skyworks Si52112-B5 PCIe Gen 3 dual-output clock generator (Gen1/2/3, SRNS compliant), 3.3 V, TDFN-10 3x3. 25 MHz crystal or clock input, push-pull HCSL outputs | REFCLK0_N, REFCLK0_P, REFCLK1_N, REFCLK1_P, VDD33, XIN, XOUT | GND | 0 | yes |  |

## Chinmay_POWER (5)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| ISO_DCDC_1W | MEE1S0505SC | Isolated 1 W supply, 5 V in and 5 V 200 mA out, SIP-4 module from several makers, for isolated CAN, RS-485, ADC and gate drive. |  | GND, GND_ISO, VDD, VDD_ISO | 1 | yes |  |
| NEG_LMC7660 | LMC7660IMX/NOPB | Negative supply from a positive one: charge-pump inverter for up to 20 mA, SOIC-8 from several makers. | NEG_CAP_N, NEG_CAP_P, NEG_LV | GND, VNEG, VPOS | 1 | yes |  |
| POE_PD_TPS2378 | TPS2378DDAR, DF10S, SMAJ58A | Power over Ethernet input for a powered device, IEEE 802.3af and 802.3at up to 25.5 W: bridges, surge clamp, detection, class and inrush limit. | PD_A1, PD_A2, PD_B1, PD_B2, PD_CLS, PD_DEN, PD_EN, PD_T2P_N, PD_VSS | GND, VPOE | 0 | yes |  |
| PWR_INPUT_DC | IRFR5305TRPBF, SMBJ28CA, BZT52C12S-7-F | DC power input 6 to 24 V, 3 A: fuse, surge clamp, reverse polarity P-MOSFET, input filter and bulk capacitor. | DCIN_F, DCIN_G, DCIN_P, DCIN_RAW | GND, VIN | 0 | yes |  |
| VTT_TPS51200 | TPS51200DRCR | DDR termination supply: VTT that sinks and sources up to 3 A, and a buffered VREF, for DDR2, DDR3, DDR3L and DDR4. | VTT_EN, VTT_PGOOD, VTT_REFIN, VTT_REFOUT | GND, VDD, VDDQ, VTT | 0 | yes |  |

## Chinmay_PROC_CORE (6)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| PROC_DEBUG_TC2050 | TC2050-IDC-NL | Tag-Connect TC2050-IDC-NL debug port (SWD + JTAG, ARM Cortex 10-pin pinout), footprint only. Reused by all PROC_CORE MCU blocks. | NRST, SWCLK, SWDIO, SWO, TDI, VTREF | GND | 0 | yes |  |
| PROC_ESP32C5 | ESP32-C5-WROOM-1-N4 | Espressif ESP32-C5-WROOM-1-N4 module core: 3V3 decoupling, EN reset RC, BOOT/RESET buttons, USB Serial/JTAG fan-out (IO13/IO14) and Tag-Connect TC2050 JTAG port | 3V3, GPIO0, GPIO1, GPIO10, GPIO15, GPIO23, GPIO24, GPIO25, GPIO26, GPIO27, GPIO28, GPIO6 +12 more | GND | 0 | yes | PROC_DEBUG_TC2050 (module has its own 48 MHz crystal and flash) |
| PROC_RP2350 | SC1509(13), ABM8-272-T3, W25Q128JVSIQ | Raspberry Pi RP2350A MCU core following the Raspberry Pi "Hardware design with RP2350" minimal design: on-chip buck with 3.3 uH inductor, shared 12 MHz crystal  | 1V1, 3V3, BOOTSEL_SW, DBG_SWO, DBG_TDI, GPIO0, GPIO1, GPIO10, GPIO11, GPIO12, GPIO13, GPIO14 +45 more | GND | 2 | yes | XTAL_12MHz_ABM8272 (Rext 1k), NOR_QSPI_128Mb_W25Q128JVS, PROC_DEBUG_TC2050 |
| PROC_STM32C071 | STM32C071CBT6, ABM8-272-T3 | STMicroelectronics STM32C071CBT6 Cortex-M0+ MCU core: decoupling, NRST, shared 12 MHz HSE crystal (reused XTAL block), USB FS fan-out, Tag-Connect TC2050 SWD po | 3V3, DBG_TDI, NRST, OSC_IN, OSC_OUT, PA0, PA1, PA10, PA15, PA2, PA3, PA4 +36 more | GND | 1 | yes | XTAL_12MHz_ABM8272, PROC_DEBUG_TC2050 |
| PROC_STM32G0B1 | STM32G0B1CET6, ABM8-272-T3 | STMicroelectronics STM32G0B1CET6 Cortex-M0+ MCU core: decoupling, NRST, shared 12 MHz HSE crystal (reused XTAL block), USB FS fan-out, Tag-Connect TC2050 SWD po | 3V3, DBG_TDI, NRST, OSC_IN, OSC_OUT, PA0, PA1, PA10, PA15, PA2, PA3, PA4 +35 more | GND | 1 | yes | XTAL_12MHz_ABM8272, PROC_DEBUG_TC2050 |
| PROC_STM32H533 | STM32H533CET6, ABM8-272-T3 | STMicroelectronics STM32H533CET6 Cortex-M33 MCU core: decoupling, VCAP, NRST, BOOT0, shared 12 MHz HSE crystal (reused XTAL block), USB FS fan-out, Tag-Connect  | 3V3, BOOT0, NJTRST, NRST, OSC_IN, OSC_OUT, PA0, PA1, PA10, PA2, PA3, PA4 +27 more | GND | 1 | yes | XTAL_12MHz_ABM8272, PROC_DEBUG_TC2050 |

## Chinmay_RENEW (9)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| BAL_TL431_4S | TL431AIDR, BC807-40,215, LTST-C191KGKT | Passive balancer for four series Li-ion cells: TL431 and PNP shunt per cell, 4.135 V threshold, 90 mA, one LED per cell. No single-source IC. | CBAL_BAL1, CBAL_BAL2, CBAL_BAL3, CBAL_BAL4, CBAL_C1, CBAL_C2, CBAL_C3, CBAL_C4 | GND | 0 | yes |  |
| BOOST_FC_UC3843 | UC3843BD1013TR, SUD50P06-15L-E3, BSS138LT1G +11 more | Fuel cell boost, 14-cell PEM stack to 24 V 1 A: UC3843 current-mode boost with stack-voltage hold loop, starvation cut-off with P-FET disconnect, soft start, LM | FCB_COMP, FCB_CS, FCB_CT, FCB_EN, FCB_FB, FCB_GATE, FCB_OUT, FCB_SS, FCB_STK, FCB_SW, FCB_VCC, FCB_VIN +1 more | FC_IN, FC_OUT, GND | 0 | yes |  |
| CHG_TL494 | TL494IDR, SMBJ33CA, SUD50P06-15L-E3 +7 more | Solar charger for 12 V batteries, 36-cell panel, 3.5 A: TL494 P-FET buck with panel-voltage, battery-voltage and current loops, TL431 reference, LM358. No singl | TLC_CV_N, TLC_CV_P, TLC_DRV, TLC_DTC, TLC_FB, TLC_MPP_N, TLC_SW, TLC_TEMP, TLC_V5, TLC_VOP, TLC_VREF | CHG_OUT, GND, PGND, PV_IN | 0 | yes |  |
| GATEDRV_OPTO3120 | FOD3120SDV, TMV 1212D, BZT52C15S-7-F +2 more | Isolated gate driver for one IGBT or MOSFET: 3120 optocoupler, 1 W isolated SIP converter, +15 V / -9 V, gate RC and clamp. No single-source IC. | GDI_GATE, GDI_IN, GDI_LEDK, GDI_VCC, GDI_VEE | GD_12V, GD_E, GND | 0 | yes |  |
| IDEAL_PFET | SUD50P06-15L-E3, SMBJ33CA, 1N4148WS-7-F +2 more | Ideal diode from common parts: 60 V P-FET, PNP pair, two switching diodes. 5-28 V, 5 A, blocks reverse current and reversed input. No single-source IC. | IDLP_BASE, IDLP_GATE | GND, IDEAL_IN, IDEAL_OUT | 0 | yes |  |
| PIEZO_SSHI | BAV199,215, BC857B,215, BC817-40,215 +6 more | Piezo vibration harvester: self-powered P-SSHI switch, low-leakage bridge, 16 V clamped store and a 9 V on / 3.0 V off output switch. Discrete parts only. | PZH_A, PZH_B, PZH_BASE, PZH_ENVN, PZH_ENVP, PZH_FLIP, PZH_SWN, PZH_SWP | GND, PIEZO_OUT, PIEZO_STORE | 0 | yes |  |
| RECT3_DUMP | LM393DR, B560C-13-F, SMBJ33CA +6 more | Three-phase Schottky rectifier and dump-load controller for wind and pico hydro, 12 V (24 V by one resistor), 5 A, with a dump-failed alarm. LM393, TL431 and di | R3D_DRV, R3D_DUMP_SW, R3D_FAULT_N, R3D_GEN_A, R3D_GEN_B, R3D_GEN_C, R3D_REF, R3D_SENSE, R3D_SENSE_OV, R3D_VDD | GEN_DC, GND | 0 | yes |  |
| TEG_JFET | MMBFJ110, BAV99,215, MMSZ4690T1G +4 more | Thermoelectric harvester starting from tens of millivolts: JFET oscillator with 1:100 transformer, diode doubler, and an output switch on at about 3.6 V, off at | TEGH_AC, TEGH_DRAIN, TEGH_GATE, TEGH_HI, TEGH_LO, TEGH_SEC, TEGH_VHI | GND, TEG_IN, TEG_OUT, TEG_STORE | 1 | yes |  |
| TENG_LATCH | MMBTA42LT1G, BAV23S,215, MMBTA92LT1G +7 more | Triboelectric harvester front end (experimental): 250 V bridge, self-triggering 105 V transistor latch and inductor into a 5.6 V clamped store, output switch on | TENG_A, TENG_B, TENG_HI, TENG_HV, TENG_LO, TENG_NB, TENG_PB, TENG_SW, TENG_VHI | GND, TENG_OUT, TENG_STORE | 1 | yes |  |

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
| RS485_ADM3065E | ADM3065EBRZ, ESD762DBZR, ACT1210D-510-2P-TL00 | ADM3065EBRZ half-duplex 50 Mbit/s RS-485 transceiver with direction straps and reused EMC_RS485 bus front end. | A, A_X, B, B_X, RS485_DE, RS485_DI, RS485_RE_N, RS485_RO, VCC_485 | GND | 5 | yes | EMC_RS485 |
| RS485_THVD1450 | THVD1450DR, ESD762DBZR, ACT1210D-510-2P-TL00 | THVD1450DR half-duplex 50 Mbit/s RS-485 transceiver with direction straps and reused EMC_RS485 bus front end. | A, A_X, B, B_X, RS485_DE, RS485_DI, RS485_RE_N, RS485_RO, VCC_485 | GND | 5 | yes | EMC_RS485 |
| RS485_THVD1451 | THVD1451DR, ESD762DBZR, ACT1210D-510-2P-TL00 | THVD1451 full-duplex 50 Mbit/s RS-485/RS-422 transceiver with EMC_RS485 front ends on both pairs. | A, A_X, B, B_X, RS485_DI, RS485_RO, VCC_485, Y, Y_X, Z, Z_X | GND | 8 | yes | EMC_RS485 x2 |

## Chinmay_SENSOR (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| LOADCELL_NAU7802 | NAU7802SGI | Load cell input: 24-bit ADC with gain 128 and its own excitation supply on I2C, for scales and force sensors. | LC_DRDY, LC_EXC, LC_INN, LC_INP, LC_PGA_N, LC_PGA_P, LC_SCL, LC_SDA, LC_SN, LC_SP, LC_VBG | GND, VDD | 2 | yes |  |
| MUX_74HC4051 | 74HC4051D,653 | Eight analog or digital signals on one pin: 8-channel multiplexer, SOIC-16 from many makers. | MUX_A0, MUX_A1, MUX_A2, MUX_A3, MUX_A4, MUX_A5, MUX_A6, MUX_A7, MUX_COM, MUX_EN_N, MUX_S0, MUX_S1 +2 more | GND, VDD | 0 | yes |  |
| SENS_NTC_4CH | RT0603BRD0710KL | Four thermistor inputs for 10k NTC sensors with precision pull-ups and RC filters, for any ADC. | NTC_OUT1, NTC_OUT2, NTC_OUT3, NTC_OUT4, NTC_T1, NTC_T2, NTC_T3, NTC_T4 | GND, VDDA | 0 | yes |  |
| TOF_VL53L1X | VL53L1CXV0FY/1 | Laser distance sensor up to 4 m on I2C, with interrupt and shutdown. | TOF_INT_N, TOF_SCL, TOF_SDA, TOF_XSHUT | GND, VDD | 2 | yes |  |

## Chinmay_SOLAR (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| BMS_BQ76952 | BQ7695202PFBR, BAT46W-7-F, BSC040N10NS5ATMA1 +2 more | 16-cell battery monitor and protector, BQ7695202 (I2C, CRC), cell filters, 1 mOhm shunt, high-side 100 V charge and discharge FETs, 3.3 V output. Power-port net | BMS_ALERT, BMS_BAT, BMS_BREG, BMS_CD, BMS_CELL1, BMS_CELL10, BMS_CELL11, BMS_CELL12, BMS_CELL13, BMS_CELL14, BMS_CELL15, BMS_CELL2 +46 more | BMS_3V3, BMS_BATP, BMS_PACKN, BMS_PACKP, GND | 0 | yes |  |
| HARVEST_BQ25570 | BQ25570RGRR | Energy harvester, BQ25570 boost charger with MPPT and 3.3 V buck, single Li-ion cell 4.18 V, load gated by VBAT_OK. Power-port nets HARV_IN, HARV_BAT and HARV_3 | HARV_EN_N, HARV_LBOOST, HARV_LBUCK, HARV_OK_HYST, HARV_OK_PROG, HARV_VBAT_OK, HARV_VBAT_OV, HARV_VOC_SAMP, HARV_VOUT_EN, HARV_VOUT_SET, HARV_VRDIV, HARV_VREF_SAMP +1 more | GND, HARV_3V3, HARV_BAT, HARV_IN | 1 | yes |  |
| IDEAL_LM74700 | LM74700QDBVRQ1, DMT6007LFG-7, SMBJ33CA | Ideal diode / reverse polarity protection, LM74700-Q1 with 60 V N-FET, 5-28 V, 5 A, bidirectional input TVS. Power-port nets PV_IN and PV_OUT are global: rename | IDEAL_EN, IDEAL_GATE, IDEAL_VCAP | GND, PV_IN, PV_OUT | 0 | yes |  |
| MPPT_BQ24650 | BQ24650RVAR, PDS1040-13, SIS468DN-T1-GE3 +4 more | Solar MPPT battery charger, BQ24650 synchronous buck, 17.8 V MPP input, 3S Li-ion 12.6 V at 4 A, NTC, status LEDs. Reuses house FET SiS468DN and inductor XAL606 | MPPT_BTST, MPPT_CE_N, MPPT_HIDRV, MPPT_LODRV, MPPT_MPPSET, MPPT_REGN, MPPT_SRP, MPPT_STAT1, MPPT_STAT2, MPPT_SW, MPPT_TS, MPPT_VCC +3 more | GND, PV_IN, VBAT | 0 | yes |  |

## Chinmay_TIMER (28)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| TMF_ASTABLE | SI2302CDS-T1-GE3, BAT54CLT1G, LTST-C191KGKT +1 more | Two-MOSFET astable multivibrator, 1 kHz. | FA_OUT | GND, VDD | 0 | yes |  |
| TMF_DELAY | BSS138LT1G, AO3401A | MOSFET edge delay and debouncer, about 18 ms. | FD_IN, FD_OUT | GND, VDD | 0 | yes |  |
| TMF_LATCH | BSS138LT1G | MOSFET bistable, set and reset inputs, starts reset. | FL_Q, FL_Q_N, FL_RST, FL_SET | GND, VDD | 0 | yes |  |
| TMF_ONESHOT | SI2302CDS-T1-GE3, BSS138LT1G, LTST-C191KGKT | MOSFET one-shot, 1 ms, rising edge. | FO_OUT, FO_TRIG | GND, VDD | 0 | yes |  |
| TMF_PWM | SI2302CDS-T1-GE3, BAT54CLT1G, LTST-C191KGKT +1 more | MOSFET PWM generator, trimmer 14 % to 86 %, 10 kHz. | FP_OUT | GND, VDD | 0 | yes |  |
| TMF_VCO | SI2302CDS-T1-GE3, BAT54CLT1G, BSS138LT1G +1 more | MOSFET VCO, 2.5 V to 5 V control. | FV_CTRL, FV_OUT | GND, VDD | 0 | yes |  |
| TMF_WATCHDOG | BSS138LT1G, AO3401A | MOSFET watchdog, reset low after about 0.85 s without a pulse. | FW_KICK, FW_RST_N | GND, VDD | 0 | yes |  |
| TMO_ASTABLE | TLV9061IDBVR | Op-amp relaxation oscillator, 1 kHz, 50 % duty. | OA_OUT | GND, VDD | 0 | yes |  |
| TMO_DELAY | TLV9062IDR | Op-amp edge delay and debouncer, 20 ms on both edges. | OD_IN, OD_OUT, OD_OUT_N | GND, VDD | 0 | yes |  |
| TMO_LATCH | TLV9061IDBVR, 1N4148WS-E3-08 | Op-amp bistable, set and reset inputs, starts reset. | OL_Q, OL_RST, OL_SET | GND, VDD | 0 | yes |  |
| TMO_ONESHOT | TLV9061IDBVR, 1N4148WS-E3-08, BAV99,215 | Op-amp one-shot, 1 ms, rising edge. | OO_OUT, OO_TRIG | GND, VDD | 0 | yes |  |
| TMO_PWM | TLV9062IDR | Op-amp PWM generator, 10 kHz, control 0 V to VDD. | OP_CTRL, OP_OUT, OP_RAMP | GND, VDD | 0 | yes |  |
| TMO_VCO | TLV9062IDR, BSS138LT1G | Op-amp VCO, linear 1.5 kHz/V at 5 V, square and triangle outputs. | OV_CTRL, OV_OUT, OV_TRI | GND, VDD | 0 | yes |  |
| TMO_WATCHDOG | TLV9061IDBVR, BSS138LT1G | Op-amp watchdog, reset low after 1.1 s without a pulse. | OW_KICK, OW_RST_N | GND, VDD | 0 | yes |  |
| TMR_ASTABLE_555 | TLC555CDR | CMOS 555 astable, 1 kHz, 53 % duty. | AS_EN, AS_OUT | GND, VDD | 0 | yes |  |
| TMR_CLOCK_LTC6991 | LTC6991CS6#TRMPBF | Resistor-programmed low-frequency clock, 1 Hz fitted, 1 ms to 9.5 h. | LC_OUT, LC_RST | GND, VDD | 0 | yes |  |
| TMR_DELAY_LTC6994 | LTC6994CS6-2#TRMPBF | Edge delay and debouncer, both edges, 20 ms fitted. | DB_IN, DB_OUT | GND, VDD | 0 | yes |  |
| TMR_LONG_74HC4060 | 74HC4060D,653, 1N4148WS-E3-08 | Long timer: RC oscillator with 14-stage divider, single run. | LT_OSC, LT_Q10, LT_Q12, LT_Q13, LT_Q14, LT_Q4, LT_Q8, LT_RST | GND, VDD | 0 | yes |  |
| TMR_ONESHOT_555 | TLC555CDR, 1N4148WS-E3-08 | CMOS 555 one-shot, 10 ms, falling edge. | MS_OUT, MS_RST_N, MS_TRIG_N | GND, VDD | 0 | yes |  |
| TMR_ONESHOT_74HC4538 | CD74HC4538M96 | Dual one-shot 74HC4538: one ignores new triggers, one restarts. | DM_Q_A, DM_Q_B, DM_Q_N_A, DM_Q_N_B, DM_RST_N_A, DM_RST_N_B, DM_TRIG_A, DM_TRIG_B | GND, VDD | 0 | yes |  |
| TMR_ONESHOT_LTC6993 | LTC6993CS6-1#TRMPBF | Resistor-programmed one-shot, 1 ms pulse fitted, rising edge. | OS_OUT, OS_TRIG | GND, VDD | 0 | yes |  |
| TMR_POR_LTC6995 | LTC6995IS6-2#TRMPBF | Power-on reset and long start delay, 1 s fitted. | PR_OUT, PR_RST_N | GND, VDD | 0 | yes |  |
| TMR_PWM_LTC6992 | LTC6992CS6-1#TRMPBF | Voltage-controlled PWM generator, 25 kHz, 0-1 V control. | PW_MOD, PW_OUT | GND, VDD | 0 | yes |  |
| TMR_RTC_DS3231M | DS3231MZ+TRL | Real-time clock, 5 ppm, I2C, alarm output, battery backup. | RT_32K, RT_INT_N, RT_RST_N, RT_SCL, RT_SDA, RT_VBAT | GND, VDD | 2 | yes |  |
| TMR_SEQ_74HC4017 | CD74HC4017M96, 1N4148WS-E3-08 | Ten-step sequencer, one-hot outputs, 74HC4017. | SQ_CARRY, SQ_CLK, SQ_HOLD, SQ_MOD, SQ_Q0, SQ_Q1, SQ_Q2, SQ_Q3, SQ_Q4, SQ_Q5, SQ_Q6, SQ_Q7 +3 more | GND, VDD | 0 | yes |  |
| TMR_VCO_LTC6990 | LTC6990CS6#TRMPBF | Voltage-controlled oscillator, 10-124 kHz for 0-2 V, falling slope. | VO_CTRL, VO_EN, VO_OUT | GND, VDD | 0 | yes |  |
| TMR_WAKE_TPL5110 | TPL5110DDCR, AO3401A | Nano-power wake-up timer with load switch, 1 min fitted. | WK_DONE, WK_MAN, WK_MODE, WK_VOUT | GND, VDD | 0 | yes |  |
| TMR_WATCHDOG_TPL5010 | TPL5010DDCR | Nano-power watchdog and wake timer, 10 s fitted. | WT_DONE, WT_MAN, WT_RST_N, WT_WAKE | GND, VDD | 0 | yes |  |

## Chinmay_UI (4)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| HAPTIC_DRV2605L | DRV2605LDGSR | Vibration motor driver with 123 built-in effects on I2C, for ERM and LRA motors. | HAP_EN, HAP_OUTN, HAP_OUTP, HAP_REG, HAP_SCL, HAP_SDA, HAP_TRIG | GND, VDD | 2 | yes |  |
| LED_AL8860 | AL8860MP-13, B360A-13-F | Constant-current driver for power LEDs, 5 to 36 V in, 0.67 A as set (up to 1 A), with analog or PWM dimming. | LED_A, LED_CT, LED_CTRL, LED_K, LED_SW | GND, VLED | 0 | yes |  |
| LED_PCA9685 | PCA9685PW,118 | 16 PWM outputs with 12-bit resolution on I2C, for LEDs, servos and MOSFET gates. | PWM_AD0, PWM_AD1, PWM_AD2, PWM_CH0, PWM_CH1, PWM_CH10, PWM_CH11, PWM_CH12, PWM_CH13, PWM_CH14, PWM_CH15, PWM_CH2 +26 more | GND, VDD | 5 | yes |  |
| MIC_ICS43434 | ICS-43434 | Digital microphone with I2S output, no codec needed, two on one bus for stereo. | MIC_LR, MIC_SCK, MIC_SD, MIC_WS | GND, VDD | 1 | yes |  |

## Chinmay_USB2UART (9)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| USB2UART_CH340C | CH340C, USBLC6-2SC6 | USB2UART CH340C | +3V3, CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS | GND | 0 | yes |  |
| USB2UART_CH340G | CH340G, USBLC6-2SC6, ECS-120-8-36-CKM-TR | USB2UART CH340G | +3V3, CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, XI, XO | GND | 0 | yes |  |
| USB2UART_CH343P | CH343P, USBLC6-2SC6 | USB2UART CH343P | CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | yes |  |
| USB2UART_CP2102N | CP2102N-A02-GQFN28R, USBLC6-2SC6 | USB2UART CP2102N | CTS_N, DTR_N, RST_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VBUS_SENSE, VIO_3V3 | GND | 0 | yes |  |
| USB2UART_CP2108 | CP2108-B03-GMR, USBLC6-2SC6 | USB2UART CP2108 | CTS0_N, CTS1_N, CTS2_N, CTS3_N, RST_N, RTS0_N, RTS1_N, RTS2_N, RTS3_N, RXD0, RXD1, RXD2 +10 more | GND | 0 | yes |  |
| USB2UART_FT230XS | FT230XS-R, USBLC6-2SC6 | USB2UART FT230XS | CTS_N, FT_DM, FT_DP, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | yes |  |
| USB2UART_FT231XS | FT231XS-R, USBLC6-2SC6 | USB2UART FT231XS | CTS_N, DTR_N, FT_DM, FT_DP, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | yes |  |
| USB2UART_FT232RNL | FT232RNL-REEL, USBLC6-2SC6 | USB2UART FT232RNL | CTS_N, DTR_N, RTS_N, RXD, TXD, USB_DM, USB_DP, VBUS, VIO_3V3 | GND | 0 | yes |  |
| USB2UART_MCP2221A | MCP2221AT-I/ST, USBLC6-2SC6 | USB2UART MCP2221A | RST_N, RXD, SCL, SDA, TXD, USB_DM, USB_DP, VBUS | +3V3, GND | 0 | yes |  |

## Chinmay_USB_PHY (1)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| USB_PHY_USB3300 | USB3300-EZK, ECS-2520MV-240-BN-TR, ACM2012-900-2P-T002 +2 more | Microchip USB3300 ULPI USB 2.0 Hi-Speed PHY with internal regulators, reused 24 MHz XO block and reused EMC_USB2_HS front end (CMC provision, ESD, VBUS TVS). | 3V3, ULPI_CLK, ULPI_D0, ULPI_D1, ULPI_D2, ULPI_D3, ULPI_D4, ULPI_D5, ULPI_D6, ULPI_D7, ULPI_DIR, ULPI_NXT +15 more | GND | 1 | yes | XO_24MHz_ECS2520MV, EMC_USB2_HS |

## Chinmay_WD_RST (17)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| WD_RST_ADM8613 | ADM8613Y232ACBZ-R7, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST ADM8613 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MAX16056 | MAX16056ATA31+T, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MAX16056 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MAX6369 | MAX6369KA+T, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MAX6369 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MCP1316 | MCP1316T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1316 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MCP1316M | MCP1316MT-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1316M | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MCP1318 | MCP1318T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1318 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MCP1320 | MCP1320T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1320 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_MCP1321 | MCP1321T-29LE/OT, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST MCP1321 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_STM6822 | STM6822TWY6F, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST STM6822 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_STM6823 | STM6823TWY6F, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST STM6823 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_STM6824 | STM6824TWY6F, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST STM6824 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_TPS35 | TPS35CA40KAGDDFR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS35 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_TPS3823 | TPS3823-33DBVR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3823 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_TPS3824 | TPS3824-33DBVR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3824 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_TPS3828 | TPS3828-33DBVR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3828 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_TPS3850 | TPS3850G33DRCR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3850 | PROG, WDI, nRST, ~{RST_SUP} | +3V3, GND | 0 | yes |  |
| WD_RST_TPS3851 | TPS3851G33SDRBR, SN74LVC1G32DBVR, SN74LVC1G07DBVR +1 more | WD and RST TPS3851 | PROG, WDI, nRST, ~{MR}, ~{RST_SUP} | +3V3, GND | 0 | yes |  |

## Chinmay_XTAL (25)

| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |
|---|---|---|---|---|---|---|---|
| XO_100MHz_ECS2520MV | ECS-2520MV-1000-BN-TR | 100 MHz HCMOS oscillator ECS ECS-2520MV-1000-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. PCIe ref (non-SSC) / FPGA. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_125MHz_ECS2520MV | ECS-2520MV-1250-BN-TR | 125 MHz HCMOS oscillator ECS ECS-2520MV-1250-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. GbE / SERDES / FPGA. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_12MHz_ECS2520MV | ECS-2520MV-120-BN-TR | 12 MHz HCMOS oscillator ECS ECS-2520MV-120-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. USB PHY ref, MCU clock. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_24MHz_ECS2520MV | ECS-2520MV-240-BN-TR | 24 MHz HCMOS oscillator ECS ECS-2520MV-240-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. USB hubs / SoC ref. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_25MHz_ECS2520MV | ECS-2520MV-250-BN-TR | 25 MHz HCMOS oscillator ECS ECS-2520MV-250-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. Ethernet PHY / switch ref. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_26MHz_ECS2520MV | ECS-2520MV-260-BN-TR | 26 MHz HCMOS oscillator ECS ECS-2520MV-260-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. RF / GNSS ref. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_33p3333MHz_ECS2520MV | ECS-2520MV-333.3-BN-TR | 33.3333 MHz HCMOS oscillator ECS ECS-2520MV-333.3-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. PCI / FPGA / legacy bus. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_48MHz_ECS2520MV | ECS-2520MV-480-BN-TR | 48 MHz HCMOS oscillator ECS ECS-2520MV-480-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. USB 48 MHz ref. | CLK, OE, VDD | GND | 0 | yes |  |
| XO_50MHz_ECS2520MV | ECS-2520MV-500-BN-TR | 50 MHz HCMOS oscillator ECS ECS-2520MV-500-BN-TR with 100 nF decoupling, 10k OE pull-up and 27R series termination. RMII 50 MHz ref, FPGA. | CLK, OE, VDD | GND | 0 | yes |  |
| XTAL_12MHz_ABM8272 | ABM8-272-T3 | 12 MHz crystal (ECS ABM8-272-T3) Pierce network: 15 pF C0G load caps, 0R Rext, 1M Rf (DNP). STM32 HSE, RP2350 (Raspberry Pi reference crystal), 12 MHz USB-boot. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_12MHz_ECX2236 | ECS-120-8-36-CKM-TR | 12 MHz crystal (ECS ECS-120-8-36-CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). USB FS/HS PHYs, CH340G, NXP, RP2040. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_16MHz_ECX2236 | ECS-160-8-36CKM-TR | 16 MHz crystal (ECS ECS-160-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). AVR, STM32, nRF, CAN FD. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_19p2MHz_ECX2236 | ECS-192-8-36CKM-TR | 19.2 MHz crystal (ECS ECS-192-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Cellular / Qualcomm, i.MX ref. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_20MHz_ECX2236 | ECS-200-8-36CKM-TR | 20 MHz crystal (ECS ECS-200-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). MCUs, Sub-GHz radios. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_24MHz_ECX2236B2 | ECS-240-8-36B2-CKM-TR | 24 MHz crystal (ECS ECS-240-8-36B2-CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). USB hubs, i.MX, cameras, SoCs. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_24p576MHz_ECX2236B2 | ECS-245.7-10-36B2-CTM-TR | 24.576 MHz crystal (ECS ECS-245.7-10-36B2-CTM-TR) Pierce network: 15 pF C0G load caps, 0R Rext, 1M Rf (DNP). Audio (48 kHz family), I2S/TDM. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_25MHz_ECX2236 | ECS-250-8-36CKM-TR | 25 MHz crystal (ECS ECS-250-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Ethernet PHYs / switches. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_26MHz_ECX2236 | ECS-260-8-36CKM-TR | 26 MHz crystal (ECS ECS-260-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Wi-Fi / BT, GNSS, ESP32-C2. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_27MHz_ECX2236 | ECS-270-8-36CKM-TR | 27 MHz crystal (ECS ECS-270-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Video (BT.656), display bridges. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_32MHz_ECX2236 | ECS-320-8-36CKM-TR | 32 MHz crystal (ECS ECS-320-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). nRF52/53/54, BLE radios, STM32WB. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_32p768kHz_ECX31B | ECS-.327-7-34B-TR | 32.768 kHz crystal (ECS ECS-.327-7-34B-TR) Pierce network: 10 pF C0G load caps, 0R Rext, 1M Rf (DNP). RTC / LSE, low-power timers. | XIN, XOUT | GND | 0 | yes |  |
| XTAL_38p4MHz_ECX2236B2 | ECS-384-8-36B2-CTN-TR | 38.4 MHz crystal (ECS ECS-384-8-36B2-CTN-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). Cellular / Wi-Fi 6 / LTE modems. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_40MHz_ECX2236 | ECS-400-8-36CKM-TR | 40 MHz crystal (ECS ECS-400-8-36CKM-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). ESP32, WLAN, RF transceivers. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_48MHz_ECX2236B | ECS-480-10-36B-CKM-TR | 48 MHz crystal (ECS ECS-480-10-36B-CKM-TR) Pierce network: 15 pF C0G load caps, 0R Rext, 1M Rf (DNP). USB (crystal-based 48 MHz), FPGA. | XIN, XOUT | GND | 1 | yes |  |
| XTAL_8MHz_ECX33Q | ECS-80-8-33Q-JES-TR | 8 MHz crystal (ECS ECS-80-8-33Q-JES-TR) Pierce network: 12 pF C0G load caps, 0R Rext, 1M Rf (DNP). STM32 HSE, CAN, AVR. | XIN, XOUT | GND | 1 | yes |  |
