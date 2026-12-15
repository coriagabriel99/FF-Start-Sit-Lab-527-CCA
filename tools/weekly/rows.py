# player_rows(N): every pool player's stat rows and snaps through week N. Run as a script it rebuilds WK and KWK and compares them with the stored tables.
# (kicker_points here is the OLD rule, kept for that comparison; the league's rule is espn_kicker in week_points.py.)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import math
def kicker_points(r, pat_miss=True):
    v = (3 * r.fg_made + r.fg_made_40_49 + 2 * (r.fg_made_50_59 + r.fg_made_60_) + r.pat_made - r.fg_missed - r.fg_blocked)
    if pat_miss: v -= (r.pat_missed + r.pat_blocked)
    return v
def player_rows(N):
    """{slug: {week: dict}} for pool players from the stats and snap files, weeks 1..N."""
    bp = pool(); pos = {slug(p[0]): p[2] for p in bp}; team = {slug(p[0]): p[1] for p in bp}
    gsis, pfr = idmaps(); st = stats().fillna(0); sn = snaps()
    by_name = {(slug(p[0]), p[1]): slug(p[0]) for p in bp}
    snap = {}
    for r in sn.itertuples():
        s = pfr.get(r.pfr_player_id) or by_name.get((slug(r.player), r.team))
        if s and r.week <= N: snap[(s, r.week)] = (round(float(r.offense_pct or 0) * 100), int(r.offense_snaps), r.team, r.opponent)
    out = {}
    for r in st[st.week <= N].itertuples():
        s = gsis.get(r.player_id)
        if not s or pos.get(s) == 'DST': continue
        out.setdefault(s, {})[int(r.week)] = r
    return pos, team, out, snap
if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 13
    pos, team, rows, snap = player_rows(N)
    WK = sv('WK'); KWK = sv('KWK')
    new = {}
    for s in WK:
        lst = []
        for w in range(1, N + 1):
            r = rows.get(s, {}).get(w); sp = snap.get((s, w))
            if r is not None and pos[s] != 'K':
                lst.append([w, round(float(r.fantasy_points_ppr) + 1e-9, 2), int(r.carries), int(r.receptions), int(r.targets), r.opponent_team, int(r.passing_tds), sp[0] if sp else None, sp[1] if sp else None])
            elif sp is not None and pos[s] != 'K':
                lst.append([w, 0.0, 0, 0, 0, sp[3], 0, sp[0], sp[1]])
        new[s] = lst
    # compare row by row
    n = same = 0; diffs = []
    for s in WK:
        a = {r[0]: r for r in WK[s]}; b = {r[0]: r for r in new[s]}
        for w in sorted(set(a) | set(b)):
            n += 1
            if a.get(w) == b.get(w): same += 1
            else: diffs.append((s, w, a.get(w), b.get(w)))
    print('WK rows: %d of %d identical' % (same, n))
    import collections
    print('  by week:', dict(collections.Counter(d[1] for d in diffs)))
    kinds = collections.Counter('stored only' if d[3] is None else 'rebuilt only' if d[2] is None else 'pts' if d[2][1] != d[3][1] else 'snap' if d[2][7:] != d[3][7:] else 'other' for d in diffs); print('  kinds:', dict(kinds))
    for d in diffs[:14]: print('  ', d)
    kn = ksame = 0; kd = []
    for s in KWK:
        for w, v in KWK[s].items():
            r = rows.get(s, {}).get(int(w)); kn += 1
            c = kicker_points(r) if r is not None else None
            if c == v: ksame += 1
            else: kd.append((s, w, v, c, kicker_points(r, False) if r is not None else None))
    print('KWK: %d of %d identical' % (ksame, kn)); print('  ', kd[:14])
    missing = [(s, w) for s in KWK for w in rows.get(s, {}) if str(w) not in KWK[s]]; print('  kicker weeks in stats but not stored:', missing[:10])
