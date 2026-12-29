import sys,re,xml.etree.ElementTree as ET,ng
from sim import val
RVK=[.5]
VT=[1.2]
LT={.8:.4,1.2:.7,1.5:1.0}
LIB='''
.model nf NMOS(vto=1.0 kp=18 rs=0.012 rd=0.01 cgso=0 lambda=0.01)
.model pf PMOS(vto=-0.9 kp=12 rs=0.02 rd=0.015 lambda=0.01)
.model ns NMOS(vto=1.8 kp=0.25 rs=1 rd=1)
.model bss NMOS(vto=1.2 kp=0.3 rs=1 rd=1)
.model p84 PMOS(vto=-1.6 kp=0.12 rs=1 rd=2)
.model led D(is=2e-18 n=2 rs=3 cjo=20p)
.model lvt NMOS(vto=0.75 kp=8 rs=.02 rd=.02)
.model pw NMOS(vto=1.6 kp=12 rs=0.02 rd=0.03)
.model np NPN(bf=200 is=7e-15 rb=10 cje=5p cjc=4p tf=3e-10 tr=2e-7)
.model pn PNP(bf=180 is=1.4e-15 rb=10 cje=8p cjc=6p tf=5e-10 tr=2e-7)
.model nb NPN(bf=300 is=5e-14 rb=2 cje=40p cjc=8p tf=1e-9 tr=1e-7)
.model pb PNP(bf=300 is=5e-14 rb=2 cje=40p cjc=12p tf=1e-9 tr=1e-7)
.model ds D(is=1e-6 n=1.05 rs=0.04 cjo=200p)
.model db D(is=2e-7 n=1.05 rs=2)
.subckt opa p n vp vn o params: gbw=1e7 ro=100
G1 0 x p n 1e-3
R1 x 0 1e8
C1 x 0 {1e-3/(6.2832*gbw)}
Dh x vp dc
Dl vn x dc
B1 y 0 V=min(max(v(x),v(vn)+0.01),v(vp)-0.01)
Ro y o {ro}
.ends

.model dsw D(is=2.5n n=1.9 rs=.6 cjo=1p tt=4n)
.model dc D(is=1e-12 n=0.1)
'''
F={'AO3400A':('nf',630,75),'AO3401A':('pf',645,55),'2N7002':('ns',40,5),'BSS138':('bss',30,5),'SI2302CDS':('lvt',340,50),'BSS84':('p84',30,8),'IRLR024N':('pw',480,60)}
B={'MMBT3904':'np','MMBT3906':'pn','BC817-40':'nb','BC807-40':'pb'}
def net(n):
    r=ET.parse(f'net/{n}.xml').getroot(); N={}
    for t in r.find('nets'):
        nm=t.get('name'); nm='0' if nm=='GND' else re.sub(r'\W','_',nm.split('/')[-1].replace('-+)','-inp)').replace('--)','-inn)')).lower()
        for x in t: N[x.get('ref'),x.get('pin')]=nm
    o=[]
    for c in r.find('components'):
        f,v=c.get('ref'),c.findtext('value'); p=lambda k:N[f,str(k)]
        if f[0]=='R' and f[1]!='V': o.append(f'{f} {p(1)} {p(2)} {max(val(v),1e-3)}')
        elif f[0]=='C': o.append(f'{f} {p(1)} {p(2)} {val(v)}')
        elif v in F:
            m,ci,cr=F[v]; g,s,d=(p(1),p(3),p(2)) if v=='IRLR024N' else (p(1),p(2),p(3)); k='p' if m[0]=='p' and m!='pw' else 'n'
            o+=[f'M{f} {d} {g} {s} {s} {m} W=1 L=1',f'Ci{f} {g} {s} {ci-cr}p',f'Cr{f} {g} {d} {cr}p',f'Db{f} '+(f'{d} {s}' if k=='p' else f'{s} {d}')+' dbd']
        elif v in B: o.append(f'Q{f} {p(3)} {p(1)} {p(2)} {B[v]}')
        elif v=='SS34': o.append(f'{f} {p(2)} {p(1)} ds')
        elif v=='green': o.append(f'{f} {p(2)} {p(1)} led')
        elif v=='BAV99': o+=[f'{f}a {p(1)} {p(3)} dsw',f'{f}b {p(3)} {p(2)} dsw']
        elif v=='1N4148WS': o.append(f'{f} {p(2)} {p(1)} dsw')
        elif f[:2]=='RV': o+=[f'R{f}a {p(1)} {p(2)} {{100k*{RVK[0]}+50}}',f'R{f}b {p(2)} {p(3)} {{100k*(1-{RVK[0]})+50}}']
        elif v=='TLV9062': o+=[f'X{f}a {p(3)} {p(2)} {p(8)} {p(4)} {p(1)} opa',f'X{f}b {p(5)} {p(6)} {p(8)} {p(4)} {p(7)} opa']
        elif v=='BAT54C': o+=[f'{f}a {p(1)} {p(3)} db',f'{f}b {p(2)} {p(3)} db']
        elif v=='TLV9061': o.append(f'X{f} {p(3)} {p(4)} {p(5)} {p(2)} {p(1)} opa')
        else: raise Exception((f,v))
    return LIB.replace('bss NMOS(vto=1.2',f'bss NMOS(vto={VT[0]}').replace('lvt NMOS(vto=0.75',f'lvt NMOS(vto={LT.get(VT[0],.75)}')+'.model dbd D(is=1e-12 n=1 rs=0.02 tt=20n)\n'+'\n'.join(o)+'\n'
