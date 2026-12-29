# Placement

Turns a project of the board generator (`Chinmay_BOARDGEN`) into a placed KiCad 10 board. It moves whole design blocks, with
the parts and tracks of their existing layouts, using floorplanning algorithms from chip design. Fixed rules and search only:
no language model, no network. The same project, options and program file give the same placement.

## Start

Windows: drop a project folder on `place.bat`. It uses the Python that comes with KiCad 10 and the compiled `placer.exe`.
`placer.exe` was cross-compiled from `placer.cpp` and has not been run on Windows yet.

Elsewhere, with KiCad's Python and g++:

    python place.py PROJECT_FOLDER --lib BLOCK_LIBRARY_FOLDER -o board.kicad_pcb

The block library is the folder above this one by default. The project needs `plan.json`, which the generator writes.

| Option | Meaning |
| --- | --- |
| `--level parts` | place every part again and drop the block layouts, for a smaller board |
| `--seconds 10` | search effort |
| `--fill 0.75` | share of the core area that is used. A higher value gives a smaller board that is harder to route |
| `--algorithm NAME` | `hybrid` (default), `bstar`, `seqpair`, `slicing`, `coord`, `cluster`, `policy`, `genetic`, `mincut`, `quadratic`, `electro` |
| `--layers 4` | force the number of copper layers, 2 or 4 |
| `--no-holes` | leave out the four M3 holes |

## What it does

1. Reads the netlist with `kicad-cli`, and finds each block's layout in the library. A layout that does not match the
   schematic is refused.
2. Puts the connectors on the top and bottom edges, in the order that suits their nets. USB opens outwards.
3. Places the blocks. The cost is wire length plus a penalty for switching supplies and motor drivers close to analog and
   radio blocks. Supply nets count 0.3, crystals and fast buses (RGMII, ULPI, QSPI, USB, Ethernet pairs) 2, switch nodes 3, and ground 0 because it is a plane. In `parts` level each
   bypass capacitor is tied to one supply pin.
4. Writes the board: JLCPCB rules, block tracks, ground pour on the bottom, reference texts beside their parts and pin names at
   the connectors. When a block layout has 4 layers, so does the board: ground on the second, the most used supply on the third,
   with the block's own supply areas in it. Tracks of unused pins are left out.
5. Runs KiCad's check. If a block layout has a smaller gap than the net classes allow, their clearance is lowered to that gap, but
   not below the 0.127 mm JLCPCB can make. The output line shows the new value as `clearance_mm`.

It does not route between blocks. Add the top ground pour after routing.

## Algorithms

All are in `placer.cpp` and share the modules, the outline, the cost, the legaliser and the last local search.

Mean wiring cost above the best result any run found for the same board: 22 boards, 2 seeds, 5 seconds a run. Lower is better.

| Name | Method | Whole blocks | Single parts |
| --- | --- | --- | --- |
| `hybrid` | B*-tree and electrostatic starts, each with local search | +1.2% | +3.4% |
| `bstar` | B*-tree annealing | +1.3% | +24.3% |
| `seqpair` | sequence pair annealing | +1.7% | +15.4% |
| `policy` | placement policy tuned per board by the cross-entropy method | +3.4% | +7.5% |
| `quadratic` | quadratic wire length with spreading | +3.5% | +13.0% |
| `bench/milp.py` | mixed-integer program, a few blocks at a time | +3.6%, no result in 6 of 44 runs | not tried |
| `cluster` | cluster growth | +3.7% | +14.8% |
| `slicing` | slicing tree (Polish expression) annealing | +4.1% | +30.1% |
| `coord` | annealing on coordinates (TimberWolf style) | +4.5% | +9.1% |
| `genetic` | genetic algorithm on sequence pairs | +4.9% | +58.2% |
| `electro` | electrostatic spreading (ePlace style) | +5.1% | +3.6% |
| `mincut` | min-cut bisection (Fiduccia-Mattheyses) | +6.8% | +20.8% |

`hybrid` is the default. Its lead over `bstar` on blocks and over `electro` on parts is within the noise of the test.
With 1 second a run `seqpair` is best on blocks (+2.4%), and with 20 seconds `electro` is slightly ahead on parts (+2.6% against
+3.1%). Freerouting routed 54 of 80 of these placements on two layers. On parts, lower wiring cost also gave shorter tracks and
fewer vias. On blocks the algorithm made no clear difference, and every board was left with open connections.

## Limits

- Wire length is half the perimeter of the box around each net, not routed length.
- Parts go on the top side only, on a rectangular board.
- Heat and enclosure are not considered. A radio module with a built-in antenna is not moved to the board edge.

- At `parts` level some references are hidden for lack of room, and a few sit inside the outline of a larger part.
- An RJ45 jack inside a block is placed like any other block. Check that it ends up at the board edge.
- The comparison above was made before fast buses got the higher weight and before nets were measured from the end of a block's own
  track.

## Files

`problem.py` board to placement problem, `kicad_io.py` reads and writes KiCad files, `bench/` the comparison
(`problems.py`, `run.py`, `summary.py`, the integer program `milp.py`, and `mcnc.py` for the MCNC chip benchmarks).

    python -m unittest discover -s tests
    x86_64-w64-mingw32-g++-posix -O3 -std=c++17 -static -s -o placer.exe placer.cpp      rebuilds the Windows program
