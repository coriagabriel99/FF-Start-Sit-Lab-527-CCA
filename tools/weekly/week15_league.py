# Record of the Week 15 roll (2026-12-15), kept as the template for the next one; not re-runnable as it stands.
# Run from a work folder holding out_core.json (core.py), week14_totals.json (week_points.py) and preproj.json (preproj.js).
# Week 14 results, new standings, Week 15 playoff pairings, SEED_HIST["14"], ACC_PAST["14"]  ->  out_league.json
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
core = json.load(open('out_core.json'))
P = sv('PRESET'); bp = sv('BASE_PLAYERS'); name = {slug(p[0]): p[0] for p in bp}; meta = {slug(p[0]): p for p in bp}; order = [slug(p[0]) for p in bp]
W = 14
def pts(s):
    p = meta[s]
    if p[2] == 'K': return core['KWK'].get(s, {}).get(str(W))
    if p[2] == 'DST': return core['DSTWK'].get(s, {}).get(str(W))
    r = [x for x in core['WK'].get(s, []) if x[0] == W]
    return r[0][1] if r else None
SLOTS = ('QB1', 'RB1', 'RB2', 'WR1', 'WR2', 'TE1', 'FLEX1', 'DST1', 'K1')
tot = {}; tn = {t['id']: t['name'] for t in P['teams']}
for t in P['teams']: tot[t['id']] = round(sum((pts(t['manual'][s]) or 0.0) for s in SLOTS), 2)
old = json.load(open('week14_totals.json')); assert all(abs(old[tn[i]] - tot[i]) < 1e-9 for i in tot), (old, tot)
st = json.loads(json.dumps(P['standings'])); assert all(v['w'] + v['l'] == 13 for v in st.values())
res = []
for a, b in P['schedule']['14']:
    wa = tot[a] > tot[b]; assert tot[a] != tot[b]
    for x, y, won in ((a, b, wa), (b, a, not wa)):
        st[x]['w' if won else 'l'] += 1; st[x]['pf'] = round(st[x]['pf'] + tot[x], 2); st[x]['pa'] = round(st[x]['pa'] + tot[y], 2)
    res.append((tn[a], tot[a], tn[b], tot[b]))
seeds = sorted(st, key=lambda i: (-st[i]['w'], -st[i]['pf']))
for k, i in enumerate(seeds): print('%2d %-26s %d-%d  PF %.2f  PA %.2f' % (k + 1, tn[i], st[i]['w'], st[i]['l'], st[i]['pf'], st[i]['pa']))
for r in res: print('   %s %.2f, %s %.2f' % r)
sched15 = [[seeds[5], seeds[2]] if seeds[5] == 't-pukachu' else [seeds[2], seeds[5]], [seeds[3], seeds[4]]]
print('Week 15:', [[tn[a], tn[b]] for a, b in sched15], '| byes:', tn[seeds[0]], ',', tn[seeds[1]])
seed = {'teams': {}, 'matchups': [[tn[a], tn[b]] for a, b in P['schedule']['14']]}
for t in P['teams']:
    starters = [t['manual'][s] for s in SLOTS]; assert all(s in t['roster'] for s in starters), (t['name'], [s for s in starters if s not in t['roster']])
    seed['teams'][t['name']] = {'starters': [name[s] for s in starters], 'bench': [name[s] for s in t['roster'] if s not in starters]}
# ACC_PAST["14"]
pp = json.load(open('preproj.json')); thu, sun, mon = pp['5c80dd5']['players'], pp['bcd467d']['players'], pp['715054f']['players']
def num(x): x = round(float(x) + 1e-9, 1); return int(x) if x == int(x) else x
acc = []; skipped = []
for s in order:
    p = meta[s]; a = pts(s)
    if a is None or p[5]: continue
    src = thu if p[1] in ('MIN', 'NE') else mon if p[1] in ('PIT', 'JAX') else sun
    pr = src.get(s, [None, None, None])[2]
    if pr is None: skipped.append(s); continue
    if p[2] in ('K', 'DST') or max(pr, a) >= 3: acc.append([s, num(pr), int(a) if float(a) == int(a) and p[2] in ('K', 'DST') else a])
print('ACC_PAST rows', len(acc), 'skill', sum(1 for r in acc if meta[r[0]][2] not in ('K', 'DST')), 'no projection stored:', skipped)
err = [abs(r[1] - r[2]) for r in acc]; print('mean absolute error %.2f; mean projected %.2f, mean actual %.2f' % (sum(err) / len(err), sum(r[1] for r in acc) / len(acc), sum(r[2] for r in acc) / len(acc)))
print(acc[:8])
json.dump({'standings': st, 'schedule15': sched15, 'seed14': seed, 'acc14': acc, 'totals': {tn[i]: tot[i] for i in tot}, 'seeds': [tn[i] for i in seeds]}, open('out_league.json', 'w'), ensure_ascii=False)
