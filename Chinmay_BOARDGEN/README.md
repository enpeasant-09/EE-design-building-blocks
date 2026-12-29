# Board generator

Fill in a requirements form, get a KiCad 10 schematic made from the design blocks in this repository.
Fixed rules make the board: no language model, no network, no random choices. The same form and the same library always
give the same board. When the board is finished, the tool asks Claude for savings and writes them on an extra sheet.

## Start

Double-click `start.bat`. It uses the Python that comes with KiCad 10, so there is nothing to install.
The form opens in your browser and projects are saved in `Documents\boardgen`.

From a terminal in this folder:

    python -m boardgen serve                                   the form
    python -m boardgen generate examples/bus-expansion.json -o C:\boards --erc
    python -m boardgen check my-board.json                     test a form, write nothing
    python -m boardgen blocks                                  blocks the tool can place, and catalogue problems
    python -m boardgen --lib FOLDER ...                        use another block library folder

## What it does

1. **Parse** (`form.py`): every field is checked. All problems are listed at once and nothing is guessed.
2. **Choose blocks** (`planner.py`): blocks that miss a requirement drop out. The cheapest valid set wins, where the cost
   is the block's rank in the catalogue plus 0.05 for each part, and 2 for each supply that the set adds to the board. The
   report says why each other block was not used, and when a whole supply is there for one block only.
3. **Assign processor pins** (`pins.py`): each processor is tried with the real alternate functions of its pins.
   Every PWM signal gets its own timer channel.
4. **Build the power tree** (`power.py`): every way to feed each rail from the input or another rail is compared by
   losses, junction temperature and part count.
5. **Write** (`writer.py`): one sheet for each block, a connector sheet and a root sheet. Output voltages are set from the
   table printed on the regulator block. Each I2C bus gets one set of pull-ups. Half-duplex
   RS-485 gets its receiver pull-up, and a USB board with its own supply gets a VBUS detect pin when one is free.
6. **Check** (`verify.py`): the files are read back and every connection is compared with the plan. This also finds shorts,
   supplies without a source and changes inside a block.

Each project has the KiCad files, `report.html`, `bom.csv`, `plan.json` and the form as `requirements.json`.
Files that you edited are never overwritten, unless you ask for it. Then a backup is kept.

## Limits

- The block currents in `catalog/*.json` are budget estimates, not measurements. Check them before you trust a tight supply.
- Availability and price are not part of the choice. Use the `avoid` and `prefer` lists.
- Blocks are chosen before the power tree. If no regulator fits the result, change the form or avoid the block named in the message.
- The tool makes a schematic, not a layout. Each block is a KiCad group with its library link, meant for applying
  existing block layouts in the PCB editor.
- Connectors are generic headers and screw terminals. Changed inductors have the value but no part number.
- Read the to-do list in the report before layout. The result still needs a design review.

ERC notes: some library blocks leave optional inputs open (W5500 `PMODE`, GNSS `EXTINT`) or join
two power outputs of one part (STM32H533 `VCAP`), which KiCad lists as errors on the block itself too. The tool shows them apart from real errors. MISO pins that a symbol calls "output" become "tri-state"
on the sheet, because they float when the chip select is high. The rule for labels with one pin is off, because it
would list every unused processor pin.

## Add a block

Any block can be placed by name in the form under "Place any other block":

    {"block": "FPGA_ICE40UP5K", "name": "FPGA", "load_ma": {"+3V3": 60},
     "connect": {"+3V3": "+3V3", "FPGA_CRESET_N": "MCU:gpio"}}

`load_ma` puts its current in the power budget. A net name of `MCU:gpio`, `MCU:int`, `MCU:pwm` or `MCU:adc` takes any free
processor pin of that kind. The tool does not check other needs of such a block, such as straps. To let the tool choose a new block by itself,
put `<block>.boardgen.json` next to its `.kicad_sch`:

    {"function": "eeprom", "rank": 2, "params": {"kbit": 256},
     "supply": {"VDD": {"min": 1.8, "max": 5.5, "nom": 3.3, "ma": 5}},
     "host": {"i2c": {"scl": "SCL", "sda": "SDA", "addr": [80]}}}

The functions and their parameters are in `boardgen/catalog/functions.json`, and the other files there show every kind of
entry. `python -m boardgen blocks` reports names that do not match the block.

## Possible optimizations

Each project has a text-only sheet with ways to shorten the BOM or lower the cost of this board. It changes nothing: the parts,
nets and library blocks stay as they are, and you decide.

- The tool calls Claude through Claude Code on your computer, with the account that is signed in there. If Claude Code is
  missing, it uses the `anthropic` Python package when that is installed (`pip install anthropic`, then `ant auth login` or
  `ANTHROPIC_API_KEY`, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart). The tool never stores a key.
- It sends the BOM, supplies, block names and requirements. The project name, title and company are not sent.
- A proposal is dropped if it names a part that is not on the board or a block that does not meet the requirements, touches
  protection, feedback or timing parts, or gives a price. The engineering in it is not checked.
- The answer is saved in `optimizations.json`. The same board uses it again, so it costs nothing and gives the same files.
  `--ask-again` asks for a new one, and `--no-claude` never asks. Without an answer the sheet shows what fixed rules find.

## Tests

    python -m unittest discover -s tests

Tests that need a block which is not in the library are skipped.
