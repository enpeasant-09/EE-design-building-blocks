# Net classes for the autorouter

Every design block marks its nets with KiCad net class directives. The class name tells the autorouter when to route a net and how.
Each sheet also lists its classes in a text table.

## The name

`STAGE_INTERFACE_IMPEDANCE_RISETIME`, for example `HSML_PCIE4_85D_19ps`. Power classes are `PWR_KIND_CURRENT`, for example `PWR_RAIL_3A`.
`D` is differential ohms, `S` is single-ended ohms, `p` is the decimal point. A value that is not known is left out.

| Stage | Key | Nets |
|---|---|---|
| 1 | `PWR` | Ground (`PWR_GND`, a plane), switch nodes, gate drive, supplies |
| 2 | `HSML` | High speed with two or more lanes: PCIe x4, CSI, HDMI, DisplayPort, gigabit Ethernet |
| 3 | `HSDIFF` | High speed, one pair per direction: PCIe x1, USB 3, USB 2.0 high speed, PCIe clocks |
| 4 | `DIFF` | Other pairs: CAN, RS-485, 100 Mb/s Ethernet, USB full speed, analog and sense pairs |
| 5 | `SE` | Single ended: radio, RGMII, QSPI, crystals, SPI and so on |

Inside a stage the fastest edge comes first. That order is the `priority` of the class in KiCad (0 is first).
Nets without a class are slow single-ended signals and come last. `HSML`, `HSDIFF` and `SE` with an edge of 1 ns or faster get ground
stitching vias at a layer change.

A net that several blocks share has all their classes. The earliest stage and the fastest edge win. The currents of supplies add up.

## Where the numbers come from

`netclasses.json` lists every class with its values and its source. **Many rise times are estimates** (marked "est."), because data sheets
and standards often give no typical value. Supply currents are design currents of the block, not measurements.
Track width and gap are not in the class: they depend on the stack-up. The target impedance is in the KiCad tuning profile of the same name.

## Use in a project

Boards from the [board generator](../Chinmay_BOARDGEN) already have everything. Its supply rails get one class with the current of the power budget.

In a project that you draw yourself, the directives come with the blocks, but KiCad needs the definitions too. Until then ERC reports
`undefined_netclass`. Close the project and run

    python Chinmay_LIB/tools/netclasses.py project my_board.kicad_pro

Run it again after you add blocks. Your own settings in a class are kept. Or import `netclass_template/netclass_template.kicad_pro` once in
Schematic Setup, Import Settings from Another Project, Net Classes.

## New blocks

1. Add the nets to the rules in `tools/netclass_rules.py`. Most families need no new rule.
2. `python Chinmay_LIB/tools/netclass_rules.py show MY_BLOCK` prints the choice.
3. `python Chinmay_LIB/tools/netclass_rules.py tag MY_BLOCK` writes it. You can repeat it: old directives of this tool are replaced.
4. `python Chinmay_LIB/tools/netclasses.py registry` updates `netclasses.json` and the template.
