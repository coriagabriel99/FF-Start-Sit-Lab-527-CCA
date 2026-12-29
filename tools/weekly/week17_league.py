# Week 17 roll (2026-12-29), the league part (playoff week: standings stay final).
#   python3 week17_league.py league_input.json   (from the work folder holding out_core.json and preproj.json; the master is still on Week 16)
# league_input.json: {"confirmed16": [team names], "pairings17": [[team, team], ...], "source": {team name: "where the lineup came from"}}
# The Week 16 lineups are the ones in the page (PRESET.teams[].manual). "confirmed16" names the teams whose lineup there is the one they started: only those go
#   into History. A lineup stored in the page is last week's unless its owner or the commissioner gave it for this week: never list a team here on the strength
#   of the score the stored lineup happens to give. (On 2026-12-28 the commissioner typed the four semifinal lineups, and each added up to the score he had given.)
# "pairings17" (optional): the Week 17 games. A championship game is checked: both teams must have won a Week 16 bracket game by these lineups.
#   Consolation games go in only when the commissioner gives them.
# Writes out_league.json: seed16 (SEED_HIST["16"]), acc16 (ACC_PAST["16"]), schedule17 (null without pairings), totals, results.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
core = json.load(open('out_core.json')); inp = json.load(open(sys.argv[1]))
P = sv('PRESET'); bp = sv('BASE_PLAYERS'); name = {slug(p[0]): p[0] for p in bp}; meta = {slug(p[0]): p for p in bp}; order = [slug(p[0]) for p in bp]
W = 16
assert sv('BASE_WEEK') == W and P['regEnd'] == 14 and str(W) in P['schedule']
def pts(s):
    p = meta[s]
    if p[2] == 'K': return core['KWK'].get(s, {}).get(str(W))
    if p[2] == 'DST': return core['DSTWK'].get(s, {}).get(str(W))
    r = [x for x in core['WK'].get(s, []) if x[0] == W]
    return r[0][1] if r else None
SLOTS = ('QB1', 'RB1', 'RB2', 'WR1', 'WR2', 'TE1', 'FLEX1', 'DST1', 'K1')
OK = {'QB1': ('QB',), 'RB1': ('RB',), 'RB2': ('RB',), 'WR1': ('WR',), 'WR2': ('WR',), 'TE1': ('TE',), 'FLEX1': ('RB', 'WR', 'TE'), 'DST1': ('DST',), 'K1': ('K',)}
tid = {t['name']: t['id'] for t in P['teams']}; tn = {v: k for k, v in tid.items()}
only = inp['confirmed16']
for n in only: assert n in tid, n
lineup = {}
for t in P['teams']:
    if t['name'] not in only: continue
    L = [t['manual'][s] for s in SLOTS]
    assert len(L) == 9 and len(set(L)) == 9, (t['name'], L)
    for s, pid in zip(SLOTS, L):
        assert pid in meta, (t['name'], pid); assert meta[pid][2] in OK[s], (t['name'], s, pid)
        assert pid in t['roster'], (t['name'], pid, 'not on the roster stored in the page')
        assert pts(pid) is not None, (t['name'], pid, 'has no Week 16 points')
    lineup[t['name']] = L
tot = {n: round(sum(pts(s) for s in L), 2) for n, L in lineup.items()}
st = P['standings']; seeds = sorted(st, key=lambda i: (-st[i]['w'], -st[i]['pf'])); seedno = {tn[i]: k + 1 for k, i in enumerate(seeds)}
res = []; winners = set(); losers = set()
for a, b in P['schedule'][str(W)]:
    A, B = tn[a], tn[b]
    assert A in only and B in only, (A, B, 'a Week 16 game with a lineup that is not confirmed')
    assert tot[A] != tot[B]
    win = A if tot[A] > tot[B] else B; res.append((A, tot[A], B, tot[B], win)); winners.add(win); losers.add(B if win == A else A)
    print('Week 16: No. %d %s %.2f, No. %d %s %.2f -> %s' % (seedno[A], A, tot[A], seedno[B], B, tot[B], win))
for n, L in lineup.items(): print('  %-26s %7.2f  %s | %s' % (n, tot[n], inp.get('source', {}).get(n, '?'), ', '.join('%s %g' % (s, pts(s)) for s in L)))
sched17 = None
if inp.get('pairings17'):
    sched17 = []
    for a, b in inp['pairings17']:
        assert a in tid and b in tid, (a, b); sched17.append([tid[a], tid[b]])
    flat = [x for g in sched17 for x in g]; assert len(flat) == len(set(flat))
    final = [g for g in inp['pairings17'] if set(g) & winners]
    assert len(final) == 1 and set(final[0]) == winners, (final, winners, 'the championship is the two Week 16 winners')
    print('Week 17:', inp['pairings17'], '| championship:', final[0])
else: print('Week 17: no pairings given; the schedule stays as it is')
seed = {'teams': {}, 'matchups': [[tn[a], tn[b]] for a, b in P['schedule'][str(W)]]}
for t in P['teams']:
    if t['name'] not in only: continue
    L = lineup[t['name']]
    seed['teams'][t['name']] = {'starters': [name[s] for s in L], 'bench': [name[s] for s in t['roster'] if s not in L]}
# ACC_PAST["16"]: the last build before each game's kickoff
pp = json.load(open('preproj.json')); thu, fri, sat, sun, mon = (pp[k]['players'] for k in ('thu', 'fri', 'sat', 'sun', 'mon'))
def num(x): x = round(float(x) + 1e-9, 1); return int(x) if x == int(x) else x
acc = []; skipped = []
for s in order:
    p = meta[s]; a = pts(s)
    if a is None or p[5]: continue
    src = thu if p[1] in ('HOU', 'PHI') else fri if p[1] in ('GB', 'CHI', 'BUF', 'DEN', 'LAR', 'SEA') else sat if p[1] in ('CIN', 'IND', 'WAS', 'MIN') else mon if p[1] in ('NYG', 'DET') else sun
    pr = src.get(s, [None, None, None])[2]
    if pr is None: skipped.append(s); continue
    if p[2] in ('K', 'DST') or max(pr, a) >= 3: acc.append([s, num(pr), int(a) if float(a) == int(a) and p[2] in ('K', 'DST') else a])
print('ACC_PAST rows', len(acc), 'skill', sum(1 for r in acc if meta[r[0]][2] not in ('K', 'DST')), 'no projection stored:', skipped)
err = [abs(r[1] - r[2]) for r in acc]; print('mean absolute error %.2f; mean projected %.2f, mean actual %.2f' % (sum(err) / len(err), sum(r[1] for r in acc) / len(acc), sum(r[2] for r in acc) / len(acc)))
json.dump({'schedule17': sched17, 'seed16': seed, 'acc16': acc, 'totals': tot, 'lineups': lineup, 'results': res}, open('out_league.json', 'w'), ensure_ascii=False)
