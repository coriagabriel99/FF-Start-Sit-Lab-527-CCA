# Week 16 roll, the league part (playoff week: standings stay final).
#   python3 week16_league.py league_input.json   (from the work folder holding out_core.json and preproj.json)
# league_input.json: {"lineups": {team name: [nine player names or slugs in slot order]}, "confirmed15": [team names], "scores15": {team name: points}, "won15": [team names], "pairings16": [[team, team], ...], "source": {team name: "where the lineup came from"}}
# A team missing from "lineups" keeps the lineup stored in the page (PRESET.teams[].manual).
# "confirmed15" (optional): only these teams' Week 15 lineups go into History. Left out: every team. A lineup stored in the page is last week's unless its owner
#   or the commissioner gave it: never list a team here on the strength of the score the stored lineup happens to give.
# "scores15" (optional): the final score of a Week 15 game whose lineups are not confirmed, as the commissioner stated it (both teams of the game). The page shows it with no lineups.
# "won15" (optional): the winner of such a game when he named only the winner. The page shows that team moving on with no score.
# "pairings16" (optional): the Week 16 pairings as the commissioner gave them. Left out: the schedule is not touched, and the script can be run again when they arrive.
# Writes out_league.json: seed15 (SEED_HIST["15"]: teams, matchups and, when given, scores and won), acc15 (ACC_PAST["15"]), schedule16 (null without pairings), totals.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
core = json.load(open('out_core.json')); inp = json.load(open(sys.argv[1]))
P = sv('PRESET'); bp = sv('BASE_PLAYERS'); name = {slug(p[0]): p[0] for p in bp}; meta = {slug(p[0]): p for p in bp}; order = [slug(p[0]) for p in bp]
W = 15
assert sv('BASE_WEEK') in (W, W + 1) and P['regEnd'] == 14      # runs before the roll, or after its first step (week16_apply_data.py)
def pts(s):
    p = meta[s]
    if p[2] == 'K': return core['KWK'].get(s, {}).get(str(W))
    if p[2] == 'DST': return core['DSTWK'].get(s, {}).get(str(W))
    r = [x for x in core['WK'].get(s, []) if x[0] == W]
    return r[0][1] if r else None
SLOTS = ('QB1', 'RB1', 'RB2', 'WR1', 'WR2', 'TE1', 'FLEX1', 'DST1', 'K1')
OK = {'QB1': ('QB',), 'RB1': ('RB',), 'RB2': ('RB',), 'WR1': ('WR',), 'WR2': ('WR',), 'TE1': ('TE',), 'FLEX1': ('RB', 'WR', 'TE'), 'DST1': ('DST',), 'K1': ('K',)}
tid = {t['name']: t['id'] for t in P['teams']}; tn = {v: k for k, v in tid.items()}
lineup = {}
for t in P['teams']:
    given = inp.get('lineups', {}).get(t['name'])
    L = [slug(x) for x in given] if given else [t['manual'][s] for s in SLOTS]
    assert len(L) == 9 and len(set(L)) == 9, (t['name'], L)
    for s, pid in zip(SLOTS, L):
        assert pid in meta, (t['name'], pid); assert meta[pid][2] in OK[s], (t['name'], s, pid)
        assert pid in t['roster'], (t['name'], pid, 'not on the roster stored in the page')
    lineup[t['name']] = L
