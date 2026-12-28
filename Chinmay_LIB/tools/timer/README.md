# Timer block tools

- `timer_blocks.py` draws the 28 schematics, `timer_notes.py` holds the notes and block descriptions.
- `simtimer.py` simulates the op-amp and MOSFET blocks with ngspice and generic models.
- `timer_cfg.py` holds the layout settings.

They need the shared generator, router and DRC scripts of the analog blocks (`Chinmay_LIB/tools/analog`, pull request 14). Run them from a copy of that folder with these files added. For the layouts, import `timer_cfg` in `autolay.py` after `layout_cfg`, and add `VDD` to the supply nets (`VDDA`, `VDDD`) there to get 0.4 mm supply tracks.
