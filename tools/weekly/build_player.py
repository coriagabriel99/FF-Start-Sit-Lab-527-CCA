"""Season tables GT, RZW, TEAMRZ, RZR, YAC and SPLITS rebuilt from the nflverse files.

    from build_player import build
    t = build(14)        # {'GT':…, 'RZW':…, 'TEAMRZ':…, 'RZR':…, 'YAC':…, 'SPLITS':…}, weeks 1..14 only

The stored tables were added to week by week under rules that changed twice, so three of the
builders switch rule by week (the constants below).  Every week from 14 on follows the newest rule.
Checked against the stored tables: python3 build_player.py
"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from rows import player_rows

RZ_OLD_THROUGH = 10      # RZW / TEAMRZ: two-point tries left out, team targets = throws (no sacks, no spikes)
GT_VEGAS_THROUGH = 10    # GT: win probability with the point spread (vegas_wp); later weeks use wp
SPLIT_RAW_THROUGH = 12   # SPLITS: raw roof / surface fields; later weeks count an open roof as a dome and fill a missing surface
_f = lambda v: 0.0 if v != v else float(v)

# ---------------------------------------------------------------- GT
def play_points(N):
    """One row per (pool player, play): the PPR points he scored on that play, whether the play was in
    garbage time, and whether the play gives him an entry for the week.
    Left out, as in the stored table: kneel-downs, two-point tries, lateral yards, fumbles on kick returns."""
    p = pbp(); gsis, pfr = idmaps(); q = p[p.week <= N]; recs = []
    for x in q.itertuples():
        if x.two_point_attempt == 1 or x.qb_kneel == 1: continue
        pts = collections.defaultdict(float); role = set()
        ps, ru, re = gsis.get(x.passer_player_id), gsis.get(x.rusher_player_id), gsis.get(x.receiver_player_id)
        if ps: pts[ps] += 0.04 * _f(x.passing_yards) + 4 * (x.pass_touchdown == 1) - 2 * (x.interception == 1); role.add(ps)
        if ru: pts[ru] += 0.1 * _f(x.rushing_yards) + 6 * (x.rush_touchdown == 1); role.add(ru)
        if re:
            pts[re] += (1 if x.complete_pass == 1 else 0) + 0.1 * _f(x.receiving_yards) + 6 * (x.pass_touchdown == 1)
            if x.complete_pass == 1: role.add(re)
        if x.fumble_lost == 1 and x.play_type in ('run', 'pass') and isinstance(x.fumbled_1_player_id, str):
            fs = gsis.get(x.fumbled_1_player_id)
            if fs and code(x.fumbled_1_team) == x.posteam: pts[fs] -= 2
        w = int(x.week); wpv = x.vegas_wp if w <= GT_VEGAS_THROUGH else x.wp
        garbage = bool(x.qtr >= 3 and (wpv >= 0.95 or wpv <= 0.05))
        for s, v in pts.items():
            # weeks 1-10: a play that scored something; later weeks: any pass thrown, carry or catch
            recs.append((s, w, garbage, v, (v != 0) if w <= GT_VEGAS_THROUGH else (s in role)))
    return pd.DataFrame(recs, columns=['slug', 'week', 'garbage', 'pts', 'entry'])
def build_gt(N, rows=None, pos=None):
    """{slug: [[week, points in garbage time, the rest], …]}, both parts added up play by play.
    Garbage time = second half with the offense's win probability at 95% or more, or 5% or less."""
    if rows is None: pos, team, rows, snap = player_rows(N)
    pp = play_points(N)
    g = pp[pp.garbage].groupby(['slug', 'week']).pts.sum().to_dict(); o = pp[~pp.garbage].groupby(['slug', 'week']).pts.sum().to_dict()
    out = {}
    for s, w in sorted(set(zip(pp[pp.entry].slug, pp[pp.entry].week))):
        if pos.get(s) in ('K', 'DST'): continue
        r = rows.get(s, {}).get(w)
        if w <= GT_VEGAS_THROUGH and r is not None and r.position == 'FB': continue     # fullbacks were not in the early weeks
        out.setdefault(s, []).append([w, round(g.get((s, w), 0.0) + 1e-9, 1) + 0.0, round(o.get((s, w), 0.0) + 1e-9, 1) + 0.0])
    return out

