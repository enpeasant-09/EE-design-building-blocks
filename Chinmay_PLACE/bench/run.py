"""run.py PROBLEM_FOLDER RESULT_FOLDER [--seconds 5] [--seeds 2] [--jobs 4]: every algorithm on every problem, then summary.py."""
import argparse, glob, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); PLACER = os.path.join(HERE, '..', 'placer')
ALGORITHMS = 'slicing seqpair bstar coord cluster policy genetic mincut quadratic electro hybrid milp'.split()
def one(alg, path, sec, seed, out):
    name = os.path.basename(path)[:-4]; info = {}
    if alg == 'milp':                                    # four fifths for the solver, one fifth for the shared local search
        p = subprocess.run([sys.executable, os.path.join(HERE, 'milp.py'), path, str(sec * .8), str(seed)], capture_output=True, text=True)
        info = {'milp_' + k: v for k, v in json.loads(p.stderr.strip().splitlines()[-1]).items()}
        q = subprocess.run([PLACER, path, 'given', str(sec * .2), str(seed)], input=p.stdout, capture_output=True, text=True) if p.stdout else None
    else: q = subprocess.run([PLACER, path, alg, str(sec), str(seed)], capture_output=True, text=True)
    j = json.loads(q.stderr.strip().splitlines()[-1]) if q else dict(legal=False, raw=-1, cost=-1, wire=0)
    j.update(info, algorithm=alg, problem=name, seed=seed, budget=sec)
    open(f'{out}/{name}.{alg}.{seed}.pl', 'w').write(q.stdout if q else ''); json.dump(j, open(f'{out}/{name}.{alg}.{seed}.json', 'w'))
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('problems'); a.add_argument('out'); a.add_argument('--seconds', type=float, default=5); a.add_argument('--seeds', type=int, default=2); a.add_argument('--jobs', type=int, default=4); a.add_argument('--algorithms', nargs='*', default=ALGORITHMS)
    o = a.parse_args(); os.makedirs(o.out, exist_ok=True)
    with ThreadPoolExecutor(o.jobs) as ex:
        for f in [ex.submit(one, g, p, o.seconds, s, o.out) for s in range(1, o.seeds + 1) for p in sorted(glob.glob(o.problems + '/*.txt')) for g in o.algorithms if g != 'milp' or '.blocks.' in p]: f.result()
