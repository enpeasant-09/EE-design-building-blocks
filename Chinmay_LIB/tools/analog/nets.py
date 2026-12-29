import sys,xml.etree.ElementTree as ET
for n in sys.argv[1:]:
    r=ET.parse(f'net/{n}.xml').getroot(); v={c.get('ref'):c.findtext('value') for c in r.find('components')}
    print('##',n,' '.join(f'{a}={b}' for a,b in v.items()))
    for t in r.find('nets'): print('  ',t.get('name'),':',' '.join(f"{x.get('ref')}.{x.get('pin')}" for x in t))
