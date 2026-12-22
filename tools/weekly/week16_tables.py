# Record of the Week 16 roll (2026-12-22). Writes out_tables.json into the current folder. Run it while the master is still on Week 15.
# season tables through Week 15 from the three builders -> out_tables.json
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import build_player, build_team, build_split26
N = 15
pl = build_player.build(N); tm = build_team.build(N); s26 = build_split26.build(N, sv('SPLIT26'), skip_uncharted=True)
out = {k: pl[k] for k in ('GT', 'RZW', 'TEAMRZ', 'RZR', 'YAC', 'SPLITS')}
for k in ('TEND', 'TEND_RAW', 'TEND_LG', 'PACE', 'DEF_BLITZ'): out[k] = tm[k]
old = sv('TEAMWK'); wk = tm['TEAMWK_WEEK']
print('TEAMWK stored sample', json.dumps(old['KC'])[-160:], '| week rows', {t: wk[t] for t in list(wk)[:3]}, len(wk))
T = json.loads(json.dumps(old))
for t, row in wk.items():
    assert not any(r[0] == N for r in T[t]) if isinstance(T[t], list) else str(N) not in T[t]
    if isinstance(T[t], list): T[t].append(row)
    else: T[t][str(N)] = row
out['TEAMWK'] = T; out['SPLIT26'] = s26; out['DEF_TEXT'] = tm['DEF_TEXT']; out['DEF_BY_WEEK_ENTRY'] = tm['DEF_BY_WEEK_ENTRY']; out['FTN_GAMES_MISSING'] = tm['FTN_GAMES_MISSING']
for k in ('GT', 'RZW', 'TEAMRZ', 'RZR', 'YAC', 'SPLITS', 'TEND', 'TEND_RAW', 'TEND_LG', 'PACE', 'DEF_BLITZ', 'TEAMWK', 'SPLIT26'):
    o = sv(k); ch = sum(1 for x in out[k] if out[k][x] != o.get(x)); print('%-10s keys %4d (stored %4d), changed %4d, new %s, dropped %s' % (k, len(out[k]), len(o), ch, [x for x in out[k] if x not in o][:8], [x for x in o if x not in out[k]][:8]))
    assert json.loads(json.dumps(out[k])) == out[k]
print('missing charting:', out['FTN_GAMES_MISSING']); print(out['DEF_TEXT'][:200]); print(json.dumps(out['DEF_BY_WEEK_ENTRY'])[:200])
dbw = sv('DEF_BY_WEEK'); print('DEF_BY_WEEK keys', list(dbw)); print('DEF_BLITZ', {t: (sv('DEF_BLITZ')[t], out['DEF_BLITZ'][t]) for t in ('DAL', 'SEA', 'PIT', 'JAX', 'KC')})
json.dump(out, open('out_tables.json', 'w'))
