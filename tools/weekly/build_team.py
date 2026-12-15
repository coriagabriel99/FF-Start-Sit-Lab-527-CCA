# Team tables rebuilt from nflverse through week N:
#   TEAMWK, TEND, TEND_RAW, TEND_LG, PACE, DEF (+ text), DEF_BY_WEEK entry, DEF_BLITZ
# python3 build_team.py 14                 compare with the stored tables (the master)
# python3 build_team.py 13 older-page.html  the same against an older copy of the page
import sys, os, re, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np

TEAMS = ['ARI', 'ATL', 'BAL', 'BUF', 'CAR', 'CHI', 'CIN', 'CLE', 'DAL', 'DEN', 'DET', 'GB', 'HOU', 'IND', 'JAX', 'KC', 'LAC', 'LAR', 'LV',
         'MIA', 'MIN', 'NE', 'NO', 'NYG', 'NYJ', 'PHI', 'PIT', 'SEA', 'SF', 'TB', 'TEN', 'WAS']


def pct(a, b):
    """whole-number percentage, None when there is nothing to divide by"""
    return int(round(100 * a / b)) if b else None


def parse_def(text):
    return {m.group(1): json.loads(m.group(2)) for m in re.finditer(r'^\s*([A-Z]+):(\[[^\]]*\])', text, re.M)}


def def_text(DEF):
    """the body of `var DEF = {...};` exactly as the master formats it (without `var DEF = ` and the closing `};`)"""
    return '{\n' + ',\n'.join('  %s:[%s]' % (t, ','.join('%.1f' % v for v in DEF[t])) for t in TEAMS)


def order(name):
    """team order of a stored table (TEND and TEND_RAW keep LAR before LAC; the others are alphabetical)"""
    try: ks = [k for k in sv(name) if k in TEAMS]
    except Exception: ks = []
    return ks + [t for t in TEAMS if t not in ks]


