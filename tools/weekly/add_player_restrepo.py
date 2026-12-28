# Record of how a player who was not in the pool was added (Xavier Restrepo, 2026-12-28, when the commissioner gave a
# lineup that starts him). The starting point for the next one, not a one-command tool: read it before running.
#
#   python3 tools/weekly/add_player_restrepo.py step1
#   python3 tools/weekly/add_player_restrepo.py step2 <stats_player_week_2025.csv> [--dry]
#   python3 tools/actuals.py          (gives him this week's line if his team has played)
#
# step1 puts him in BASE_PLAYERS (at the end: ACC_PAST is in pool order), ESPN_IDS and AGES.
# step2 (a second run, so the builders read the pool with him in it) builds his entries through the last stored week
#   from the files in tools/data/nflverse/ (the ones the last roll was built from) and appends them to WK, PSTAT, HIST,
#   TOUCH, SNAP, GT, RZW, RZR, YAC, SPLITS and SPLIT26. It first rebuilds the stored entries of the players already in
#   the pool with the same code and stops unless they come out the same (WK: a handful of later stat corrections allowed).
# Not filled: SLEEPER_IDS (no source here), GS_PL (the running-back game-script page; no builder), MARKET.
import sys, os, json, csv, re, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/weekly')
import setvar
S = 'xavier-restrepo'; NAME = 'Xavier Restrepo'; TEAM_, POS = 'TEN', 'WR'; ESPN = '4431353'; GSIS = '00-0040522'
N = 15                                   # the last week in the stored tables (BASE_WEEK - 1)

def step1():
    BP = setvar.get('BASE_PLAYERS'); E = setvar.get('ESPN_IDS')
    assert not any(p[0] == NAME for p in BP) and S not in E.values() and ESPN not in E
    # through week N: 7 games with a line in the stats file, 41.7 points (6.0 a game), 28 targets and no carries (4.0 a game)
    BP.append([NAME, TEAM_, POS, 6.0, 7, False, 4.0]); E[ESPN] = S
    setvar.put('BASE_PLAYERS', BP); setvar.put('ESPN_IDS', E)
    # AGES keeps its own spacing, so the entry is added as text. Age = years from the birth date (2002-04-12) to about
    # 2027-09-01, the date the other ages are measured at; second number = 2026 minus the rookie season (2025).
    src = open(setvar.MASTER, encoding='utf-8').read()
    m = re.search(r'^var AGES = (\{.*\});[ \t]*$', src, re.M); assert m and S not in json.loads(m.group(1))
    body = m.group(1)[:-1] + ', "%s": [25.4, 1]}' % S; json.loads(body)
    open(setvar.MASTER, 'w', encoding='utf-8').write(src[:m.start(1)] + body + src[m.end(1):])

