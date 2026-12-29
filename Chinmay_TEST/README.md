# Bring-up tests for design blocks and boards

Every design block has a test file beside its schematic: `<BLOCK>.kicad_block/<BLOCK>.test.json`. It holds the impedance, voltage and functional tests for the real hardware. The tool here writes the same file for a whole board, with a sheet to fill in at the bench or print.

You need Python 3.9 or later. No packages and no KiCad are needed.

## Tests for a board

Drag the main `.kicad_sch` of the board onto `start.bat`, or run this in `Chinmay_TEST`:

```
python -m blocktest board path/to/board.kicad_sch
python -m blocktest board path/to/board.kicad_sch --supply VIN_RAW=11:12:13
```

This writes two files beside the schematic:

- `<board>.test.json`, the test file
- `<board>.test.html`, the sheet. Open it in a browser. It judges each reading, keeps the readings in the browser, saves them to a file, and compares them with a good board.

The tool finds the design blocks on the board, uses the part values that are really on the board, and calculates the rails, the pulled pins and the resistances to ground again. It copies the functional tests of each block with the net names of the board. Tests that only you can write, such as the main function of the board, are there as blank entries.

Read `open_points` and the `review` lines in the file first. They name changed parts, supplies outside the range of a block, and tests that were written at another voltage.

Run the command again after a change. Your own entries and `--supply` values stay. `--check` tells you if the file is out of date, and `python -m blocktest results tests.json results.json` judges saved results.

## Tests for a block

| Command | What it does |
| --- | --- |
| `make NAME` | Writes the file, or calculates it again after a schematic change |
| `make NAME --like OTHER` | Starts a new block from the file of a similar block |
| `check [NAME]` | Checks the format, the net names and if the file matches the schematic |
| `sheet NAME` | Writes the sheet of one block |
| `list` | Lists the blocks and their number of tests |

For a new block: run `make`, fill in `model` (supplies, regulators, levels), run `make` again, write the functional tests, then run `check`.

## The format

`blocktest/test.schema.json` defines it, and `check` enforces it. Each test has:

- `type`: `impedance`, `voltage` or `functional`
- `state`: `bare-board`, `unpowered`, `powered` or `running`, in the order you test
- `measure` and `steps`: what to read, where and how
- `limits` (min, nom, max, unit) or `expect` (a sentence to judge as pass or fail)
- `basis`: where the limit comes from
- `origin`: `auto` is calculated and is rewritten by the tool, `block` is copied to a board, `blank` is yours to fill in, `manual` is written by hand and is kept. **If you change a calculated or copied test, set its `origin` to `manual`.**
- `block_only`: the test needs the block on its own board, for example reverse polarity. It is not copied to a board.

Nets in a sub-sheet are named `SHEET/LABEL`, and unnamed nets `Net-(U1-FB)`.

## What the limits are worth

**Nothing here has been tried on hardware.** The limits come from the schematic values, the notes of the blocks and calculation. `basis` names the source of each one:

- Resistance limits to ground are wide, because the ICs on the net load the meter. The best limit is the reading of a good board. Use "Compare with a good board" in the sheet.
- Entries with the basis `rule-of-thumb` are normal bench practice, not a data sheet value.
- Entries with the basis `data-sheet` were not all looked up again for this file. Check the data sheet before you reject a board on one of them.
- The tool does not read component models. It cannot see currents into ICs, so nets that an IC drives have no calculated voltage.

## Tests of the tool

```
python -m unittest discover -s tests
```
