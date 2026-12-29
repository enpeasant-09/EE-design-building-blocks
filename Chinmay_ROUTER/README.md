# Staged router

Routes a KiCad board in five stages and checks voltage drop, heat, impedance, crosstalk and return paths while it does so. You can stop after any stage, work by hand and carry on. What you routed stays exactly as it is, is routed around, and gets the same checks.

| Stage | Order inside the stage | What it looks after |
| --- | --- | --- |
| 1 Power | current, highest first | track width, vias and second tracks until voltage drop and temperature are within the limits |
| 2 High speed, multi lane | fastest edge first | impedance, coupled pairs, equal length in a pair and between lanes, ground vias at layer changes |
| 3 High speed, differential | fastest edge first | the same, without lanes |
| 4 Differential | fastest edge first | impedance, coupled pairs |
| 5 Single ended | fastest edge first | impedance for fast nets, distance to noisy nets for quiet nets |

The stage, impedance, edge speed and current of a net come from its net class: see [docs/net-classes.md](docs/net-classes.md).

## Use it in KiCad 10

1. In KiCad open the Plugin and Content Manager, choose *Install from File* and pick `dist/staged-router-kicad.zip`.
2. Open a board in the PCB editor and press the *Staged router* button in the toolbar. A page opens in the browser.
3. Route a stage, look at it, change what you like, route the next one. *Send to KiCad* puts the tracks on the open board. One Undo in KiCad takes them back.

Tracks that were on the board before count as yours. The add-on remembers which ones it made, so a second start does not mix them up.

Very dense boards can take long. `node route.mjs board.kicad_pcb --minutes 15` stops in time and keeps what is routed; the rest stays open for you. The board is also saved after every stage. In the page and the add-on, Stop does the same.

Known limit: on a board with teardrops KiCad reports an incomplete undo, because it rebuilds the teardrops itself. Save before you send.

## Use it without KiCad

Open `dist/autorouter.html` in a browser and drop a `.kicad_pcb` on it, with its `.kicad_pro` for the net classes. Nothing leaves the computer. Or from the command line (Node 20 or newer):

    node route.mjs board.kicad_pcb --stage 3        stop after stage 3
    node route.mjs board.kicad_pcb                  keep all tracks on the board and route the rest
    node route.mjs board.kicad_pcb --rip            start from an empty board

`node route.mjs --help` lists the rest: loads, heat of parts, rules, report as JSON.

Always run KiCad's design rule check on the result. The router works on a grid and does not read custom rules (`.kicad_dru`).

## Field solvers

The router uses small built-in solvers, because it asks them hundreds of times. A field solver then checks their results on the finished board: impedance of each track cross-section, voltage drop in the real copper, temperature. `simbench/bridge.py` does that with Elmer:

    python simbench/bridge.py case.json --path ElmerSolver

`case.json` comes from *Save case* on the page. To use it from the add-on, put `solver.json` in the add-on folder:

    {"solver": "elmer", "elmer": "C:/Program Files/Elmer/bin/ElmerSolver.exe"}

SimBench has a slot of its own, `{"solver": "simbench", "simbench": "<path>"}`. It is not connected yet: `run_simbench` in `bridge.py` is waiting for its confirmed command line.

## Files

`engine/` router and solvers, no dependencies. `web/` the page. `kicad/` the add-on. `simbench/` solver bridge. `test/` run with `npm test`. `npm run build` makes `dist/`.
