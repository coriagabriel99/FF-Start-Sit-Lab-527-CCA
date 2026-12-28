# D/ST points for this week's finished games, written into ACTUAL (the rule of dst14.py, checked against ESPN).
#
#   WEEKLY_DATA=<folder> python3 tools/weekly/dst_actual.py          # self-check, then write
#   WEEKLY_DATA=<folder> python3 tools/weekly/dst_actual.py --dry    # only print
#
# The folder needs today's play_by_play_2026.csv.gz, stats_team_week_2026.csv and games.csv from nflverse
# (delete an old pbp.pkl beside them first: common.py reads the pickle if it is there).
# Self-check: the last three stored weeks are rebuilt the same way and must equal DSTWK; if not, nothing is written.
# A game counts only when its final score here equals the one the page stores in SCORES (written by tools/actuals.py).
# tools/actuals.py keeps these rows when it runs again. Not part of the morning update.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from dst14 import dst_points
from dst import nick_map

def main():
    dry = '--dry' in sys.argv
    week = int(re.search(r'^var BASE_WEEK = (\d+);', open(setvar.MASTER, encoding='utf-8').read(), re.M).group(1))
    P = dst_points(week); nm = nick_map(); DW = sv('DSTWK'); SC = sv('SCORES').get(str(week), {}); old = sv('ACTUAL')
    ok = True
    for w in (week - 3, week - 2, week - 1):
        n = same = 0
        for t, sl in nm.items():
            if str(w) not in DW.get(sl, {}): continue
            n += 1; v = P.get((t, w), (None,))[0]; same += v == DW[sl][str(w)]
            if v != DW[sl][str(w)]: print('  Week %d %s: rebuilt %s, stored %s' % (w, t, v, DW[sl][str(w)]))
        print('dst_actual: self-check on Week %d: %d of %d identical to DSTWK' % (w, same, n)); ok = ok and n >= 26 and same == n
    if not ok: sys.exit('dst_actual: self-check FAILED, nothing written')
    g = games(); new = {}
    for r in g[g.week == week].itertuples():
        if pd.isna(r.home_score): continue
        s = SC.get(r.home_team)
        if not s or s[:2] != [int(r.away_score), int(r.home_score)]:
            print('dst_actual: %s at %s is final here but not in SCORES with the same score; left alone' % (r.away_team, r.home_team)); continue
        for t, opp, pa in ((r.home_team, r.away_team, int(r.away_score)), (r.away_team, r.home_team, int(r.home_score))):
            if (t, week) not in P: print('dst_actual: no team row yet for %s; left alone' % t); continue
            v, c = P[(t, week)]
            assert c['opp'] == opp and c['pa'] == pa, (t, c)
            new[nm[t]] = [week, v, 0, 0, 0, opp, 0, None, t]
            print('  %-4s %-18s %5.1f | allowed %2d (counted %2d), yards %3d, sacks %g, interceptions %d, fumbles recovered %d, return touchdowns %d, safeties %d, blocks %d, vs %s'
                  % (t, nm[t], v, c['pa'], c['pa_dst'], c['ya'], c['sacks'], c['ints'], c['fr'], c['ret_pbp'], c['saf'], c['blk'], opp))
    added = sorted(s for s in new if s not in old); changed = sorted(s for s in new if s in old and old[s] != new[s])
    for s in changed: print('  changed %-18s %s -> %s points' % (s, old[s][1], new[s][1]))
    print('dst_actual: Week %d, %d D/ST rows: %d new, %d changed' % (week, len(new), len(added), len(changed)))
    if dry or not (added or changed): print('dst_actual: nothing written'); return
    merged = dict(old); merged.update(new)
    setvar.put('ACTUAL', merged)

if __name__ == '__main__':
    main()
