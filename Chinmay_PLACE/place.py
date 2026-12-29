"""Places a generated project: python place.py PROJECT_FOLDER --lib BLOCK_LIBRARY -o BOARD.kicad_pcb   (needs KiCad 10's Python)"""
import argparse, json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import problem as pb

def compile_placer():
    """placer.exe comes with the tool. Elsewhere, or after a change to placer.cpp, it is compiled here."""
    src = os.path.join(HERE, 'placer.cpp'); there = os.path.exists(pb.PLACER)
    if there and (os.name == 'nt' or os.path.getmtime(pb.PLACER) >= os.path.getmtime(src)): return
    cc = next((c for c in ('g++', 'clang++') if shutil.which(c)), None)
    if cc: subprocess.run([cc, '-O3', '-std=c++17', '-o', pb.PLACER, src], check=True)
    elif not there: sys.exit(f'{pb.PLACER} is missing and there is no C++ compiler. Install g++, or put a compiled placer there.')

def main():
    a = argparse.ArgumentParser(description='Places a project of the board generator: floorplans its blocks and keeps the routing inside each block.')
    a.add_argument('project'); a.add_argument('-o', '--out', help='board file, default PROJECT/NAME.kicad_pcb')
    a.add_argument('--lib', default=os.path.dirname(HERE), help='folder with the block libraries, default the folder above this one')
    a.add_argument('--level', choices=['blocks', 'parts'], default='blocks', help='blocks: move whole blocks with their layouts (default). parts: place every part again')
    a.add_argument('--algorithm', default='hybrid'); a.add_argument('--seconds', type=float, default=10); a.add_argument('--seed', type=int, default=1)
    a.add_argument('--fill', type=float, help='share of the core area that is used, default 0.75 for blocks and 0.5 for parts')
    a.add_argument('--layers', type=int, choices=[2, 4], help='copper layers, default 4 when a block layout has 4 and 2 otherwise')
    a.add_argument('--no-holes', action='store_true', help='leave out the four M3 holes'); a.add_argument('--force', action='store_true', help='overwrite an existing board')
    o = a.parse_args(); compile_placer(); import kicad_io as kio
    with tempfile.TemporaryDirectory() as tmp:
        prj = kio.read_project(o.project, o.lib, tmp); out = os.path.abspath(o.out or os.path.join(o.project, prj['name'] + '.kicad_pcb'))
        if os.path.exists(out) and not o.force: sys.exit(f'{out} exists. Use --force to overwrite it.')
        if prj['missing'] and o.level == 'blocks': sys.exit('no usable layout for: ' + ', '.join(prj['missing']) + '. Use --level parts, or add the layouts to the library.')
        fill = o.fill or pb.FILL[o.level]; f = os.path.join(tmp, 'p.txt'); os.makedirs(os.path.dirname(out), exist_ok=True)
        while True:                                       # a board that does not fit gets 5% more room
            b = pb.Board(prj, corner=0 if o.no_holes else 7, fill={o.level: fill}, label=1.8)
            order = pb.fit_ring(b, f, sec=max(0.4, o.seconds / 10), repeat=True)[1]
            txt, meta = b.problem(o.level, order); open(f, 'w').write(txt); st, rows = pb.run(f, o.algorithm, o.seconds, o.seed, True)
            if st['legal']: break
            fill *= 0.95
            if fill < 0.2: sys.exit('no legal placement found')
    pos = b.expand(meta, rows); W, H, top, bottom = meta['W'], meta['H'], meta['depth']['top'], meta['H'] + meta['depth']['bottom']
    stamp = b.stamps(meta, rows, pos); c = 3.6
    holes = [] if o.no_holes else [(c, c - top), (W - c, c - top), (c, bottom - c), (W - c, bottom - c)]
    if o.layers == 2 and prj['layers'] > 2 and o.level == 'blocks': sys.exit('a block layout in this project needs 4 layers')
    layers = o.layers or prj['layers']; gap = kio.write_board(prj, o.project, out, W, top, bottom, pos, stamp, holes, layers)
    for s, k in prj['blocks'].items():
        if 'RJ45' in k: print(f'note: check that the jack of {s} is at the board edge', file=sys.stderr)
    print(json.dumps(dict(board=out, size_mm=[W, round(top + bottom, 1)], parts=len(pos), layers=layers, clearance_mm=gap, level=o.level, algorithm=o.algorithm, wire_mm=round(st['wire']), fill=round(fill, 2))))

if __name__ == '__main__': main()
