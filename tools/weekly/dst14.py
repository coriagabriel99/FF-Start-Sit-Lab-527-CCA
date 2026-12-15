# final D/ST formula (ESPN standard, checked against 9 ESPN numbers for Week 14 and 295 of 300 stored team-weeks in Weeks 1-10)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from dst import components, pa_tier, ya_tier, nick_map
import collections
def dst_points(N):
    C = components(N); p = pbp()
    offtd = collections.Counter()
    td = p[(p.touchdown == 1) & p.td_team.notna() & (p.td_team != p.posteam) & p.play_type.isin(['pass', 'run', 'qb_kneel', 'qb_spike'])]
    for r in td.itertuples(): offtd[(r.posteam, r.week)] += 1
    out = {}
    for key, c in C.items():
        pa = c['pa'] - 6 * offtd[key]
        out[key] = (float(pa_tier(pa) + c['sacks'] + 2 * c['ints'] + 2 * c['fr'] + 6 * c['ret_pbp'] + 2 * c['saf'] + 2 * c['blk'] + ya_tier(c['ya'])), dict(c, pa_dst=pa))
    return out
if __name__ == '__main__':
    P = dst_points(14); nm = nick_map()
    for (t, w), (v, c) in sorted(P.items()):
        if w == 14: print('%-4s %-18s %5.1f | allowed %2d (counted %2d), yards %3d, sacks %g, interceptions %d, fumbles recovered %d, touchdowns %d, safeties %d, blocks %d, vs %s' % (t, nm[t], v, c['pa'], c['pa_dst'], c['ya'], c['sacks'], c['ints'], c['fr'], c['ret_pbp'], c['saf'], c['blk'], c['opp']))
