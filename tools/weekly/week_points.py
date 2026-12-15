# A week's points for every pool player with ESPN's kicker and D/ST rules (week_points), and, run as a script,
# the Week 14 results from the real lineups beside the totals on ESPN's matchup pages (seven teams, all equal to the cent).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from rows import player_rows
from dst14 import dst_points
from dst import nick_map
def espn_kicker(r):
    return float(3 * r.fg_made + r.fg_made_40_49 + 2 * r.fg_made_50_59 + 3 * r.fg_made_60_ + r.pat_made - r.fg_missed - r.fg_blocked)
def week_points(W=14):
    """slug -> points for week W, every pool player (None = no game row)."""
    pos, team, rows, snap = player_rows(W)
    D = dst_points(W); nm = nick_map(); inv = {v: k for k, v in nm.items()}
    out = {}
    for s, p in pos.items():
        if p == 'DST':
            v = D.get((inv[s], W)); out[s] = v[0] if v else None
        else:
            r = rows.get(s, {}).get(W)
            if r is None: out[s] = None
            elif p == 'K': out[s] = espn_kicker(r)
            else: out[s] = round(float(r.fantasy_points_ppr) + 1e-9, 2)
    return out
if __name__ == '__main__':
    P = setvar.get('PRESET'); pts = week_points(14); A = setvar.get('ACTUAL')
    espn = {'Pukachu': 131.36, "Miguel's Monstrous Team": 117.68, 'Armandos Astounding Team': 129.36, "Mauro's Magnificent Team": 119.78, "Jasmine's Finest Team": 134.24, 'Boutte Smack': 120.84, '527 Cobras': 134.02}
    tot = {}
    for t in P['teams']:
        lineup = t['manual']; s = 0; parts = []
        for slot in ('QB1', 'RB1', 'RB2', 'WR1', 'WR2', 'TE1', 'FLEX1', 'DST1', 'K1'):
            pid = lineup[slot]; v = pts.get(pid) or 0.0; s += v; parts.append('%s %.2f' % (pid, v))
            a = A.get(pid)
            if a is not None and abs(a[1] - v) > 1e-9: parts[-1] += ' (site had %.2f)' % a[1]
        tot[t['name']] = round(s, 2)
        e = espn.get(t['name'])
        print('%-26s %7.2f %s' % (t['name'], s, ('ESPN %.2f %s' % (e, 'SAME' if abs(e - s) < 0.005 else 'DIFFERENT by %.2f' % (s - e))) if e else ''))
        print('      ' + ', '.join(parts))
    print(json.dumps(P['schedule'], indent=0)[:1500])
    print({k: P[k] for k in P if k not in ('teams', 'schedule', 'standings')})
    print(json.dumps(P['standings'])[:1500])
    json.dump(tot, open('week14_totals.json', 'w'))
