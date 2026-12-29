"""summary.py RESULT_FOLDER [name filter]: mean cost above the best known result of each board, wins and failures."""
import collections, glob, json, statistics as st, sys
d = collections.defaultdict(lambda: collections.defaultdict(list))
for f in glob.glob(sys.argv[1] + '/*.json'):
    j = json.load(open(f)); d[j['problem']][j['algorithm']].append(j)
pick = (lambda p: eval(sys.argv[2], {}, {'p': p})) if len(sys.argv) > 2 else (lambda p: True)
for level in ('blocks', 'parts'):
    P = [p for p in sorted(d) if p.endswith(level) and pick(p) and not p.startswith('power-only')]     # power-only has almost no wiring between blocks
    best = {p: min(j['cost'] for r in d[p].values() for j in r if j['legal']) for p in P}; rows = []
    mean = lambda p, a, k='cost': st.mean([j[k] for j in d[p][a] if j['legal'] and j[k] > 0] or [float('nan')]) / best[p] * 100 - 100
    for a in {a for p in P for a in d[p]}:
        m = [mean(p, a) for p in P if any(j['legal'] for j in d[p][a])]; raw = [mean(p, a, 'raw') for p in P if any(j['raw'] > 0 for j in d[p][a])]
        se = st.stdev(m) / len(m) ** .5 if len(m) > 1 else 0
        rows.append((st.mean(m), a, st.mean(raw), se, max(m), sum(min(mean(p, b) for b in d[p]) > mean(p, a) - 1e-6 for p in P), sum(not j['legal'] for p in P for j in d[p][a]), sum(j['raw'] <= 0 for p in P for j in d[p][a])))
    print(f'\n{level}: {len(P)} boards\nalgorithm   after search +/-   before   worst board   best on   no result  repaired')
    for r in sorted(rows): print(f'{r[1]:10} {r[0]:8.1f}% {r[3]:5.1f} {r[2]:8.1f}% {r[4]:10.1f}% {r[5]:8} {r[6]:10} {r[7]:9}')
