"""add missing GND vias to a finished layout: python3 fixgnd.py NAME ref:pad ..."""
import sys, json, pcbnew
from autolay import L2, OX, OY
n, *P = sys.argv[1:]; f = f'pcb/{n}.kicad_pcb'; s = json.load(open(f'pcb/{n}.json')); L = L2(f'net/{n}.xml', (0, 0, s['w'], s['h']))
L.b = pcbnew.LoadBoard(f); L.nets = {str(k): v for k, v in L.b.GetNetInfo().NetsByName().items()}; L.fp = {q.GetReference(): q for q in L.b.GetFootprints()}
L.keep += [(0, 0, s['w'], .45, 'all')]
L.gnd_vias([p.split(':') for p in P], w=.25, reach=4.0); L.fill(); pcbnew.SaveBoard(f, L.b)
