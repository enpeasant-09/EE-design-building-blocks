import sys,json,subprocess,os
alg,prob,sec,seed,out=sys.argv[1:]; sec=float(sec); t=f'probs/{prob}.txt'; os.makedirs(out,exist_ok=True)
if alg=='milp':
    p=subprocess.run([sys.executable,'milp.py',t,str(sec*.8),seed],capture_output=True,text=True); info=json.loads(p.stderr.strip().splitlines()[-1])
    q=subprocess.run(['./placer',t,'given',str(sec*.2),seed],input=p.stdout,capture_output=True,text=True) if p.stdout else None
    j=json.loads(q.stderr.strip().splitlines()[-1]) if q else dict(legal=False,raw=-1,cost=-1,wire=0)
    j.update(algorithm='milp',**{'milp_'+k:v for k,v in info.items()}); pl=q.stdout if q else ''
else:
    q=subprocess.run(['./placer',t,alg,str(sec),seed],capture_output=True,text=True); j=json.loads(q.stderr.strip().splitlines()[-1]); pl=q.stdout
j.update(problem=prob,seed=int(seed),budget=sec); open(f'{out}/{prob}.{alg}.{seed}.pl','w').write(pl)
open(f'{out}/{prob}.{alg}.{seed}.json','w').write(json.dumps(j))
