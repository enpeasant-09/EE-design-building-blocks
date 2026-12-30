"""Bring-up tests for the design blocks and for boards made from them."""
import os
import sys

FORMAT = 'blocktest/1'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

# The schematic reader is shared with the board generator.
_reader = os.path.join(REPO, 'Chinmay_BOARDGEN')
if _reader not in sys.path:
    sys.path.insert(0, _reader)
try:
    from boardgen import library, sexpr  # noqa: E402,F401
except ImportError as x:
    raise ImportError(f'blocktest needs the schematic reader in {_reader}: {x}') from x
