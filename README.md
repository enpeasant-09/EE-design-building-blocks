# EE design building blocks

Chinmay's KiCad design-block library.

Bring-up tests for each block and for a whole board: see [Chinmay_TEST](Chinmay_TEST/README.md).

Find a block or check it against the library rules: `python Chinmay_LIB/tools/block.py find WORD ...` and `python Chinmay_LIB/tools/block.py check NAME ...`. `block.py links` fills empty procurement links, and `block_index.py` rewrites `Chinmay_LIB/BLOCK_INDEX.md`.
