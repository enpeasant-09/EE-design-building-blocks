# Generators for the gap-filling blocks

Families BUCK (two parts), POWER, LIN, MEMORY (three parts), MOTION, SENSOR and UI. Needs KiCad 10 with its libraries, its Python (`pcbnew`) and a C++ compiler.

1. `KISYM=<KiCad symbols folder> python3 gap_blocks.py <repo root> <twin folder> [NAMES]` writes the blocks, their `.json` files and the own symbols. The twin folder gets annotated copies for ERC and layout, and `pairs.json`. Copy that file to `gap_pairs.json`.
2. `python3 ../netclass_rules.py tag NAMES` puts the net classes back: step 1 writes the sheets without them.
3. In `../analog`: `g++ -O2 -o placer placer.cpp`, then `CHINMAY_FP=../.. SEEDS=8 TOP=2 RETRY=6 python3 autolay.py <netlists> <out> NAMES` under KiCad's Python. Settings per block are in `gap_cfg.py`. `RETRY` routes the nets that failed first in the next try.
4. `python3 models.py <stock footprints> <Chinmay_LIB>` makes the four 3D models that KiCad does not ship (needs cadquery).

`gap_lib.py` holds the drawing helpers. Each passive cell also records which IC pin it belongs to, and the placer uses that.