def build(N, blitz_all_plays=False):
    p0 = pbp(); p0 = p0[p0.week <= N]
    st = stats(); st = st[st.week <= N].copy()
    tm = teamstats(); tm = tm[tm.week <= N]
    sn = snaps(); sn = sn[sn.week <= N]
    g = games(); g = g[g.week <= N]
    out = {}

    # ---- TEAMWK[team][week] = [running-back carries, targets to anyone but a quarterback, offensive snaps,
    #                             team carries, pass attempts, completions]
    #      columns 1-2 count running backs / RB+WR+TE only (dpos below)
    gs, pf_ = idmaps(); ppos = {slug(x[0]): x[2] for x in pool()}
    st['ppos'] = st.player_id.map(gs).map(ppos)
    st['dpos'] = st.ppos.where(st.ppos.notna(), st.position_group)     # the pool's position when he is in the pool, else the nflverse group (fullbacks are RB)
    rb = st[st.dpos == 'RB'].groupby(['team', 'week']).carries.sum().to_dict()
    tg = st[st.dpos.isin(['RB', 'WR', 'TE'])].groupby(['team', 'week']).targets.sum().to_dict()
    mx = sn.groupby(['team', 'week']).offense_snaps.max().to_dict()                                 # most offensive snaps by one player = the team's snaps
    TW = {t: {} for t in order('TEAMWK')}
    for r in tm.sort_values('week').itertuples():
        k = (r.team, int(r.week))
        TW[r.team][str(int(r.week))] = [int(rb.get(k, 0)), int(tg.get(k, 0)), int(mx.get(k, 0)), int(r.carries), int(r.attempts), int(r.completions)]
    out['TEAMWK'] = TW
    out['TEAMWK_WEEK'] = {t: TW[t][str(N)] for t in TEAMS if str(N) in TW[t]}

    # ---- TEND_RAW / TEND: run and pass plays (play_type run or pass; penalties, kneels and spikes are not counted)
    p = p0[p0.play_type.isin(['run', 'pass'])]
    sd = p.score_differential
    sit = {'all': sd.notna() | sd.isna(), 'neutral': (sd.abs() <= 7) & (p.qtr <= 3), 'up14': sd >= 14, 'up7': (sd >= 7) & (sd < 14),
           'down14': sd <= -14, 'q4lead': (p.qtr == 4) & (sd > 0)}
    cnt = {k: (p[f].groupby('posteam').qb_dropback.sum().to_dict(), p[f].groupby('posteam').size().to_dict()) for k, f in sit.items()}
    pp, rr = p[p.play_type == 'pass'], p[p.play_type == 'run']
    pyd, ryd = pp.groupby('posteam').yards_gained.sum().to_dict(), rr.groupby('posteam').yards_gained.sum().to_dict()
    npass, nrun = pp.groupby('posteam').size().to_dict(), rr.groupby('posteam').size().to_dict()
    gp = p.groupby('posteam').game_id.nunique().to_dict()
    f1 = p[p.down == 1]; rz = p[p.yardline_100 <= 20]
    f1n, f1p = f1.groupby('posteam').size().to_dict(), f1.groupby('posteam').qb_dropback.sum().to_dict()
    rzn, rzp = rz.groupby('posteam').size().to_dict(), rz.groupby('posteam').qb_dropback.sum().to_dict()
    shot, nohud = p[p.shotgun == 1].groupby('posteam').size().to_dict(), p[p.no_huddle == 1].groupby('posteam').size().to_dict()
    pf, pa = {}, {}
    for r in g.itertuples():
        if r.home_score != r.home_score or r.away_score != r.away_score: continue
        pf.setdefault(r.home_team, []).append(r.home_score); pa.setdefault(r.home_team, []).append(r.away_score)
        pf.setdefault(r.away_team, []).append(r.away_score); pa.setdefault(r.away_team, []).append(r.home_score)
    RAW, TEND = {}, {}
    for t in order('TEND'):
        c = lambda k: [int(cnt[k][0].get(t, 0)), int(cnt[k][1].get(t, 0))]
        G = int(gp[t]); a = c('all'); PY, RY = int(pyd.get(t, 0)), int(ryd.get(t, 0))
        RAW[t] = {'all': a, 'neutral': c('neutral'), 'up14': c('up14'), 'down14': c('down14'), 'q4lead': c('q4lead'), 'passYds': PY, 'rushYds': RY, 'g': G}
        s = lambda k: {'n': c(k)[1], 'pass': pct(c(k)[0], c(k)[1])}
        TEND[t] = {'g': G, 'plays': round(a[1] / G, 1), 'pass': pct(a[0], a[1]), 'neutral': pct(*c('neutral')),
                   'up14': s('up14'), 'up7': s('up7'), 'down14': s('down14'), 'q4lead': s('q4lead'),
                   'first': pct(f1p.get(t, 0), f1n.get(t, 0)), 'rz': pct(rzp.get(t, 0), rzn.get(t, 0)),
                   'ypg': round((PY + RY) / G, 1), 'pypg': round(PY / G, 1), 'rypg': round(RY / G, 1),
                   'ypp': round((PY + RY) / a[1], 2), 'ypa': round(PY / npass[t], 1), 'ypc': round(RY / nrun[t], 2),
                   'shotgun': pct(shot.get(t, 0), a[1]), 'nohuddle': pct(nohud.get(t, 0), a[1]),
                   'ppg': round(sum(pf[t]) / len(pf[t]), 1), 'pa': round(sum(pa[t]) / len(pa[t]), 1),
                   'lead14share': pct(c('up14')[1], a[1]) or 0, 'trail14share': pct(c('down14')[1], a[1]) or 0}
    out['TEND_RAW'], out['TEND'] = RAW, TEND

    # ---- TEND_LG: league-wide rates from the summed counts; yards and plays per game as the average of the 32 rounded team values
    tot = lambda k: (sum(RAW[t][k][0] for t in TEAMS), sum(RAW[t][k][1] for t in TEAMS))
    out['TEND_LG'] = {'pass': pct(*tot('all')), 'neutral': pct(*tot('neutral')), 'up14': pct(*tot('up14')), 'down14': pct(*tot('down14')), 'q4lead': pct(*tot('q4lead')),
                      'ypg': round(round(sum(TEND[t]['ypg'] for t in TEAMS), 1) / 32, 1),      # average of the 32 rounded team values
                      'plays': round(round(sum(TEND[t]['plays'] for t in TEAMS), 1) / 32, 1)}

    # ---- PACE: plays = run/pass plays without two-point tries, per game (offense) and faced (defense);
    #            sec = average seconds from snap to snap inside a drive, score within 7 in quarters 1-3, gaps of 5 to 60 seconds only
    q = p[p.down.notna()].sort_values(['game_id', 'play_id']).copy()
    on, df = q.groupby('posteam').size().to_dict(), q.groupby('defteam').size().to_dict()
    q['dt'] = q.groupby(['game_id', 'fixed_drive']).game_seconds_remaining.shift(1) - q.game_seconds_remaining
    y = q[(q.score_differential.abs() <= 7) & (q.qtr <= 3) & (q.dt >= 5) & (q.dt <= 60)]
    sec = y.groupby('posteam').dt.mean().to_dict()
    out['PACE'] = {t: {'sec': round(float(sec[t]), 1), 'plays': round(on[t] / RAW[t]['g'], 1), 'faced': round(df[t] / RAW[t]['g'], 1)} for t in order('PACE')}

    # ---- DEF: PPR points (4-point passing touchdowns) allowed per game to QB, RB, WR, TE.
    #      A player's position is the pool's when he is in the pool, otherwise the nflverse position group (fullbacks count as RB).
    games_def = st.groupby('opponent_team').game_id.nunique().to_dict()
    # The half-way cases (a total that divides to x.x5) follow the stored table only with numpy's own sum over the
    # rows in the stats file's order, then Python's round: 128 of 128 at N=13 and N=12.
    dx = st[st.dpos.isin(['QB', 'RB', 'WR', 'TE'])]
    allowed = {k: float(v.to_numpy().sum()) for k, v in dx.groupby(['opponent_team', 'dpos'], sort=False).fantasy_points_ppr}
    DEF = {t: [round(allowed.get((t, pos), 0.0) / games_def[t], 1) for pos in ('QB', 'RB', 'WR', 'TE')] for t in TEAMS}
    out['DEF'] = DEF
    out['DEF_TEXT'] = def_text(DEF)
    out['DEF_BY_WEEK_ENTRY'] = {t: list(DEF[t]) for t in TEAMS}       # goes in as DEF_BY_WEEK[str(N + 1)]

    # ---- DEF_BLITZ: pass plays (play_type pass) against the defense; share with five or more pass rushers in the FTN charting,
    #      stored under both names. Only charted plays count here. (The stored table divided by ALL pass plays, charted or not,
    #      which understated the two teams whose Monday game was not charted yet; blitz_all_plays=True repeats that.)
    f = ftn()
    m = p0[p0.play_type == 'pass'].merge(f[['nflverse_game_id', 'nflverse_play_id', 'n_pass_rushers', 'n_blitzers']], left_on=['game_id', 'play_id'],
                                         right_on=['nflverse_game_id', 'nflverse_play_id'], how='left' if blitz_all_plays else 'inner')
    n = m.groupby('defteam').size().to_dict(); five = m[m.n_pass_rushers >= 5].groupby('defteam').size().to_dict()
    out['DEF_BLITZ'] = {t: {'n': int(n[t]), 'blitz': round(100 * five.get(t, 0) / n[t], 1), 'five': round(100 * five.get(t, 0) / n[t], 1)} for t in order('DEF_BLITZ')}
    out['FTN_GAMES_MISSING'] = sorted(set(p0.game_id.unique()) - set(f.nflverse_game_id.unique()))
    out['TEND_RAW'] = {t: RAW[t] for t in order('TEND_RAW')}
    return out


