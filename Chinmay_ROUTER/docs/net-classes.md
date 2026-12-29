# Net classes that the router reads

The name of a net class says how to route it: `STAGE_INTERFACE_IMPEDANCE_RISETIME`, or `PWR_KIND_CURRENT` for supplies. `p` is the decimal point.

| Class | Meaning |
| --- | --- |
| `PWR_GND` | ground: pour or plane |
| `PWR_RAIL_3A` | supply, 3 A |
| `PWR_SW_2p5A` | switch node, 2.5 A |
| `HSML_PCIE4_85D_15ps` | high speed lanes, 85 Ω differential, 15 ps edge |
| `HSDIFF_USB2HS_90D_500ps` | high speed pair, 90 Ω differential |
| `DIFF_RS485_120D_10ns` | slow pair, 120 Ω differential |
| `SE_QSPI_50S_1ns` | single ended, 50 Ω |

Assign the class to the net in the schematic with a net class directive label. `Chinmay_LIB/tools/netclasses.py` keeps the list of classes and writes them into a project.

- A tuning profile of the same name with a target impedance wins over the number in the name.
- A net with several classes takes the earliest stage and the fastest edge. Currents of supplies add up.
- Pairs are found by name: `_P/_N`, `+/-`, `DP/DM`, `H/L`, `A/B`, `Y/Z`. This only happens for nets of a differential class.
- A layer change of a high speed net, or of a single ended net with an edge of 1 ns or faster, gets a ground via next to it. Switch it off with *Ground via at each layer change of a fast net*.
- Nets without such a class are slow single ended signals and go last. Ground nets are recognised by name as well.
- Width and spacing of a normal KiCad class are respected as a minimum.
