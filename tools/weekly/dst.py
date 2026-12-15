# D/ST fantasy points per team-week from nflverse team stats + play-by-play
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import collections
NICK = None
def nick_map():
    return {p[1]: slug(p[0]) for p in pool() if p[2] == 'DST'}
def pa_tier(pa):
    return 5 if pa == 0 else 4 if pa <= 6 else 3 if pa <= 13 else 1 if pa <= 17 else 0 if pa <= 27 else -1 if pa <= 34 else -3 if pa <= 45 else -5
def ya_tier(y):
    return 5 if y < 100 else 3 if y < 200 else 2 if y < 300 else 0 if y < 350 else -1 if y < 400 else -3 if y < 450 else -5 if y < 500 else -6 if y < 550 else -7
def components(N):
    tm = teamstats().fillna(0); g = games(); p = pbp()
    out = {}
    score = {}
    for r in g.itertuples():
        if pd.isna(r.home_score): continue
        score[(r.home_team, r.week)] = (r.away_score, r.away_team); score[(r.away_team, r.week)] = (r.home_score, r.home_team)
    # points allowed by the defense only is not ESPN's rule; ESPN uses all points allowed
    off = {(r.team, r.week): r for r in tm.itertuples()}
    # return touchdowns from the play-by-play: td_team scores while not in possession, or on a kick/punt return
    ret = collections.Counter(); 
    td = p[(p.touchdown == 1) & p.td_team.notna()]
    for r in td.itertuples():
        if r.td_team != r.posteam or r.play_type in ('kickoff', 'punt') and r.td_team != r.posteam:
            ret[(r.td_team, r.week)] += 1
    # kickoff / punt return TD by the receiving team: on kickoffs posteam is the receiving team in nflverse
    kr = p[(p.touchdown == 1) & (p.return_touchdown == 1)]
    rt = collections.Counter((r.td_team, r.week) for r in kr.itertuples())
    yards = {}
    for (gid, team), d in p[p.play_type.isin(['pass', 'run', 'qb_kneel', 'qb_spike']) | (p.sack == 1)].groupby(['game_id', 'posteam']):
        w = int(d.week.iloc[0]); opp = d.defteam.iloc[0]
        yards[(opp, w)] = float(d.yards_gained.sum())
    for (team, w), r in off.items():
        if w > N or (team, w) not in score: continue
        pa, opp = score[(team, w)]
        o = off.get((opp, w))
        out[(team, w)] = dict(pa=int(pa), opp=opp, sacks=float(r.def_sacks), ints=int(r.def_interceptions), fr=int(r.fumble_recovery_opp), dtd=int(r.def_tds), sttd=int(r.special_teams_tds), frtd=int(r.fumble_recovery_tds),
                              saf=int(r.def_safeties), blk=int(r.def_punt_blocks + r.def_fg_blocks + r.def_pat_blocks), ret_pbp=int(max(ret[(team, w)], rt[(team, w)])), ya=yards.get((team, w), 0),
                              opp_sacked=float(o.sacks_suffered) if o is not None else None, opp_int=int(o.passing_interceptions) if o is not None else None, opp_fl=int(o.fumbles_lost_total) if o is not None else None)
    return out
def points(c, yards=False, td='stat'):
    t = c['dtd'] + c['sttd'] if td == 'stat' else c['ret_pbp']
    v = pa_tier(c['pa']) + c['sacks'] + 2 * c['ints'] + 2 * c['fr'] + 6 * t + 2 * c['saf'] + 2 * c['blk']
    if yards: v += ya_tier(c['ya'])
    return float(v)
if __name__ == '__main__':
    C = components(14); nm = nick_map(); DW = sv('DSTWK')
    espn = {'TB': 9.0, 'CHI': -1.0, 'SEA': 17.0, 'CLE': 8.0, 'DEN': 3.0, 'SF': 11.0, 'HOU': 5.0, 'CAR': 3.0, 'MIN': 13.0}
    for label, kw in (('no yards, TDs from team stats', dict()), ('no yards, TDs from play-by-play', dict(td='pbp')), ('with yards tiers', dict(yards=True)), ('with yards, pbp TDs', dict(yards=True, td='pbp'))):
        n = same = 0; byw = collections.defaultdict(lambda: [0, 0])
        for t, sl in nm.items():
            for w, v in DW.get(sl, {}).items():
                c = C.get((t, int(w)))
                if c is None: continue
                n += 1; ok = points(c, **kw) == v; same += ok; byw[int(w)][0] += 1; byw[int(w)][1] += ok
        e = sum(1 for t, v in espn.items() if points(C[(t, 14)], **kw) == v)
        print('%-34s stored weeks 1-13: %d of %d identical; ESPN week 14: %d of 9 | by week %s' % (label, same, n, e, {w: '%d/%d' % (b[1], b[0]) for w, b in sorted(byw.items())}))
    for t, v in espn.items():
        c = C[(t, 14)]; print('  %-4s ESPN %5.1f | no-yards %5.1f with-yards %5.1f | %s' % (t, v, points(c), points(c, yards=True), c))
