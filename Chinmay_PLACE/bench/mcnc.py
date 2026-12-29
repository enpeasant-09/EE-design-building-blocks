import re,sys
b,o=sys.argv[1:]; r=[]
for l in open(b):
    m=re.match(r'\s*\S+ hardrectilinear 4 (.*)',l)
    if m:
        p=re.findall(r'\((-?[\d.]+), *(-?[\d.]+)\)',m[1]); r.append((max(float(a) for a,_ in p),max(float(c) for _,c in p)))
print(b,len(r),sum(a*c for a,c in r)/1e6)
open(o,'w').write(f"1e9 1e9 {len(r)} 0 0 0\n"+''.join(f'{a} {c} 1\n' for a,c in r))
