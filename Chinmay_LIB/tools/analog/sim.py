import sys,re,xml.etree.ElementTree as ET, ng
LIB='''
.subckt opa p n vp vn o params: gbw=1e6 ro=100
G1 0 x p n 1e-3
R1 x 0 1e8
C1 x 0 {1e-3/(6.2832*gbw)}
Dh x vp dc
Dl vn x dc
B1 y 0 V=min(max(v(x),v(vn)+0.01),v(vp)-0.01)
Ro y o {ro}
.ends
.subckt ina rg1 n p vn ref o vp rg2
E1 a 0 n 0 1
V1 a rg1 0
E2 rg2 0 p 0 1
B1 o ref V=v(p)-v(n)-100e3*i(V1)*(1)
.ends
.model dc D(is=1e-12 n=0.1)
.model dsw D(is=4e-9 n=1.8 rs=1)
.model z12 D(is=1e-12 bv=12 rs=5)
.model z5 D(is=1e-12 bv=5.6 rs=5)
.model pf PMOS(vto=-1.6 kp=0.12 level=1)
'''
def val(s):
    s=s.split()[0]; m=re.match(r'([\d.]+)([pnumRkM]?)',s); return float(m[1])*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'R':1,'k':1e3,'M':1e6,'':1}[m[2]]
OP={'OPA333':.35e6,'OPA2333':.35e6,'NCS4333':.35e6,'TLV9061':10e6,'TLV9062':10e6,'OPA197':10e6}
def net(n, nopop=()):
    r=ET.parse(f'net/{n}.xml').getroot(); N={}
    for t in r.find('nets'):
        nm=t.get('name'); nm='0' if nm=='GND' else re.sub(r'\W','_',nm.split('/')[-1].replace('-+)','-inp)').replace('--)','-inn)')).lower()
        for x in t: N[x.get('ref'),x.get('pin')]=nm
    o=[]
    for c in r.find('components'):
        f,v=c.get('ref'),c.findtext('value'); p=lambda k:N[f,str(k)]
        if f in nopop: continue
        if f[0] in 'RC': o.append(f'{f} {p(1)} {p(2)} {val(v)}')
        elif f[:2]=='TH': o.append(f'R{f} {p(1)} {p(2)} 10k')
        elif f[0]=='F': o.append(f'R{f} {p(1)} {p(2)} 5')
        elif v in('BAV199','BAV99'): o+= [f'{f}a {p(1)} {p(3)} dsw',f'{f}b {p(3)} {p(2)} dsw']
        elif v in('12V','SMBJ12A'): o.append(f'{f} {p(2)} {p(1)} z12')
        elif v=='5.6V': o.append(f'{f} {p(2)} {p(1)} z5')
        elif v=='BSS84': o.append(f'M{f} {p(3)} {p(1)} {p(2)} {p(2)} pf W=1 L=1'); o.append(f'Cg{f} {p(1)} {p(2)} 30p')
        elif v=='AD623': o.append(f'X{f} '+' '.join(p(k) for k in range(1,9))+' ina')
        elif v in OP:
            k={'SOT-23-5':[(3,4,5,2,1)],'SOIC-8':[(3,2,8,4,1),(5,6,8,4,7)],'SOIC-14':[(3,2,4,11,1),(5,6,4,11,7),(10,9,4,11,8),(12,13,4,11,14)]}[next(z for z in('SOT-23-5','SOIC-8','SOIC-14') if z in c.findtext('footprint'))]
            for i,q in enumerate(k): o.append(f'X{f}{i} '+' '.join(p(a) for a in q)+f' opa gbw={OP[v]}')
        else: raise Exception((f,v))
    return LIB+'\n'.join(o)+'\n'
def go(t,n,src,an,meas,nopop=()):
    r=ng.run('* x\n'+net(n,nopop)+src+'\n'+an+'\n.end',meas); print(f'{t:44s}',{k:(v if k=='ERR' else float('%.4g'%float(v))) for k,v in r.items() if not k.startswith('No.') and 'Doing' not in k and 'meas' not in k})
