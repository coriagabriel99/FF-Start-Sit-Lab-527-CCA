# Box-score tables through week N: WK, KWK, DSTWK, PSTAT, HIST, TOUCH, SNAP, BASE_PLAYERS
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from rows import player_rows
from week_points import espn_kicker
from dst14 import dst_points
from dst import nick_map
import collections, math
def r1(x): return round(float(x) + 1e-9, 1)
def r2(x): return round(float(x) + 1e-9, 2)
def pline(r):
    return [int(r.attempts), int(r.completions), int(r.passing_yards), int(r.passing_tds), int(r.passing_interceptions), int(r.carries), int(r.rushing_yards), int(r.rushing_tds),
            int(r.targets), int(r.receptions), int(r.receiving_yards), int(r.receiving_tds), int(r.rushing_fumbles_lost + r.receiving_fumbles_lost + r.sack_fumbles_lost), int(r.sacks_suffered)]
def wk_row(w, r, sp):
    return [w, r2(r.fantasy_points_ppr), int(r.carries), int(r.receptions), int(r.targets), r.opponent_team, int(r.passing_tds), sp[0] if sp else None, sp[1] if sp else None]
def build(N, old, fix_from=11):
    """old = dict of the stored tables (through week N-1). Returns the new tables and a report."""
    pos, team, rows, snap = player_rows(N)
    rep = []
    WK = json.loads(json.dumps(old['WK'])); KWK = json.loads(json.dumps(old['KWK'])); DSTWK = json.loads(json.dumps(old['DSTWK']))
    PSTAT = json.loads(json.dumps(old['PSTAT'])); HIST = json.loads(json.dumps(old['HIST'])); TOUCH = json.loads(json.dumps(old['TOUCH'])); SNAP = json.loads(json.dumps(old['SNAP']))
    BP = json.loads(json.dumps(old['BASE_PLAYERS']))
    # --- skill players: week N rows
    newrow = {}
    for s, p in pos.items():
        if p in ('K', 'DST'): continue
        r = rows.get(s, {}).get(N)
        if r is None: continue
        sp = snap.get((s, N)); row = wk_row(N, r, sp); newrow[s] = (row, r)
        lst = [x for x in WK.get(s, []) if x[0] != N]; lst.append(row); WK[s] = lst
        ps = PSTAT.setdefault(s, {'s': [0, 0.0] + [0] * 14, 'w': {}})
        ps['w'][str(N)] = [r.opponent_team, r1(r.fantasy_points_ppr)] + pline(r)
        h = [x for x in HIST.get(s, []) if not (x[0] == 2026 and x[1] == N)]; h.append([2026, N, r.opponent_team, r1(r.fantasy_points_ppr), r.team]); HIST[s] = h
    # season lines from every stats row through N (the stored rule)
    for s in PSTAT:
        rs = rows.get(s, {})
        if not rs: continue
        tot = [len(rs), r1(sum(float(r.fantasy_points_ppr) for r in rs.values()))]
        lines = [pline(r) for r in rs.values()]
        tot += [sum(l[i] for l in lines) for i in range(14)]
        PSTAT[s]['s'] = tot
    for s in set(TOUCH) | set(newrow):
        if pos.get(s) in ('K', 'DST') or s not in pos: continue
        rs = rows.get(s, {})
        if not rs: continue
        TOUCH[s] = {'car': int(sum(r.carries for r in rs.values())), 'rec': int(sum(r.receptions for r in rs.values())), 'g': len(rs), 'gApprox': False, 'recEst': False}
    allsnap = collections.defaultdict(list)
    for (s, w), v in snap.items(): allsnap[s].append(v[0])
    for s in set(SNAP) | set(newrow):
        if pos.get(s) in ('K', 'DST') or s not in pos: continue
        rs = rows.get(s, {})
        if not rs and s not in allsnap: continue
        e = dict(SNAP.get(s, {})); e['snap'] = round(sum(allsnap[s]) / len(allsnap[s])) if allsnap[s] else e.get('snap', 0)
        if 'tgt' in e or rs: e['tgt'] = int(sum(r.targets for r in rs.values()))
        SNAP[s] = e
    # --- kickers: week N for everyone who kicked, and weeks FIX_FROM..N-1 rebuilt from each kicker's own row
    # (those weeks had been filled in by team, so a kicker who had moved or was hurt carried another man's points,
    # and they subtracted a point for a missed extra point, which the league does not)
    kfix = []
    for s, p in pos.items():
        if p != 'K': continue
        rs = rows.get(s, {}); e = KWK.setdefault(s, {})
        for w in range(fix_from, N + 1):
            r = rs.get(w); st = e.get(str(w)); v = espn_kicker(r) if r is not None else None
            if v is None:
                if st is not None: kfix.append((s, w, st, None)); del e[str(w)]
            else:
                if w < N and st != v: kfix.append((s, w, st, v))
                e[str(w)] = v
        KWK[s] = {k: e[k] for k in sorted(e, key=int)}
        if not KWK[s]: del KWK[s]
    # --- D/ST: week N, and weeks FIX_FROM..N-1 from the same checked formula
    Dp = dst_points(N); nm = nick_map(); dfix = []
    for (t, w), (v, c) in sorted(Dp.items()):
        e = DSTWK.setdefault(nm[t], {})
        if w == N: e[str(N)] = v
        elif w >= fix_from and e.get(str(w)) != v: dfix.append((nm[t], w, e.get(str(w)), v)); e[str(w)] = v
    for k in DSTWK: DSTWK[k] = {w: DSTWK[k][w] for w in sorted(DSTWK[k], key=int)}
    # --- player pool: points per game and games
    for p in BP:
        s = slug(p[0])
        if p[2] == 'K':
            v = list(KWK.get(s, {}).values())
            if v: p[3] = r1(sum(v) / len(v)); p[4] = len(v)
        elif p[2] == 'DST':
            v = list(DSTWK.get(s, {}).values())
            if v: p[3] = r1(sum(v) / len(v)); p[4] = len(v)
        elif s in newrow:
            pts = newrow[s][0][1]
            p[3] = round((p[3] * p[4] + pts) / (p[4] + 1), 1); p[4] = p[4] + 1
    return dict(WK=WK, KWK=KWK, DSTWK=DSTWK, PSTAT=PSTAT, HIST=HIST, TOUCH=TOUCH, SNAP=SNAP, BASE_PLAYERS=BP), dict(newrow=newrow, kfix=kfix, dfix=dfix, pos=pos, team=team, rows=rows)
NAMES = ('WK', 'KWK', 'DSTWK', 'PSTAT', 'HIST', 'TOUCH', 'SNAP', 'BASE_PLAYERS')
if __name__ == '__main__':
    # python3 core.py N out.json   (the master must still be on week N: its tables run through week N-1)
    N = int(sys.argv[1]); old = {n: sv(n) for n in NAMES}
    new, info = build(N, old, fix_from=N)
    json.dump(new, open(sys.argv[2], 'w'), ensure_ascii=False)
    print('week %d: %d skill rows, %d kickers, %d D/ST written to %s' % (N, len(info['newrow']), sum(1 for v in new['KWK'].values() if str(N) in v), sum(1 for v in new['DSTWK'].values() if str(N) in v), sys.argv[2]))
    for n in NAMES:
        if n != 'BASE_PLAYERS': print('  %-6s entries %d, changed %d' % (n, len(new[n]), sum(1 for k in new[n] if new[n][k] != old[n].get(k))))
