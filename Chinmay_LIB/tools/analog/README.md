# Generators for Chinmay_OPAMP and Chinmay_ADC

Run in this folder. Needs KiCad 10 with its libraries, its Python (`pcbnew`) and a C++ compiler.

1. `KISYM=<KiCad symbols folder> python3 opamp_blocks.py out twin` and the same for `adc_blocks.py`. `out` gets the blocks, `twin` the annotated copies for ERC and layout.
2. `./check.sh NAMES` writes netlists, ERC reports and PDFs. `python3 ercsum.py` sums them up. `python3 sim.py` simulates the op-amp blocks (needs libngspice).
3. `g++ -O2 -o placer placer.cpp`, then `CHINMAY_FP=../.. SEEDS=20 TOP=4 ./all.sh NAMES` places, routes and checks the boards. Settings per block are in `layout_cfg.py`.
