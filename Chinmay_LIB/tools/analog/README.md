# Generators for Chinmay_OPAMP, Chinmay_ADC, Chinmay_MOSFET and Chinmay_RF

Run in this folder. Needs KiCad 10 with its libraries, its Python (`pcbnew`) and a C++ compiler.

1. `KISYM=<KiCad symbols folder> python3 opamp_blocks.py out twin` and the same for `adc_blocks.py`. `out` gets the blocks, `twin` the annotated copies for ERC and layout.
2. `./check.sh NAMES` writes netlists, ERC reports and PDFs. `python3 ercsum.py` sums them up. `python3 sim.py` simulates the op-amp blocks (needs libngspice).
3. `g++ -O2 -o placer placer.cpp`, then `CHINMAY_FP=../.. SEEDS=20 TOP=4 ./all.sh NAMES` places, routes and checks the boards. Settings per block are in `layout_cfg.py`.

## MOSFET, RF and wireless blocks

- `fet_blocks.py`, `rf_blocks.py` and `wl_blocks.py` (wireless modules) work like `opamp_blocks.py`. The sheet notes are in `fet_notes.py`, `rf_notes.py` and `wl_notes.py`.
- `simfet.py` and `simrf.py` simulate the MOSFET and RF blocks. `rfcalc.py` calculates the 50 ohm lines and filters.
- MOSFET and wireless layouts: `./all.sh NAMES` as above. Wireless settings are in `wl_cfg.py`.
- RF circuit layouts: `CHINMAY_FP=../.. python3 rflay.py net pcb NAMES`.
- `RF_CELL_BG95` was made with `SEED0=1000 SEEDS=6 TOP=1 ITERS=2500000` and then finished with `fixr.py`, which adds three missing ground connections.
- `step_mod.py` and `step_saw.py` make the 3D models of the modules and the SAW filter (needs cadquery).

## Blocks to use together

Search `Chinmay_LIB/BLOCK_INDEX.md` before you draw a new circuit. Run `python3 Chinmay_LIB/tools/block_index.py` after every change to the blocks.

| Block | Needs | Existing block |
|---|---|---|
| ESP32-C3, ESP32-S3, ESP32-C6, nRF52840 | ESD protection when USB goes to a connector | `EMC_USB2_HS` |
| nRF52840 | optional 32.768 kHz crystal on P0.00 and P0.01 | `XTAL_32p768kHz_ECX31B` |
| 3.3 V wireless modules | 3.3 V supply | a `BUCK_*` block with a 3.3 V default, or an `LDO_*` block with the divider changed, because those default to 1.8 V |
| BG95 | 3.8 V supply with 2.7 A peaks | change the divider of `BUCK_RAA211450` or `BUCK_MAX17506` (5 A) |
| AFE_CHARGE, AFE_RECT, AFE_NOTCH | half-supply reference | `AFE_VMID` |