def go(t,n,src,an,meas):
    r=ng.run('* x\n'+net(n)+src+'\n'+an+'\n.end',meas); print(f'{t:34s}',{k:(v if k=='ERR' else float('%.4g'%float(v))) for k,v in r.items() if not k.startswith('No.') and 'Doing' not in k and 'meas' not in k})

import itertools
def pl(d,w,t=1,v='V'): return f'pulse(0 {{{v}}} {d} 100n 100n {w} {t})'
def per(o,V,n=5,out='T'): return [f'meas tran {out} trig v({o}) val={V/2} rise={n} targ v({o}) val={V/2} rise={n+1}',f'meas tran TH trig v({o}) val={V/2} rise={n} targ v({o}) val={V/2} fall={n+ (0)}',f'meas tran TH2 trig v({o}) val={V/2} rise={n} targ v({o}) val={V/2} fall={n+1}']
def S(V,vt,ramp='1u'): VT[0]=vt; return f'.param V={V}\nV1 vdd 0 pwl(0 0 {ramp} {V})\n'
C=[(3.3,1.2),(5,1.2),(3.3,.8),(3.3,1.5),(5,1.5)]
VC=(2.5,3,3.5,4,5)
w=sys.argv[1:]
def on(k): return not w or k in w
if on('ast'):
    for V in (3.3,5): go(f'TMO_ASTABLE {V}','TMO_ASTABLE',S(V,1.2)+'RL oa_out 0 1meg','.tran 2u 9m',per('oa_out',V))
    for V,vt in C: go(f'TMF_ASTABLE {V} vt{vt}','TMF_ASTABLE',S(V,vt),'.tran 1u 14m',per('fa_out',V))
    go('TMF_ASTABLE slow ramp','TMF_ASTABLE',S(3.3,1.2,'100m'),'.tran 10u 130m',['meas tran T trig v(fa_out) val=1.6 rise=1 td=110m targ v(fa_out) val=1.6 rise=2 td=110m'])
if on('vco'):
    for c in (.1,.5,1,2,3,5): go(f'TMO_VCO 5V ctrl {c}','TMO_VCO',S(5,1.2)+f'Vc ov_ctrl 0 {c}\nRL ov_out 0 1meg',f'.tran {2/c}u {6/c}m',per('ov_out',5,3))
    go(f'TMO_VCO 3.3V ctrl 1','TMO_VCO',S(3.3,1.2)+f'Vc ov_ctrl 0 1\nRL ov_out 0 1meg',f'.tran 2u 6m',per('ov_out',3.3,3))
    for c in VC: go(f'TMF_VCO 5V ctrl {c}','TMF_VCO',S(5,1.2)+f'Vc fv_ctrl 0 {c}','.tran 1u 8m',per('fv_out',5,3))
if on('pwm'):
    for c in (0,.33,1.65,2.97,3.3): go(f'TMO_PWM 3.3 ctrl {c}','TMO_PWM',S(3.3,1.2)+f'Vc op_ctrl 0 {c}\nRL op_out 0 1meg','.tran .1u 1.5m',per('op_out',3.3,4)+['meas tran avg avg v(op_out) from=.5m to=1.5m'])
    for k in (0,.25,.5,.75,1): RVK[0]=k; go(f'TMF_PWM 5 pot {k}','TMF_PWM',S(5,1.2),'.tran .2u 3m',per('fp_out',5,4)+['meas tran avg avg v(fp_out) from=1m to=3m'])