# ---------------------------------------------------------------- RZW / TEAMRZ
def build_rz(N):
    """RZW {slug: {week: [carries, targets, catches]}} and TEAMRZ {team: {week: […]}}, plays snapped at the 20 or closer."""
    p = pbp(); gsis, pfr = idmaps(); q = p[(p.week <= N) & (p.yardline_100 <= 20)]
    pl = {}; tm = {}
    # rows with nothing in them, as stored: through week 10 a team has a row when it snapped any play at the 20 or closer
    # (an extra point is snapped at the 15); from week 11 every one of the 32 teams has a row, a team on bye included
    teams = sorted(set(games().home_team))
    for w in range(RZ_OLD_THROUGH + 1, N + 1):
        for t in teams: tm.setdefault(t, {})[str(w)] = [0, 0, 0]
    for x in q[(q.week <= RZ_OLD_THROUGH) & q.posteam.notna()][['posteam', 'week']].drop_duplicates().itertuples(): tm.setdefault(x.posteam, {})[str(int(x.week))] = [0, 0, 0]
    def add(d, k, w, i): d.setdefault(k, {}).setdefault(str(w), [0, 0, 0])[i] += 1
    for x in q.itertuples():
        w = int(x.week); old = w <= RZ_OLD_THROUGH; two = x.two_point_attempt == 1
        if x.rush_attempt == 1 and x.qb_scramble != 1 and x.qb_kneel != 1 and not (old and two):
            add(tm, x.posteam, w, 0); s = gsis.get(x.rusher_player_id)
            if s: add(pl, s, w, 0)
        if x.pass_attempt == 1 and isinstance(x.receiver_player_id, str) and not (old and two):
            s = gsis.get(x.receiver_player_id)
            if s:
                add(pl, s, w, 1)
                if x.complete_pass == 1: add(pl, s, w, 2)
        team_target = (x.pass_attempt == 1 and x.sack != 1 and not two and x.qb_spike != 1) if old else x.play_type == 'pass'
        if team_target: add(tm, x.posteam, w, 1)
        if x.complete_pass == 1: add(tm, x.posteam, w, 2)
    order = lambda d: {k: {w: d[k][w] for w in sorted(d[k], key=int)} for k in sorted(d)}
    return order(pl), order(tm)

# ---------------------------------------------------------------- RZR
def build_rzr(N):
    """{slug: [carries inside the 20, touchdowns, share of the team's %, carries inside the 5, touchdowns, share %]}.
    Designed runs only (no scrambles, no kneel-downs).  The team is the one he has the most of those carries for."""
    p = pbp(); gsis, pfr = idmaps()
    q = p[(p.week <= N) & (p.rush_attempt == 1) & (p.qb_scramble != 1) & (p.qb_kneel != 1) & (p.yardline_100 <= 20)]
    tm20 = collections.Counter(); tm5 = collections.Counter(); pl = {}; played_for = collections.defaultdict(collections.Counter)
    for x in q.itertuples():
        tm20[x.posteam] += 1
        if x.yardline_100 <= 5: tm5[x.posteam] += 1
        s = gsis.get(x.rusher_player_id)
        if not s: continue
        d = pl.setdefault(s, [0, 0, 0, 0]); d[0] += 1; d[1] += int(x.rush_touchdown == 1)
        if x.yardline_100 <= 5: d[2] += 1; d[3] += int(x.rush_touchdown == 1)
        played_for[s][x.posteam] += 1
    out = {}
    for s, d in pl.items():
        t = played_for[s].most_common(1)[0][0]; t20, t5 = tm20[t], tm5[t]
        out[s] = [d[0], d[1], round(100 * d[0] / t20, 1) if t20 else 0.0, d[2], d[3], round(100 * d[2] / t5, 1) if t5 else 0.0]
    return out

# ---------------------------------------------------------------- YAC
def build_yac(N, rows=None, pos=None):
    """Running backs, receivers and tight ends with 5 or more targets: season catches, targets, yards, yards after the catch, air yards."""
    if rows is None: pos, team, rows, snap = player_rows(N)
    out = {}
    for s, rs in rows.items():
        if pos[s] not in ('RB', 'WR', 'TE'): continue
        ws = sorted(w for w in rs if w <= N)
        rec = int(sum(rs[w].receptions for w in ws)); tgt = int(sum(rs[w].targets for w in ws)); yds = int(sum(rs[w].receiving_yards for w in ws))
        yac = int(sum(rs[w].receiving_yards_after_catch for w in ws)); air = int(sum(rs[w].receiving_air_yards for w in ws))
        if tgt < 5: continue
        last = [round(float(rs[w].receiving_yards_after_catch) / float(rs[w].receptions), 1) if rs[w].receptions > 0 else None for w in ws[-3:]]
        out[s] = {'rec': rec, 'tgt': tgt, 'yds': yds, 'yac': yac, 'air': air, 'yac_rec': round(yac / rec, 1) if rec else 0.0, 'adot': round(air / tgt, 1) if tgt else 0.0,
                  'yac_share': round(100 * yac / yds) if yds else 0, 'last3': last}
    return out

