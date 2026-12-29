"""problems.py PROJECT_FOLDER BLOCK_LIBRARY OUT_FOLDER: writes the benchmark problems of one board (needs KiCad's Python)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import kicad_io, problem as pb
folder, lib, out = sys.argv[1:]; os.makedirs(out, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    b = pb.Board(kicad_io.read_project(folder, lib, tmp)); order = pb.fit_ring(b, os.path.join(tmp, 'p.txt'), repeat=True)[1]
for level in ('blocks', 'parts'):
    text, meta = b.problem(level, order); open(f'{out}/{b.name}.{level}.txt', 'w').write(text); json.dump(meta, open(f'{out}/{b.name}.{level}.json', 'w')); print(b.name, level, text.split('\n')[0])
