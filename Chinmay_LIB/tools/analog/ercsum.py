import json,glob,collections,sys
for f in sorted(glob.glob('erc/*.json')):
    d=json.load(open(f)); c=collections.Counter(); ex={}
    for s in d['sheets']:
        for v in s['violations']: c[v['type']]+=1; ex.setdefault(v['type'],[]).append(v['items'][0]['description'][:70])
    print(f[4:-5],dict(c),{k:v[:3] for k,v in ex.items() if k not in('power_pin_not_driven','lib_symbol_issues','isolated_pin_label','footprint_link_issues','label_dangling','pin_not_driven')})
