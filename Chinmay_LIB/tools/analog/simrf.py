import re,math,xml.etree.ElementTree as ET,ng
from sim import val
LIB='''.model pin D(is=1e-14 n=1.7 rs=1)
.model bat D(is=1.3e-7 n=1.08 rs=4.5 cjo=0.3p bv=4.2 ibv=10u m=0.1 vj=0.23)
'''
def net(n,f0=9e8,tx=None,dnp=()):
    r=ET.parse(f'net/{n}.xml').getroot(); N={}
    for t in r.find('nets'):
        nm=t.get('name'); nm='0' if nm=='GND' else re.sub(r'\W','_',nm.split('/')[-1]).lower()
        for x in t: N[x.get('ref'),x.get('pin')]=nm
    o=[]
    for c in r.find('components'):
        f,v=c.get('ref'),c.findtext('value'); a,b=N[f,'1'],N[f,'2']
        if v=='DNP' or f[0] in 'JU': continue
        if f[0]=='R' or v=='0R': o.append(f'R{f} {a} {b} {max(val(v),1e-3)}')
        elif f[0]=='C': o+= [f'{f} {a} {f}x {val(v)}',f'Rs{f} {f}x {b} 0.2'] 
        elif f[0]=='L':
            l=val(v); q=(45 if '68' in v else 24)*math.sqrt(f0/9e8); o+=[f'{f} {a} {f}x {l}',f'Rs{f} {f}x {b} {2*math.pi*f0*l/q}']
        elif v=='RN142S': o+= ([f'R{f} {a} {b} 2'] if tx else [f'C{f} {a} {f}x 0.45p',f'R{f} {f}x {b} 2'])
        elif v=='BAT15-03W': o.append(f'{f} {b} {a} bat')
        elif 'PESD' in v: o.append(f'C{f} {a} {b} 0.4p')
    return LIB+'\n'.join(o)+'\n'
def S(t,n,pin,ports,freqs,extra='',**k):
    """transmission from pin to each port (dB) and return loss, all ports 50 ohm unless given"""
    body=net(n,**k)+f'Vs s 0 dc 0 ac 2\nRps s {pin} {ports[pin]}\n'+''.join(f'Rp{i} {p} 0 {z}\n' for i,(p,z) in enumerate(ports.items()) if p!=pin)+extra
    for f in freqs:
        m=[f'meas ac {p}m find vdb({p}) at={f}meg' for p in ports if p!=pin]+[f'meas ac {p}p find vp({p}) at={f}meg' for p in ports if p!=pin and len(ports)>2]+[f'meas ac xr find vr({pin}) at={f}meg',f'meas ac xi find vi({pin}) at={f}meg']
        r=ng.run('* x\n'+body+f'.ac lin 3 {f-1}meg {f+1}meg\n.end',m); 
        if 'ERR' in r: print(t,r['ERR']); return
        g=abs(complex(float(r['xr']),float(r['xi']))-1); z0=ports[pin]
        print(f'{t:14s}{f:6d} MHz ',' '.join(f'{p}={float(r[p.lower()+"m"])+10*math.log10(z0/ports[p]):7.2f} dB'+(f' {math.degrees(float(r[p.lower()+"p"])):6.0f} deg' if len(ports)>2 else '') for p in ports if p!=pin),f' RL={-20*math.log10(max(g,1e-6)):5.1f}')
if __name__=='__main__':
    F=(315,433,868,915,1575)
    S('MATCH','RF_ANT_MATCH','ma_rf',dict(ma_rf=50,ma_ant=50),(868,1575,2450)); S('ATT','RF_ATTENUATOR','at_in',dict(at_in=50,at_out=50),(868,))
    S('TEE','RF_BIAS_TEE','bt_rf',dict(bt_rf=50,bt_rf_dc=50),F,'Vd bt_vdc 0 0\n'); S('LPF','RF_LPF','lp_in',dict(lp_in=50,lp_out=50),(433,868,915,960,1736,1830,2604))
    S('SPLIT','RF_SPLITTER','sp_com',dict(sp_com=50,sp_1=50,sp_2=50),(800,868,915,1000)); S('SPLIT iso','RF_SPLITTER','sp_1',dict(sp_com=50,sp_1=50,sp_2=50),(868,915))
    S('BALUN','RF_BALUN','bl_se',dict(bl_se=50,bl_p=50,bl_n=50),(800,868,915,1000))
    T=dict(tr_tx=50,tr_ant=50,tr_rx=50); f=(868,915); S('SW tx on','RF_TR_SWITCH','tr_tx',T,f,'Vd tr_txen 0 0\n',tx=1); S('SW rx','RF_TR_SWITCH','tr_ant',T,f,'Vd tr_txen 0 0\n')
    for p in (-30,-20,-10,0,10):
        a=2*math.sqrt(2*50*1e-3*10**(p/10)); r=ng.run('* d\n'+net('RF_DETECTOR').replace('1e-10','1e-11')+f'Vs s 0 sin(0 {a} 868meg)\nRps s pd_rf 50\nCl pd_out 0 1p\n.tran 100p 20u 19.9u 100p\n.options reltol=1e-4\n.end',['meas tran v avg v(pd_out) from=19.9u to=20u']); print('DET',p,'dBm',r)
    S('DET','RF_DETECTOR','pd_rf',dict(pd_rf=50,pd_out=1e6),(433,868,915))