# ---------------------------------------------------------------- SPLITS
def stadium_surface():
    allg = pd.read_csv(D + 'games.csv', low_memory=False); m = {}
    for r in allg[allg.season >= 2025].itertuples():
        if isinstance(r.surface, str) and r.surface.strip():
            m.setdefault(r.stadium_id, collections.Counter())[r.surface.strip()] += (10 if r.season == 2026 else 1)
    return {k: v.most_common(1)[0][0] for k, v in m.items()}
def game_info(N):
    g = games(); surf_by = stadium_surface(); info = {}
    for r in g[g.week <= N].itertuples():
        raw = r.surface.strip() if isinstance(r.surface, str) and r.surface.strip() else None
        if r.week <= SPLIT_RAW_THROUGH: grass = raw == 'grass'; dome = r.roof in ('dome', 'closed')
        else: grass = (raw or surf_by.get(r.stadium_id)) == 'grass'; dome = r.roof in ('dome', 'closed', 'open')
        prime = r.weekday != 'Sunday' or int(str(r.gametime).split(':')[0]) >= 19
        info[r.game_id] = (r.home_team, dome, grass, prime)
    return info
def build_splits(N, rows=None, pos=None):
    """{slug: {home, away, dome, outdoor, grass, turf, prime, day: [games, PPR points]}} over the games with a line in the stats file."""
    if rows is None: pos, team, rows, snap = player_rows(N)
    info = game_info(N); out = {}
    for s, rs in rows.items():
        if pos[s] in ('K', 'DST'): continue
        d = {k: [0, 0.0] for k in ('home', 'away', 'dome', 'outdoor', 'grass', 'turf', 'prime', 'day')}
        for w, r in sorted(rs.items()):
            if w > N: continue
            home, dome, grass, prime = info[r.game_id]; pts = float(r.fantasy_points_ppr)
            for k in ('home' if r.team == home else 'away', 'dome' if dome else 'outdoor', 'grass' if grass else 'turf', 'prime' if prime else 'day'):
                d[k][0] += 1; d[k][1] += pts
        out[s] = {k: [v[0], round(v[1] + 1e-9, 1) + 0.0] for k, v in d.items()}
    return out

def like(new, old):
    """Same keys in the stored table's order, new keys after them."""
    return {**{k: new[k] for k in old if k in new}, **{k: new[k] for k in new if k not in old}}
def build(N, order_from=None):
    """All six tables through week N.  Keys follow the order of the stored tables (order_from: a page file; default the Week 14 page)."""
    pos, team, rows, snap = player_rows(N)
    rzw, teamrz = build_rz(N)
    out = {'GT': build_gt(N, rows, pos), 'RZW': rzw, 'TEAMRZ': teamrz, 'RZR': build_rzr(N), 'YAC': build_yac(N, rows, pos), 'SPLITS': build_splits(N, rows, pos)}
    return {k: like(v, sv(k, order_from)) for k, v in out.items()}
def text(v): return json.dumps(v, separators=(',', ':'))

if __name__ == '__main__':
    # python3 build_player.py N [older copy of the page]: rebuild through week N and compare with the stored tables
    for N, path in ((int(sys.argv[1]) if len(sys.argv) > 1 else 14, sys.argv[2] if len(sys.argv) > 2 else None),):
        new = build(N, path)
        for name in ('GT', 'RZW', 'TEAMRZ', 'RZR', 'YAC', 'SPLITS'):
            old = sv(name, path)
            cmp_dict('%s N=%d' % (name, N), new[name], old, show=0)
            raw = stored(path)[name].strip().rstrip(';')
            print('     text identical to the stored line: %s' % (text(new[name]) == raw))
            if name in ('GT', 'RZW', 'TEAMRZ'):          # entry by entry as well
                n = same = 0; byw = collections.Counter()
                for k in old:
                    a = {r[0]: r for r in old[k]} if name == 'GT' else old[k]; b = ({r[0]: r for r in new[name].get(k, [])} if name == 'GT' else new[name].get(k, {}))
                    for w in set(a) | set(b):
                        n += 1; same += a.get(w) == b.get(w); byw[int(w)] += a.get(w) != b.get(w)
                print('     entries: %d of %d identical (%.1f%%); misses by week %s' % (same, n, 100 * same / n, dict(sorted((k, v) for k, v in byw.items() if v))))
