# Shared loaders for the weekly rebuild (see CLAUDE.md, "The weekly routine").
# WEEKLY_DATA = folder holding the downloaded nflverse files (default: tools/data/nflverse/, which git ignores).
import sys, re, json, os, csv
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setvar
from cmpvars import grab, val
D = os.path.join(os.environ.get('WEEKLY_DATA') or ROOT + '/tools/data/nflverse', '')
TEAM = {'LA': 'LAR'}
def code(t): return TEAM.get(t, t)
def slug(s): return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))
_c = {}
def stored(path=None):
    path = path or setvar.MASTER      # the stored tables: the master, or an older copy of the page given by path
    if path not in _c: _c[path] = grab(path)
    return _c[path]
def sv(name, path=None): return val(stored(path)[name])
def pool(): return sv('BASE_PLAYERS')
def pbp():
    if 'pbp' not in _c:
        if not os.path.exists(D + 'pbp.pkl'): pd.read_csv(D + 'play_by_play_2026.csv.gz', low_memory=False).to_pickle(D + 'pbp.pkl')   # the csv takes a minute to read; keep a pickle
        p = pd.read_pickle(D + 'pbp.pkl'); p = p[p.season_type == 'REG'].copy()
        for c in ('posteam', 'defteam', 'home_team', 'away_team', 'td_team', 'return_team', 'penalty_team', 'fumble_recovery_1_team', 'fumble_recovery_2_team', 'side_of_field'):
            p[c] = p[c].replace(TEAM)
        _c['pbp'] = p
    return _c['pbp']
def stats():
    if 'st' not in _c:
        s = pd.read_csv(D + 'stats_player_week_2026.csv', low_memory=False); s = s[s.season_type == 'REG'].copy()
        s['team'] = s.team.replace(TEAM); s['opponent_team'] = s.opponent_team.replace(TEAM); _c['st'] = s
    return _c['st']
def teamstats():
    if 'tm' not in _c:
        s = pd.read_csv(D + 'stats_team_week_2026.csv', low_memory=False); s = s[s.season_type == 'REG'].copy()
        s['team'] = s.team.replace(TEAM); s['opponent_team'] = s.opponent_team.replace(TEAM); _c['tm'] = s
    return _c['tm']
def snaps():
    if 'sn' not in _c:
        s = pd.read_csv(D + 'snap_counts_2026.csv'); s = s[s.game_type == 'REG'].copy(); s['team'] = s.team.replace(TEAM); s['opponent'] = s.opponent.replace(TEAM); _c['sn'] = s
    return _c['sn']
def games():
    if 'g' not in _c:
        g = pd.read_csv(D + 'games.csv', low_memory=False); g = g[(g.season == 2026) & (g.game_type == 'REG')].copy()
        g['home_team'] = g.home_team.replace(TEAM); g['away_team'] = g.away_team.replace(TEAM); _c['g'] = g
    return _c['g']
def ftn():
    if 'f' not in _c: _c['f'] = pd.read_csv(D + 'ftn_charting_2026.csv', low_memory=False)
    return _c['f']
def idmaps():
    """gsis id -> slug and pfr id -> slug, through ESPN_IDS (same as tools/actuals.py)."""
    if 'ids' not in _c:
        espn = sv('ESPN_IDS'); gsis, pfr = {}, {}
        pl = pd.read_csv(D + 'players.csv', low_memory=False, dtype=str)
        for r in pl.itertuples():
            s = espn.get(str(r.espn_id)) if isinstance(r.espn_id, str) else None
            if s:
                if isinstance(r.gsis_id, str) and r.gsis_id: gsis[r.gsis_id] = s
                if isinstance(r.pfr_id, str) and r.pfr_id: pfr[r.pfr_id] = s
        _c['ids'] = (gsis, pfr)
    return _c['ids']
def cmp_dict(name, new, old, tol=0, show=6, keys=None):
    ks = keys if keys is not None else list(old.keys())
    same = sum(1 for k in ks if new.get(k) == old.get(k)); miss = [k for k in ks if k not in new]; extra = [k for k in new if k not in old]
    diff = [k for k in ks if k in new and new.get(k) != old.get(k)]
    print('%s: %d of %d identical, %d differ, %d missing from the rebuild, %d extra' % (name, same, len(ks), len(diff), len(miss), len(extra)))
    for k in diff[:show]: print('   differ %-22s stored %s\n   %-29s rebuilt %s' % (k, json.dumps(old[k])[:230], '', json.dumps(new[k])[:230]))
    if miss: print('   missing:', miss[:12])
    if extra: print('   extra:', extra[:12])
    return same, len(ks)