def leaves(a, b, path=''):
    """yield (path, stored, rebuilt) for every number/leaf of two nested structures"""
    if isinstance(a, dict):
        for k in a: yield from leaves(a[k], b.get(k) if isinstance(b, dict) else None, path + '/' + str(k))
    elif isinstance(a, list):
        for i, v in enumerate(a): yield from leaves(v, b[i] if isinstance(b, list) and i < len(b) else None, path + '/' + str(i))
    else:
        yield path, a, b


if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 13
    path = sys.argv[2] if len(sys.argv) > 2 else None
    o = build(N)
    S = stored(path)
    print('build(%d) against %s' % (N, path or 'the master'))
    for name in ('TEND_RAW', 'TEND', 'TEND_LG', 'PACE', 'DEF_BLITZ'):
        old = val(S[name]); L = list(leaves(old, o[name])); same = sum(1 for _, a, b in L if a == b and type(a) == type(b))
        print('  %-10s %4d of %4d numbers identical; whole-table text identical: %s' % (name, same, len(L), json.dumps(o[name], separators=(',', ':')) == S[name]))
        for pth, a, b in [x for x in L if not (x[1] == x[2] and type(x[1]) == type(x[2]))][:6]: print('      %s stored %r rebuilt %r' % (pth, a, b))
    old = parse_def(S['DEF']); L = list(leaves(old, o['DEF'])); same = sum(1 for _, a, b in L if a == b)
    print('  %-10s %4d of %4d numbers identical; text identical: %s' % ('DEF', same, len(L), o['DEF_TEXT'] == S['DEF']))
    for x in [x for x in L if x[1] != x[2]][:6]: print('      %s stored %r rebuilt %r' % x)
    dbw = val(S['DEF_BY_WEEK'])
    print('  DEF_BY_WEEK: last stored key %s equals stored DEF: %s; rebuilt entry equals it: %s' % (list(dbw)[-1], dbw[list(dbw)[-1]] == old, o['DEF_BY_WEEK_ENTRY'] == dbw[list(dbw)[-1]]))
    old = val(S['TEAMWK']); L = list(leaves(old, o['TEAMWK'])); same = sum(1 for _, a, b in L if a == b)
    print('  %-10s %4d of %4d numbers identical over all weeks' % ('TEAMWK', same, len(L)))
    for w in range(max(1, N - 2), N + 1):
        rows = [(t, old[t][str(w)], o['TEAMWK'][t].get(str(w))) for t in old if str(w) in old[t]]
        print('      week %d: %d of %d team rows identical %s' % (w, sum(1 for r in rows if r[1] == r[2]), len(rows), [r for r in rows if r[1] != r[2]][:3]))
    print('  charting file lacks:', o['FTN_GAMES_MISSING'])
