import sys,re,xml.etree.ElementTree as ET,ng
from sim import val
LIB='''
.model nf NMOS(vto=1.0 kp=18 rs=0.012 rd=0.01 cgso=0 lambda=0.01)
.model pf PMOS(vto=-0.9 kp=12 rs=0.02 rd=0.015 lambda=0.01)
.model ns NMOS(vto=1.8 kp=0.25 rs=1 rd=1)
.model bss NMOS(vto=1.2 kp=0.3 rs=1 rd=1)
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
.model dc D(is=1e-12 n=0.1)
'''
F={'AO3400A':('nf',630,75),'AO3401A':('pf',645,55),'2N7002':('ns',40,5),'BSS138':('bss',30,5),'IRLR024N':('pw',480,60)}
B={'MMBT3904':'np','MMBT3906':'pn','BC817-40':'nb','BC807-40':'pb'}
def net(n):
    r=ET.parse(f'net/{n}.xml').getroot(); N={}
    for t in r.find('nets'):
        nm=t.get('name'); nm='0' if nm=='GND' else re.sub(r'\W','_',nm.split('/')[-1].replace('-+)','-inp)').replace('--)','-inn)')).lower()
        for x in t: N[x.get('ref'),x.get('pin')]=nm
    o=[]
    for c in r.find('components'):
        f,v=c.get('ref'),c.findtext('value'); p=lambda k:N[f,str(k)]
        if f[0]=='R': o.append(f'{f} {p(1)} {p(2)} {max(val(v),1e-3)}')
        elif f[0]=='C': o.append(f'{f} {p(1)} {p(2)} {val(v)}')
        elif v in F:
            m,ci,cr=F[v]; g,s,d=(p(1),p(3),p(2)) if v=='IRLR024N' else (p(1),p(2),p(3)); k='p' if m=='pf' else 'n'
            o+=[f'M{f} {d} {g} {s} {s} {m} W=1 L=1',f'Ci{f} {g} {s} {ci-cr}p',f'Cr{f} {g} {d} {cr}p',f'Db{f} '+(f'{d} {s}' if k=='p' else f'{s} {d}')+' dbd']
        elif v in B: o.append(f'Q{f} {p(3)} {p(1)} {p(2)} {B[v]}')
        elif v=='SS34': o.append(f'{f} {p(2)} {p(1)} ds')
        elif v=='BAT54C': o+=[f'{f}a {p(1)} {p(3)} db',f'{f}b {p(2)} {p(3)} db']
        elif v=='TLV9061': o.append(f'X{f} {p(3)} {p(4)} {p(5)} {p(2)} {p(1)} opa')
        else: raise Exception((f,v))
    return LIB+'.model dbd D(is=1e-12 n=1 rs=0.02 tt=20n)\n'+'\n'.join(o)+'\n'
def go(t,n,src,an,meas):
    r=ng.run('* x\n'+net(n)+src+'\n'+an+'\n.end',meas); print(f'{t:34s}',{k:(v if k=='ERR' else float('%.4g'%float(v))) for k,v in r.items() if not k.startswith('No.') and 'Doing' not in k and 'meas' not in k})
