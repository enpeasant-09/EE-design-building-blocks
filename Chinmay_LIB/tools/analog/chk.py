"""DRC on a copy with a temporary board outline: python3 chk.py <pcb dir> NAMES...   prints everything that is not a silk or dangling-stub note"""
import sys,os,json,subprocess,collections,pcbnew
from concurrent.futures import ThreadPoolExecutor
MM=pcbnew.FromMM; d=sys.argv[1]; os.makedirs('drc',exist_ok=True)
RULES='''(version 1)
(rule "JLC track" (constraint track_width (min 0.127mm)))
(rule "JLC clearance" (constraint clearance (min 0.127mm)))
(rule "JLC drill" (constraint hole_size (min 0.3mm)))
(rule "JLC hole to hole" (constraint hole_to_hole (min 0.5mm)))
(rule "JLC via" (condition "A.Type == 'Via'") (constraint via_diameter (min 0.5mm)))
(rule "JLC annular" (constraint annular_width (min 0.13mm)))
(rule "JLC edge" (constraint edge_clearance (min 0.3mm)))
(rule "JLC silk height" (layer "?.Silkscreen") (constraint text_height (min 0.8mm)))
(rule "JLC silk width" (layer "?.Silkscreen") (constraint text_thickness (min 0.15mm)))
'''
def prep(n):
    b=pcbnew.LoadBoard(f'{d}/{n}.kicad_pcb'); s=json.load(open(f'{d}/{n}.json')); r=pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(MM(.1))
    r.SetStart(pcbnew.VECTOR2I(MM(100-.35),MM(100-.35))); r.SetEnd(pcbnew.VECTOR2I(MM(100+s['w']+.35),MM(100+s['h']+.35))); b.Add(r); pcbnew.SaveBoard(f'drc/{n}.kicad_pcb',b); q=open(f'drc/{n}.kicad_pcb').read(); open(f'drc/{n}.kicad_pcb','w').write(q.replace('C:/Users/crmar/Documents/Chinmay_LIB/Chinmay_3D.3dshapes',os.path.abspath('../../Chinmay_3D.3dshapes'))); open(f'drc/{n}.kicad_dru','w').write(RULES)
def run(n):
    subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-all','-o',f'drc/{n}.json',f'drc/{n}.kicad_pcb'],capture_output=True)
    if '-r' in sys.argv:
        subprocess.run(['kicad-cli','pcb','render','--quality','basic','--side','top','-w','1400','-h','1000','--perspective','--zoom','0.82','--rotate',"'-35,0,20'",'-o',f'drc/{n}_3d.png',f'drc/{n}.kicad_pcb'],capture_output=True)
    j=json.load(open(f'drc/{n}.json')); c=collections.Counter(v['type'] for v in j['violations']); skip=('track_dangling','silk_overlap','silk_over_copper','silk_edge_clearance','lib_footprint_issues','lib_footprint_mismatch')
    o=[f'{n}: {dict(c)} unconnected {len(j["unconnected_items"])}']
    for v in j['violations']:
        if v['type'] not in skip: o.append('   '+v['type']+' | '+' || '.join(i['description'][:75] for i in v['items']))
    for v in j['unconnected_items']: o.append('   UNCONNECTED '+' || '.join(i['description'][:75] for i in v['items']))
    return '\n'.join(o)
N=[a for a in sys.argv[2:] if a[0]!='-']
for n in N: prep(n)
with ThreadPoolExecutor(4) as x:
    for o in x.map(run,N): print(o)