def step2(file25, dry):
    assert not os.environ.get('WEEKLY_DATA')
    from common import sv, idmaps, TEAM
    from rows import player_rows
    import core, build_player, build_split26
    assert sv('BASE_WEEK') == N + 1
    pos, team, rows, snap = player_rows(N); rs = rows[S]; new = {}
    def tables(s):      # the rules of core.py, for one player
        r = rows[s]; ws = sorted(r)
        tot = [len(r), core.r1(sum(float(x.fantasy_points_ppr) for x in r.values()))]; ls = [core.pline(r[w]) for w in ws]; tot += [sum(l[i] for l in ls) for i in range(14)]
        pct = [v[0] for (k, w), v in snap.items() if k == s]
        return {'WK': [core.wk_row(w, r[w], snap.get((s, w))) for w in ws],
                'PSTAT': {'s': tot, 'w': {str(w): [r[w].opponent_team, core.r1(r[w].fantasy_points_ppr)] + core.pline(r[w]) for w in ws}},
                'HIST26': [[2026, w, r[w].opponent_team, core.r1(r[w].fantasy_points_ppr), r[w].team] for w in ws],
                'TOUCH': {'car': int(sum(x.carries for x in r.values())), 'rec': int(sum(x.receptions for x in r.values())), 'g': len(r), 'gApprox': False, 'recEst': False},
                'SNAP': {'snap': round(sum(pct) / len(pct)) if pct else 0, 'tgt': int(sum(x.targets for x in r.values()))}}
    h25 = collections.defaultdict(list)
    for r in csv.DictReader(open(file25, encoding='utf-8')):
        if r['season_type'] == 'REG': h25[r['player_id']].append([2025, int(r['week']), TEAM.get(r['opponent_team'], r['opponent_team']), core.r1(float(r['fantasy_points_ppr'])), TEAM.get(r['team'], r['team'])])
    for v in h25.values(): v.sort(key=lambda x: x[1])
    mine = tables(S)
    new.update({k: mine[k] for k in ('WK', 'PSTAT', 'TOUCH', 'SNAP')}); new['HIST'] = h25.get(GSIS, []) + mine['HIST26']
    # the same code against the stored entries of the players already in the pool, at his position
    old = {n: sv(n) for n in ('WK', 'PSTAT', 'HIST', 'TOUCH', 'SNAP', 'GT', 'RZW', 'RZR', 'YAC', 'SPLITS', 'SPLIT26', 'TEAMRZ')}
    tally = collections.Counter(); n = 0
    for s in rows:
        if pos[s] != POS or s == S or not all(s in old[k] for k in ('WK', 'PSTAT', 'TOUCH', 'SNAP')): continue
        n += 1; t = tables(s); st = {x[0]: x for x in old['WK'][s]}
        tally['WK'] += all(st.get(x[0]) == x for x in t['WK']); tally['PSTAT'] += old['PSTAT'][s]['s'] == t['PSTAT']['s'] and all(old['PSTAT'][s]['w'].get(w) == v for w, v in t['PSTAT']['w'].items())
        tally['HIST'] += [x for x in old['HIST'][s] if x[0] == 2026] == t['HIST26']; tally['TOUCH'] += old['TOUCH'][s] == t['TOUCH']; tally['SNAP'] += old['SNAP'][s] == t['SNAP']
    print('core rules against the stored entries of %d players at his position:' % n, dict(tally))
    gsis, pfr = idmaps(); ok25 = n25 = 0
    for g, s in gsis.items():
        if pos.get(s) != POS or s == S: continue
        st = sorted([x for x in old['HIST'].get(s, []) if x[0] == 2025], key=lambda x: x[1])
        if st or h25.get(g): n25 += 1; ok25 += int(st == h25.get(g, []))
    print('2025 game logs: %d of %d identical to the stored ones' % (ok25, n25))
    assert tally['WK'] >= n - 5 and tally['PSTAT'] == n and tally['HIST'] == n and tally['TOUCH'] == n and tally['SNAP'] == n and ok25 == n25
    bp = build_player.build(N)
    for k in ('GT', 'RZW', 'RZR', 'YAC', 'SPLITS', 'TEAMRZ'):
        others = [x for x in old[k] if x != S]; same = sum(1 for x in others if bp[k].get(x) == old[k][x]); extra = [x for x in bp[k] if x not in old[k]]
        print('%-6s rebuilt: %d of %d stored entries identical; new keys: %s' % (k, same, len(others), extra)); assert same == len(others) and set(extra) <= {S}, k
        if k != 'TEAMRZ' and S in bp[k]: new[k] = bp[k][S]
    s26 = build_split26.build(N, old['SPLIT26'], skip_uncharted=True)      # as at the Week 16 roll: the Week 15 games were not charted yet
    same = sum(1 for x in old['SPLIT26'] if s26.get(x) == old['SPLIT26'][x]); extra = [x for x in s26 if x not in old['SPLIT26']]
    print('SPLIT26 rebuilt: %d of %d stored entries identical; new keys: %s' % (same, len(old['SPLIT26']), extra)); assert same == len(old['SPLIT26']) and set(extra) <= {S}
    if S in s26: new['SPLIT26'] = s26[S]
    for k, v in new.items(): print('%-8s %s' % (k, json.dumps(v)))
    if dry: return
    src = open(setvar.MASTER, encoding='utf-8').read()      # his entry goes at the end of each table, in the spacing the stored line has
    for k, v in new.items():
        m = re.search(r'^var %s = (.*?);[ \t]*(//.*|/\*.*\*/)?[ \t]*$' % re.escape(k), src, re.M)
        body = m.group(1); cur = json.loads(body); assert S not in cur and body.rstrip().endswith('}')
        compact = json.dumps(cur, ensure_ascii=False, separators=(',', ':')) == body; assert compact or json.dumps(cur, ensure_ascii=False) == body, k
        nb = body.rstrip()[:-1] + (',' if compact else ', ') + json.dumps({S: v}, ensure_ascii=False, separators=(',', ':') if compact else None)[1:-1] + '}'
        want = dict(cur); want[S] = v; assert json.loads(nb) == want
        src = src[:m.start(1)] + nb + src[m.end(1):]; print('wrote', k)
    open(setvar.MASTER, 'w', encoding='utf-8').write(src)

if __name__ == '__main__':
    if sys.argv[1:2] == ['step1']: step1()
    elif sys.argv[1:2] == ['step2']: step2(sys.argv[2], '--dry' in sys.argv)
    else: sys.exit(__doc__ or 'step1 | step2 <stats_player_week_2025.csv> [--dry]')