V='Vd vdda 0 5\n'; M='Vm %s 0 2.5\n'
which=sys.argv[1:]
T=[
('VSENSE 60V','AFE_VSENSE',V+'V1 vs_in 0 60','.op',['print v(vs_out)']),
('VSENSE 300V fault','AFE_VSENSE',V+'V1 vs_in 0 300','.op',['print v(vs_out)','print i(v1)']),
('DIFF .1 diff cm2','AFE_DIFF',V+M%'da_vref'+'V1 da_in_p 0 2.1\nV2 da_in_n 0 2','.op',['print v(da_out)']),
('DIFF bw','AFE_DIFF',V+M%'da_vref'+'V1 da_in_p 0 dc 2 ac 1\nV2 da_in_n 0 2','.ac dec 50 10 1meg',['meas ac g find vdb(da_out) at=100','meas ac bw when vdb(da_out)=17','meas ac pk max vdb(da_out)']),
('ISLO 5A','AFE_ISENSE_LO',V+'Vm isl_vref 0 0\nV2 isl_rtn 0 0\nI1 0 isl_load 5','.op',['print v(isl_out)','print v(isl_load)']),
('ISLO bw','AFE_ISENSE_LO',V+M%'isl_vref'+'V2 isl_rtn 0 0\nI1 0 isl_load dc 1 ac 1','.ac dec 50 10 1meg',['meas ac g find vdb(isl_out) at=100','meas ac bw when vdb(isl_out)=-9','meas ac pk max vdb(isl_out)']),
('ISHI 5A 24V','AFE_ISENSE_HI','V1 ish_in 0 24\nI1 ish_outp 0 5','.op',['print v(ish_out)','print v(net__c1_pad2_)']),
('ISHI 0.1A 5V bus','AFE_ISENSE_HI','V1 ish_in 0 5\nI1 ish_outp 0 0.1','.op',['print v(ish_out)']),
('ISHI 20A 36V overload','AFE_ISENSE_HI','V1 ish_in 0 36\nI1 ish_outp 0 20','.op',['print v(ish_out)','print v(ish_s)-v(net__d1_a_)','print v(net__c1_pad2_)']),
('ISHI step 0->3A','AFE_ISENSE_HI','V1 ish_in 0 24\nI1 ish_outp 0 pulse(0.5 3 200u 1u 1u 1)','.tran 0.2u 1m',['meas tran mx max v(net__d2_k_) from=200u to=1m','meas tran fin find v(net__d2_k_) at=990u','meas tran pp pp v(net__d2_k_) from=600u to=1m']),
('INA3 20mV','AFE_INA3',V+M%'ia_vref'+'V1 ia_in_p 0 2.51\nV2 ia_in_n 0 2.49','.op',['print v(ia_out)']),
('INA3 bw','AFE_INA3',V+M%'ia_vref'+'V1 ia_in_p 0 dc 2.5 ac 0.5\nV2 ia_in_n 0 dc 2.5 ac -0.5','.ac dec 50 1 1meg',['meas ac g find vdb(ia_out) at=10','meas ac bw when vdb(ia_out)=31.1','meas ac pk max vdb(ia_out)']),
('BRIDGE 10mV','AFE_BRIDGE',V+M%'br_vref'+'V1 br_in_p 0 2.51\nV2 br_in_n 0 2.5','.op',['print v(br_out)','print v(br_exc)']),
('TIA 1uA','AFE_TIA',V+'I1 tia_pd_k 0 1u\nCp tia_pd_k 0 75p','.op',['print v(tia_out)']),
('TIA bw','AFE_TIA',V+'I1 tia_pd_k 0 dc 1u ac 1u\nCp tia_pd_k 0 75p','.ac dec 50 10 10meg',['meas ac g find vdb(tia_out) at=100','meas ac bw when vdb(tia_out)=-3','meas ac pk max vdb(tia_out)']),
('TIA pk 1nF','AFE_TIA',V+'I1 tia_pd_k 0 dc 1u ac 1u\nCp tia_pd_k 0 1n','.ac dec 50 10 10meg',['meas ac pk max vdb(tia_out)']),
('LPF4','AFE_LPF4',V+'V1 lp_in 0 dc 2.5 ac 1','.ac dec 200 10 100k',['meas ac g find vdb(lp_out) at=20','meas ac bw when vdb(lp_out)=-3.01','meas ac pk max vdb(lp_out)','meas ac a10k find vdb(lp_out) at=10k']),
('NOTCH','AFE_NOTCH',V+M%'nf_vref'+'V1 nf_in 0 dc 2.5 ac 1','.ac lin 9901 10 1000',['meas ac f0 min_at vdb(nf_out)','meas ac dep min vdb(nf_out)','meas ac l when vdb(nf_out)=-3 fall=1','meas ac h when vdb(nf_out)=-3 rise=1','meas ac pk max vdb(nf_out)']),
('RECT 1Vpk 50Hz','AFE_RECT',V+M%'rc_vref'+'V1 rc_in 0 sin(2.5 1 50)','.tran 20u 0.6 0',['meas tran av avg v(rc_out) from=0.5 to=0.6','meas tran rp pp v(rc_out) from=0.5 to=0.6']),
('RECT 0.05Vpk 10k','AFE_RECT',V+M%'rc_vref'+'V1 rc_in 0 sin(2.5 0.05 10k)','.tran 0.5u 0.2 0.19',['meas tran av avg v(rc_out) from=0.19 to=0.2']),
('CHARGE 100pC (100mV via 1nF)','AFE_CHARGE',V+M%'qa_vref'+'V1 a 0 dc 0 ac 0.1\nCs a qa_in 1n','.ac dec 50 0.5 1meg',['meas ac g find vm(qa_out) at=500','meas ac lo when vm(qa_out)=0.714 rise=1','meas ac hi when vm(qa_out)=0.714 fall=1']),
('ISRC 100R','AFE_ISRC',V+M%'cs_vref'+'V1 cs_out x 0\nR9 x 0 100','.op',['print i(v1)','print v(cs_sense)']),
('ISRC 4k','AFE_ISRC',V+M%'cs_vref'+'V1 cs_out x 0\nR9 x 0 4k','.op',['print i(v1)']),
('ISRC settle 100R+100n','AFE_ISRC',V+'Vm cs_vref 0 pulse(0 2.5 10u 1u 1u 1)\nR9 cs_out 0 100\nC9 cs_out 0 100n','.tran 0.5u 3m',['meas tran mx max v(cs_out)','meas tran fin find v(cs_out) at=2.9m','meas tran pp pp v(cs_out) from=2m to=3m']),
('TC 10mV','AFE_THERMOCOUPLE',V+M%'tc_vref'+'V1 x tc_n 10m\nR9 x tc_p 10','.op',['print v(tc_out)','print v(tc_n)','print v(tc_cj)']),
('TC open','AFE_THERMOCOUPLE',V+M%'tc_vref','.op',['print v(tc_out)']),
('420 20mA','AFE_RX_4_20MA',V+'I1 0 lr_in 20m','.op',['print v(lr_out)','print v(lr_in)']),
('420 24V short','AFE_RX_4_20MA',V+'V1 lr_in 0 24','.op',['print v(lr_out)','print i(v1)','print v(net__d1_k_)']),
('VMID +10mA','AFE_VMID',V+'I1 vm_out 0 10m','.op',['print v(vm_out)']),
('VMID step 0-5mA +10u','AFE_VMID',V+'I1 vm_out 0 pulse(0 5m 10m 1u 1u 1)\nC9 vm_out 0 10u\n','.tran 1u 14m',['meas tran mn min v(vm_out) from=10m to=14m','meas tran mx max v(vm_out) from=10m to=14m','meas tran fin find v(vm_out) at=13.9m']),
('SE2D 2.0V','AFE_SE2DIFF',V+'Vm sd_vcm 0 1.25\nV1 sd_in 0 2','.op',['print v(sd_out_p)','print v(sd_out_n)']),
('SE2D ac','AFE_SE2DIFF',V+'Vm sd_vcm 0 1.25\nV1 sd_in 0 dc 1.25 ac 1','.ac dec 50 100 50meg',['meas ac p find vdb(sd_out_p) at=100k','meas ac n find vdb(sd_out_n) at=100k','meas ac pkn max vdb(sd_out_n)','meas ac pkp max vdb(sd_out_p)']),
]
for t in (T if __name__=="__main__" else []):
    if not which or any(w in t[0] for w in which): go(*t)
