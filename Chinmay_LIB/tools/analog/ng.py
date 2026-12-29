import ctypes as c, sys
import glob
L=c.CDLL(glob.glob("/usr/lib/*/libngspice.so*")[0]); out=[]
CB=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p); ST=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
EX=c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
f=CB(lambda s,i,u:(out.append(s.decode(errors='replace')),0)[1]); g=ST(lambda s,i,u:0); h=EX(lambda *a:0)
L.ngSpice_Init(f,g,h,None,None,None,None)
def run(net,meas):
    out.clear()
    ls=[x.encode() for x in net.strip().split('\n')]+[None]
    L.ngSpice_Circ((c.c_char_p*len(ls))(*ls)); L.ngSpice_Command(b'run')
    for m in meas: L.ngSpice_Command(m.encode())
    r={}
    for o in out:
        t=o.replace('stdout','').replace('stderr','').strip()
        if '=' in t and not t.startswith('Note'):
            k,v=t.split('=',1); r[k.strip()]=v.strip().split()[0] if v.strip() else ''
        elif 'rror' in t or 'timestep' in t.lower(): r.setdefault('ERR',[]).append(t[:100])
    L.ngSpice_Command(b'remcirc'); return r
