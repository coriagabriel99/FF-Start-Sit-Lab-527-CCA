#!/usr/bin/env python3
"""SPLIT26: each player's 2026 passing-game and rushing numbers split four ways.

    build(N, old, uncharted=()) -> the whole table through week N

Entry (parts and groups appear only when they hold at least one play):

    "blitz": {"noblitz": [9], "blitz": [9]}             pass plays, by the charted number of pass rushers
    "cov":   {"zone": [9], "man": [9], "mix": [9]}      pass plays, by the DEFENSE's coverage group
    "box":   {"light": [3], "seven": [3], "stacked": [3]}   designed runs, by charted defenders in the box
    "rcov":  {"zone": [3], "man": [3], "mix": [3]}      designed runs, by the defense's coverage group

    [9] = targets, catches, receiving yards, receiving touchdowns,
          dropbacks (sacks included), completions, passing yards, passing touchdowns, interceptions
    [3] = carries, rushing yards, rushing touchdowns

Rules (found by rebuilding the stored table; see the report):
  * pass plays  = play_type "pass" (two-point tries and sacks included); the receiver's numbers come
                  from plays that name him, the quarterback's from plays that name him as passer
  * runs        = play_type "run" with qb_scramble == 0 (no scrambles, no kneel-downs; two-point tries included)
  * blitz       = FTN n_pass_rushers >= 5, else noblitz
  * box         = FTN n_defense_box >= 8 stacked, == 7 seven, else light
  * coverage    = the page's own covGroup(team) on the static COV table:
                  man% >= 22 -> man, man% < 16.5 -> zone, else mix (per DEFENSE, not per play)
  * a play with no FTN charting row counts as noblitz / light. That is what the stored table (built after
    Week 13) did with the Week 13 Monday game, which had not been charted yet; the table is rebuilt from
    scratch each time, so such a game moves to its real groups at the next rebuild. (The build before that
    one put uncharted runs under "seven" instead; "noblitz" was the same both times.)
    skip_uncharted=True leaves those plays out of "blitz" and "box" instead (they still count in "cov"/"rcov").
`uncharted` lists game ids to treat as not charted even though FTN has them now (only to reproduce an
older stored table). Players keep the stored order; new players are appended in pool order; a stored
player the rebuild finds no plays for keeps his stored entry.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import pandas as pd, numpy as np

def cov_group(c):
    return 'man' if c[0] >= 22 else 'zone' if c[0] < 16.5 else 'mix'

_frame = {}
def plays():
    if 'm' not in _frame:
        p = pbp()
        f = ftn()[['nflverse_game_id', 'nflverse_play_id', 'n_defense_box', 'n_pass_rushers']].rename(columns={'nflverse_game_id': 'game_id', 'nflverse_play_id': 'play_id'})
        f = f.drop_duplicates(['game_id', 'play_id'])
        m = p[p.play_type.isin(['pass', 'run'])].merge(f, on=['game_id', 'play_id'], how='left')
        gsis, pfr = idmaps()
        for c in ('receiver', 'passer', 'rusher'):
            m[c + '_slug'] = m[c + '_player_id'].map(gsis)
        _frame['m'] = m
    return _frame['m']

def missing_charting(N):
    """Games through week N that have pass or run plays without an FTN row: {game_id: plays without charting}."""
    m = plays(); m = m[(m.week <= N) & m.n_defense_box.isna() & m.n_pass_rushers.isna()]
    return m.groupby('game_id').size().to_dict()

def build(N, old, uncharted=(), skip_uncharted=False):
    COV = sv('COV')
    grp = {t: cov_group(c) for t, c in COV.items()}
    m = plays(); m = m[m.week <= N].copy()
    if uncharted:
        hide = m.game_id.isin(list(uncharted))
        m.loc[hide, ['n_defense_box', 'n_pass_rushers']] = np.nan
    m['blitz'] = np.where(m.n_pass_rushers >= 5, 'blitz', 'noblitz')
    m['box'] = np.where(m.n_defense_box >= 8, 'stacked', np.where(m.n_defense_box == 7, 'seven', 'light'))
    if skip_uncharted:
        m.loc[m.n_pass_rushers.isna(), 'blitz'] = None
        m.loc[m.n_defense_box.isna(), 'box'] = None
    m['covg'] = m.defteam.map(grp)
    assert m['covg'].notna().all(), 'a defense has no COV entry'
    P = m[m.play_type == 'pass']
    RC, QB = P[P.receiver_slug.notna()], P[P.passer_slug.notna()]
    RU = m[(m.play_type == 'run') & (m.qb_scramble == 0) & m.rusher_slug.notna()]
    def agg_rc(key):
        g = RC.groupby(['receiver_slug', key]).agg(a=('play_id', 'size'), b=('complete_pass', 'sum'), c=('receiving_yards', 'sum'), d=('pass_touchdown', 'sum'))
        return {k: [int(r.a), int(r.b), int(r.c), int(r.d)] for k, r in g.iterrows()}
    def agg_qb(key):
        g = QB.groupby(['passer_slug', key]).agg(a=('play_id', 'size'), b=('complete_pass', 'sum'), c=('passing_yards', 'sum'), d=('pass_touchdown', 'sum'), e=('interception', 'sum'))
        return {k: [int(r.a), int(r.b), int(r.c), int(r.d), int(r.e)] for k, r in g.iterrows()}
    def agg_ru(key):
        g = RU.groupby(['rusher_slug', key]).agg(a=('play_id', 'size'), b=('rushing_yards', 'sum'), c=('rush_touchdown', 'sum'))
        return {k: [int(r.a), int(r.b), int(r.c)] for k, r in g.iterrows()}
    parts = (('blitz', 'blitz', ('noblitz', 'blitz'), True), ('cov', 'covg', ('zone', 'man', 'mix'), True),
             ('box', 'box', ('light', 'seven', 'stacked'), False), ('rcov', 'covg', ('zone', 'man', 'mix'), False))
    new = {}
    for name, key, groups, passing in parts:
        if passing:
            rc, qb = agg_rc(key), agg_qb(key)
            for s in {k[0] for k in rc} | {k[0] for k in qb}:
                d = {}
                for g in groups:
                    a, b = rc.get((s, g)), qb.get((s, g))
                    if a is None and b is None: continue
                    d[g] = (a or [0, 0, 0, 0]) + (b or [0, 0, 0, 0, 0])
                if d: new.setdefault(s, {})[name] = d
        else:
            ru = agg_ru(key)
            for s in {k[0] for k in ru}:
                d = {g: ru[(s, g)] for g in groups if (s, g) in ru}
                if d: new.setdefault(s, {})[name] = d
    order = ('blitz', 'cov', 'box', 'rcov')
    new = {s: {p: v[p] for p in order if p in v} for s, v in new.items()}
    out = {}
    for s in old:                                   # stored order first
        out[s] = new.get(s, old[s])
    for p in pool():                                # then new players, in pool order
        s = slug(p[0])
        if s in new and s not in out: out[s] = new[s]
    return out

def compare(new, old, label):
    for part in ('blitz', 'cov', 'box', 'rcov'):
        ks = [s for s in old if part in old[s]]
        same = sum(1 for s in ks if new.get(s, {}).get(part) == old[s][part])
        extra = [s for s in new if part in new[s] and (s not in old or part not in old[s])]
        bad = [s for s in ks if new.get(s, {}).get(part) != old[s][part]]
        print('%s %-5s %d of %d identical%s%s' % (label, part, same, len(ks), (', %d not in the stored table: %s' % (len(extra), extra[:6])) if extra else '', (', differ: %s' % bad[:10]) if bad else ''))
    whole = sum(1 for s in old if new.get(s) == old[s])
    print('%s whole entries %d of %d identical; key order same: %s; rebuilt players %d' % (label, whole, len(old), list(old) == list(new)[:len(old)], len(new)))

if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 14
    old = sv('SPLIT26')
    t = build(N, old)
    print('SPLIT26 through Week %d: %d players (%d stored); games with uncharted plays: %s' % (N, len(t), len(old), missing_charting(N)))