P='pulse(0 3.3 {d} 10n 10n {w} {t})'
def pl(d,w,t=1): return f'pulse(0 3.3 {d} 10n 10n {w} {t})'
T=[
('LS 1A inductive','FET_LS_SWITCH','V1 ls_vload 0 12\nL1 ls_vload x 1m\nRT9 x ls_out 12\nVi ls_in 0 '+pl('10u','1m'),'.tran 50n 1.5m',['meas tran von find v(ls_out) at=0.9m','meas tran vpk max v(ls_out)','meas tran ton trig v(ls_in) val=1.6 rise=1 targ v(ls_out) val=6 fall=1','meas tran toff trig v(ls_in) val=1.6 fall=1 targ v(ls_out) val=6 rise=1']),
('HS 12V 1A 100uF','FET_HS_SWITCH','V1 hs_vin 0 12\nRT9 hs_vout 0 12\nCT9 hs_vout 0 100u\nVi hs_en 0 '+pl('100u','20m'),'.tran 5u 40m',['meas tran von find v(hs_vout) at=19m','meas tran ipk min i(v1)','meas tran tr trig v(hs_vout) val=1.2 rise=1 targ v(hs_vout) val=10.8 rise=1','meas tran vend find v(hs_vout) at=39m','meas tran vgs find v(net__q2_g_) at=19m']),
('HS 5V 1A','FET_HS_SWITCH','V1 hs_vin 0 5\nRT9 hs_vout 0 5\nVi hs_en 0 3.3','.op',['print v(hs_vout)']),
('BD A->B 12V 1A','FET_BIDIR_SWITCH','V1 bd_a 0 12\nRT9 bd_b 0 12\nVi bd_en 0 3.3','.op',['print v(bd_b)','print v(net__q2_g_)']),
('BD off A 12','FET_BIDIR_SWITCH','V1 bd_a 0 12\nRT9 bd_b 0 12\nVi bd_en 0 0','.op',['print v(bd_b)']),
('BD off B 12','FET_BIDIR_SWITCH','V1 bd_b 0 12\nRT9 bd_a 0 12\nVi bd_en 0 0','.op',['print v(bd_a)']),
('MUX main lost 1A','FET_POWER_MUX','V1 m 0 pwl(0 5 1m 5 1.001m 0)\nS1 m pm_vmain c 0 sw\n.model sw SW(vt=.5 ron=.01 roff=1meg)\nVc c 0 pwl(0 1 1m 1 1.001m 0)\nV2 pm_vbat 0 4\nRT9 pm_vout 0 5','.tran 1u 3m',['meas tran v5 find v(pm_vout) at=0.9m','meas tran vmin min v(pm_vout) from=1m to=3m','meas tran vbat find v(pm_vout) at=2.9m','meas tran iback max i(v2) from=0.1m to=.9m']),
('EF start 1A 47uF','FET_EFUSE','V1 ef_vin 0 pwl(0 0 100u 12)\nRT9 ef_vout 0 12\nCT9 ef_vout 0 47u\nVi ef_en 0 '+pl('2m','1'),'.tran 5u 40m',['meas tran von find v(ef_vout) at=39m','meas tran ipk min i(v1) from=1m to=40m']),
('EF overload 6R','FET_EFUSE','V1 ef_vin 0 12\nRT9 ef_vout 0 15\nS1 ef_vout x c 0 sw\n.model sw SW(vt=.5 ron=.01 roff=1meg)\nRx x 0 6\nVc c 0 pulse(0 1 20m 1u 1u 2m 1)\nVi ef_en 0 '+pl('1m','1'),'.tran 5u 40m',['meas tran vb find v(ef_vout) at=19m','meas tran va find v(ef_vout) at=39m','meas tran ttrip when v(ef_vout)=1 fall=1']),
('EF short','FET_EFUSE','V1 ef_vin 0 12\nRT9 ef_vout 0 15\nS1 ef_vout x c 0 sw\n.model sw SW(vt=.5 ron=.01 roff=1meg)\nRx x 0 .05\nVc c 0 pulse(0 1 20m 1u 1u 2m 1)\nVi ef_en 0 '+pl('1m','1'),'.tran 1u 25m',['meas tran ipk min i(v1) from=19.9m to=21m','meas tran va find v(ef_vout) at=24m','meas tran ttrip when i(v1)=-1 rise=1 td=20.001m','meas tran t5 when i(v1)=-5 rise=1 td=20.0m']),
('EF trip level','FET_EFUSE','V1 ef_vin 0 12\nB9 ef_vout 0 I=min(1,max(v(ef_vout),0))*max(time-10m,0)*30\nVi ef_en 0 '+pl('1m','1'),'.tran 20u 110m',['meas tran itrip min i(v1) from=5m to=109m','meas tran t when v(ef_vout)=5 fall=1']),
('LATCH','FET_POWER_LATCH','V1 pl_vin 0 9\nRT9 pl_vout 0 18\nRb b 0 1\nS1 pl_btn b c 0 sw\n.model sw SW(vt=.5 ron=.1 roff=100meg)\nVc c 0 pulse(0 1 5m 1u 1u 10m 1)\nVi pl_hold 0 '+pl('10m','20m')+'\nRs pl_sense s 10k\nVs s 0 3.3','.tran 10u 40m',['meas tran v0 find v(pl_vout) at=4m','meas tran v1 find v(pl_vout) at=9m','meas tran v2 find v(pl_vout) at=25m','meas tran v3 find v(pl_vout) at=39m','meas tran s1 find v(pl_sense) at=9m','meas tran s2 find v(pl_sense) at=25m','meas tran ioff find i(v1) at=4m']),
('I2C 1.8-3.3 200p','FET_I2C_SHIFT','Va lv_va 0 1.8\nVb lv_vb 0 3.3\nCa lv_sda_a 0 100p\nCb lv_sda_b 0 100p\nM9 lv_sda_a g 0 0 bss W=1 L=1\nVg g 0 pulse(0 5 1u 10n 10n 2u 10u)','.tran 5n 8u',['meas tran lo find v(lv_sda_b) at=2.9u','meas tran hi find v(lv_sda_b) at=7.9u','meas tran tr trig v(lv_sda_b) val=0.99 rise=1 targ v(lv_sda_b) val=2.31 rise=1']),
('GD 12V 1n+2n','FET_GATE_DRIVER','V1 gd_vdrv 0 12\nCT9 gd_gate 0 2n\nVi gd_in 0 '+pl('1u','5u'),'.tran 5n 15u',['meas tran hi find v(gd_gate) at=5.9u','meas tran lo find v(gd_gate) at=14u','meas tran don trig v(gd_in) val=1.6 rise=1 targ v(gd_gate) val=6 rise=1','meas tran doff trig v(gd_in) val=1.6 fall=1 targ v(gd_gate) val=6 fall=1','meas tran tr trig v(gd_gate) val=1.2 rise=1 targ v(gd_gate) val=9.6 rise=1','meas tran idc avg i(v1) from=12u to=15u']),
('HB fwd 12V 1A','FET_HBRIDGE','V1 hb_vm 0 12\nRT9 hb_out_a hb_out_b 12\nVa hb_a_hi 0 3.3\nVb hb_a_lo 0 0\nVc hb_b_hi 0 0\nVd hb_b_lo 0 3.3','.op',['print v(hb_out_a)','print v(hb_out_b)']),
('HB hi-side timing','FET_HBRIDGE','V1 hb_vm 0 12\nRT9 hb_out_a 0 12\nRT8 hb_out_b 0 12\nVa hb_a_hi 0 '+pl('5u','20u')+'\nVb hb_a_lo 0 0\nVc hb_b_hi 0 0\nVd hb_b_lo 0 0','.tran 10n 60u',['meas tran don trig v(hb_a_hi) val=1.6 rise=1 targ v(hb_out_a) val=6 rise=1','meas tran doff trig v(hb_a_hi) val=1.6 fall=1 targ v(hb_out_a) val=6 fall=1']),
('HB lo-side timing','FET_HBRIDGE','V1 hb_vm 0 12\nRT9 hb_out_a hb_vm 12\nVa hb_a_hi 0 0\nVb hb_a_lo 0 '+pl('5u','20u')+'\nVc hb_b_hi 0 0\nVd hb_b_lo 0 0\nRT8 hb_out_b 0 12','.tran 10n 60u',['meas tran don trig v(hb_a_lo) val=1.6 rise=1 targ v(hb_out_a) val=6 fall=1','meas tran doff trig v(hb_a_lo) val=1.6 fall=1 targ v(hb_out_a) val=6 rise=1']),
('CC 2.5V','FET_CC_SINK','V1 vdda 0 5\nV2 cc_load 0 5\nVs cc_set 0 2.5','.op',['print i(v2)']),
('CC step','FET_CC_SINK','V1 vdda 0 5\nV2 l 0 5\nL2 l cc_load 1u\nVs cc_set 0 pulse(0.25 2.5 0.1m 1u 1u 1m 3m)','.tran 0.1u 2m',['meas tran pk max v(cc_isense)','meas tran end find v(cc_isense) at=1m','meas tran t9 when v(cc_isense)=0.22 rise=1']),
]
w=sys.argv[1:]
for t in T:
    if not w or any(x in t[0] for x in w): go(*t)
if 'plug' in w:
    for n,l in (('FET_HS_SWITCH','hs'),('FET_EFUSE','ef'),('FET_BIDIR_SWITCH','bd')):
        a,b=('a','b') if l=='bd' else ('vin','vout')
        go('hot plug '+l,n,f'V1 {l}_{a} 0 pwl(0 0 1m 0 1.001m 12)\nRT9 {l}_{b} 0 100\nVi {l}_en 0 0','.tran 1u 10m',[f'meas tran pk max v({l}_{b})'])