if on('shot'):
    TS='.tran .2u 14m 0 .2u'
    for V in (3.3,5):
        for tw in ('100u','5m'): go(f'TMO_ONESHOT {V} trig {tw}','TMO_ONESHOT',S(V,1.2)+'Vt oo_trig 0 '+pl('2m',tw,'8m')+'\nRL oo_out 0 1meg',TS,[f'meas tran T trig v(oo_out) val={V/2} rise=1 targ v(oo_out) val={V/2} fall=1',f'meas tran T2 trig v(oo_out) val={V/2} rise=2 targ v(oo_out) val={V/2} fall=2','meas tran pre max v(oo_out) from=.1m to=1.9m',f'meas tran d trig v(oo_trig) val={V/2} rise=1 targ v(oo_out) val={V/2} rise=1'])
    for V,vt in C:
        for tw in ('100u','5m'): go(f'TMF_ONESHOT {V} vt{vt} trig {tw}','TMF_ONESHOT',S(V,vt)+'Vt fo_trig 0 '+pl('2m',tw,'8m'),'.tran 1u 14m',[f'meas tran T trig v(fo_out) val={V/2} rise=1 td=1.9m targ v(fo_out) val={V/2} fall=1 td=2.0001m',f'meas tran T2 trig v(fo_out) val={V/2} rise=1 td=9m targ v(fo_out) val={V/2} fall=1 td=10.0001m','meas tran pre max v(fo_out) from=1.5m to=1.9m'])
if on('delay'):
    for V in (3.3,5): go(f'TMO_DELAY {V}','TMO_DELAY',S(V,1.2)+'Vi od_in 0 '+pl('50m','100m')+'\nRL od_out 0 1meg','.tran 20u 250m',[f'meas tran Tr trig v(od_in) val={V/2} rise=1 targ v(od_out) val={V/2} rise=1 td=40m',f'meas tran Tf trig v(od_in) val={V/2} fall=1 targ v(od_out) val={V/2} fall=1 td=40m'])
    for V,vt in C: go(f'TMF_DELAY {V} vt{vt}','TMF_DELAY',S(V,vt)+'Vi fd_in 0 '+pl('100m','150m'),'.tran 20u 400m',[f'meas tran Tr trig v(fd_in) val={V/2} rise=1 targ v(fd_out) val={V/2} rise=1 td=90m',f'meas tran Tf trig v(fd_in) val={V/2} fall=1 targ v(fd_out) val={V/2} fall=1 td=90m','meas tran lo find v(fd_out) at=90m','meas tran hi find v(fd_out) at=240m'])
if on('wd'):
    for V in (3.3,5): go(f'TMO_WATCHDOG {V}','TMO_WATCHDOG',S(V,1.2)+'Vk ow_kick 0 '+pl('100m','10m','500m')+'\nVe e 0 0\nRL ow_rst_n 0 1meg','.tran .1m .55',['meas tran mn min v(ow_rst_n) from=10m to=.55'])
    for V in (3.3,5): go(f'TMO_WATCHDOG {V} stop','TMO_WATCHDOG',S(V,1.2)+'Vk ow_kick 0 '+pl('100m','5','20')+'\nRL ow_rst_n 0 1meg','.tran .1m 3',[f'meas tran T trig v(ow_kick) val={V/2} rise=1 targ v(ow_rst_n) val={V/2} fall=1 td=110m','meas tran lo find v(ow_rst_n) at=2.9'])
    for V,vt in C: go(f'TMF_WATCHDOG {V} vt{vt} stop','TMF_WATCHDOG',S(V,vt)+'Vk fw_kick 0 '+pl('100m','5','20'),'.tran .1m 4',[f'meas tran T trig v(fw_kick) val={V/2} rise=1 targ v(fw_rst_n) val={V/2} fall=1 td=110m','meas tran lo find v(fw_rst_n) at=3.9','meas tran hi find v(fw_rst_n) at=.3','meas tran cap min v(net__q2_g_) from=.1 to=.2'])
if on('latch'):
    for n,p in (('TMO_LATCH','ol'),('TMF_LATCH','fl')):
        for V,vt in C[:2] if p=='ol' else C: go(f'{n} {V} vt{vt}',n,S(V,vt,'1m')+f'Vs {p}_set 0 '+pl('10m','.1m')+f'\nVr {p}_rst 0 '+pl('20m','.1m')+f'\nRL {p}_q 0 1meg','.tran 2u 30m',[f'meas tran q0 find v({p}_q) at=9m',f'meas tran q1 find v({p}_q) at=19m',f'meas tran q2 find v({p}_q) at=29m',f'meas tran ds trig v({p}_set) val={V/2} rise=1 targ v({p}_q) val={V/2} rise=1',f'meas tran dr trig v({p}_rst) val={V/2} rise=1 targ v({p}_q) val={V/2} fall=1'])