tot = {n: round(sum((pts(s) or 0.0) for s in L), 2) for n, L in lineup.items()}
st = P['standings']; seeds = sorted(st, key=lambda i: (-st[i]['w'], -st[i]['pf'])); seedno = {tn[i]: k + 1 for k, i in enumerate(seeds)}
only = inp.get('confirmed15'); won = inp.get('won15') or []; said = inp.get('scores15') or {}
for n in (only or []) + won + list(said): assert n in tid, n
res = []; winners = set()
for a, b in P['schedule']['15']:
    A, B = tn[a], tn[b]; assert tot[A] != tot[B]
    res.append((A, tot[A], B, tot[B], A if tot[A] > tot[B] else B))
    if not only or (A in only and B in only):
        assert not {A, B} & (set(won) | set(said)), (A, B, 'has its lineups entered, so the score they give decides it')
        winners.add(res[-1][4]); print('Week 15: No. %d %s %.2f, No. %d %s %.2f -> %s' % (seedno[A], A, tot[A], seedno[B], B, tot[B], res[-1][4]))
    elif A in said or B in said:
        assert A in said and B in said and said[A] != said[B] and A not in won and B not in won, (A, B)
        winners.add(A if said[A] > said[B] else B)
        print('Week 15: No. %d %s %.2f, No. %d %s %.2f (scores stated by the commissioner; the stored lineups give %.2f and %.2f) -> %s' % (seedno[A], A, said[A], seedno[B], B, said[B], tot[A], tot[B], A if said[A] > said[B] else B))
    else:
        named = [x for x in (A, B) if x in won]; assert len(named) <= 1, (A, B)
        winners.update(named); print('Week 15: No. %d %s vs No. %d %s: lineups not confirmed, no score entered -> %s' % (seedno[A], A, seedno[B], B, named[0] + ' (named by the commissioner)' if named else 'winner not given'))
assert all(any(n in (r[0], r[2]) for r in res) for n in won + list(said)), (won, said)
for n, L in lineup.items(): print('  %-26s %7.2f  %s | %s' % (n, tot[n], inp.get('source', {}).get(n, 'lineup stored in the page'), ', '.join('%s %s' % (s, 'none' if pts(s) is None else '%g' % pts(s)) for s in L)))
# Week 16 pairings as the commissioner gave them (never worked out here)
sched16 = None
if inp.get('pairings16'):
    sched16 = []
    for a, b in inp['pairings16']:
        assert a in tid and b in tid, (a, b); sched16.append([tid[a], tid[b]])
    flat = [x for g in sched16 for x in g]; assert len(flat) == len(set(flat))
    print('Week 16:', inp['pairings16'])
    byes = {tn[seeds[0]], tn[seeds[1]]}
    semi = [g for g in inp['pairings16'] if set(g) & (winners | byes)]
    print('  of these, games with a first-round winner or a top-two seed:', semi)
    for g in semi:
        for x in g: assert x in winners | byes, (x, 'is in a semifinal but did not win in Week 15 by these lineups or by name')
else: print('Week 16: no pairings given; the schedule stays as it is')
if only: print('Week 15 lineups entered for:', only)
seed = {'teams': {}, 'matchups': [[tn[a], tn[b]] for a, b in P['schedule']['15']]}      # every pairing stays, with or without lineups: the page takes the week's schedule from here
if said: seed['scores'] = said
if won: seed['won'] = won
for t in P['teams']:
    if only and t['name'] not in only: continue
    L = lineup[t['name']]
    seed['teams'][t['name']] = {'starters': [name[s] for s in L], 'bench': [name[s] for s in t['roster'] if s not in L]}
# ACC_PAST["15"]: the last build before each game's kickoff
pp = json.load(open('preproj.json')); thu, sat, sun, mon = (pp[k]['players'] for k in ('thu', 'sat', 'sun', 'mon'))
def num(x): x = round(float(x) + 1e-9, 1); return int(x) if x == int(x) else x
acc = []; skipped = []
for s in order:
    p = meta[s]; a = pts(s)
    if a is None or p[5]: continue
    src = thu if p[1] in ('SF', 'LAC') else sat if p[1] in ('SEA', 'PHI', 'CHI', 'BUF') else mon if p[1] in ('NE', 'KC') else sun
    pr = src.get(s, [None, None, None])[2]
    if pr is None: skipped.append(s); continue
    if p[2] in ('K', 'DST') or max(pr, a) >= 3: acc.append([s, num(pr), int(a) if float(a) == int(a) and p[2] in ('K', 'DST') else a])
print('ACC_PAST rows', len(acc), 'skill', sum(1 for r in acc if meta[r[0]][2] not in ('K', 'DST')), 'no projection stored:', skipped)
err = [abs(r[1] - r[2]) for r in acc]; print('mean absolute error %.2f; mean projected %.2f, mean actual %.2f' % (sum(err) / len(err), sum(r[1] for r in acc) / len(acc), sum(r[2] for r in acc) / len(acc)))
json.dump({'schedule16': sched16, 'seed15': seed, 'acc15': acc, 'totals': tot, 'lineups': lineup, 'results': res}, open('out_league.json', 'w'), ensure_ascii=False)
