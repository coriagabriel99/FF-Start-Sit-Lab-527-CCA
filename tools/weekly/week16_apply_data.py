# Record of the Week 16 roll (2026-12-22). It checks for the Week 15 state first, so it cannot run twice.
# WEEKLY_WORK = the work folder holding out_core.json (core.py 15) and out_acc.json: {"acc15": rows}, the acc15 part of what week16_league.py writes
# (those rows compare pool players' pre-game projections with their points; no league lineup is involved).
# Step 1: Week 15 box scores, the Week 15 projection backtest, the Week 16 slate and week settings.
# The league part (Week 15 lineups and games into History, Week 16 pairings) is week16_apply_league.py: it was left out of this step
# because the commissioner had not yet sent the Week 15 playoff lineups and ESPN's Week 16 bracket. PRESET, SEED_HIST and SEED_VERSION are not touched here.
import sys, re, json, time, datetime
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.environ.get('WEEKLY_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
def slug(s): return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))
core = json.load(open(R + 'out_core.json')); acc = json.load(open(R + 'out_acc.json'))
assert setvar.get('BASE_WEEK') == 15 and setvar.get('CUR') == 15, 'the master is not on Week 15'

# ---- box scores
TEAM_MOVES = {  # the league's weekly roster file (Week 15); Patterson was claimed by Washington on Monday, Dec. 21 (two reports)
  'pierre-strong-jr': ('GB', 'PIT'), 'jaydon-blue': ('PHI', 'NO'), 'marquez-valdes-scantling': ('LAC', 'DAL'), 'riley-patterson': ('BAL', 'WAS') }
bp = core['BASE_PLAYERS']; seen = set()
for p in bp:
    s = slug(p[0])
    if s in TEAM_MOVES:
        assert p[1] == TEAM_MOVES[s][0], p; p[1] = TEAM_MOVES[s][1]; seen.add(s)
assert seen == set(TEAM_MOVES)
for n in ('WK', 'KWK', 'DSTWK', 'PSTAT', 'HIST', 'TOUCH', 'SNAP'): setvar.put(n, core[n])
setvar.put('BASE_PLAYERS', bp)
setvar.put('ACTUAL', {})

# ---- the projection backtest (pool players only; no league lineup is involved)
A = setvar.get('ACC_PAST'); assert '15' not in A and '14' in A; A['15'] = acc['acc15']; setvar.put('ACC_PAST', A)

# ---- week settings (text edits)
src = open(setvar.MASTER, encoding='utf-8').read()
def sub(old, new, count=1):
    global src
    assert src.count(old) == count, (old[:80], src.count(old)); src = src.replace(old, new)
sub('var BASE_WEEK = 15; ', 'var BASE_WEEK = 16; ')
sub('var CUR = 15; ', 'var CUR = 16; ')
sub('var thu = new Date(2026, 11, 17);', 'var thu = new Date(2026, 11, 24);')
assert src.count('var BYES = [];') == 1      # no byes in Week 16 either
g = re.search(r'^var GAMES = \[\n.*?\n\];', src, re.M | re.S)
# nflverse schedule file, Dec. 22 (kick times in ET; Friday is Christmas Day)
GAMES = [["HOU","PHI","HOU",7,36.5,"Thu 8:15p"], ["GB","CHI","CHI",3.5,49.5,"Fri 1:00p"], ["BUF","DEN","BUF",3,52.5,"Fri 4:30p"], ["LAR","SEA","SEA",3.5,40.5,"Fri 8:15p"],
  ["CIN","IND","CIN",7,53.5,"Sat 4:30p"], ["WAS","MIN","MIN",7,42.5,"Sat 8:00p"], ["TB","ATL","TB",3,42.5,"Sun 1:00p"], ["CLE","BAL","BAL",3,41.5,"Sun 1:00p"],
  ["LAC","MIA","LAC",4.5,41.5,"Sun 1:00p"], ["ARI","NO","NO",6,44.5,"Sun 1:00p"], ["NE","NYJ","NYJ",1.5,40.5,"Sun 1:00p"], ["CAR","PIT","CAR",3,42.5,"Sun 1:00p"],
  ["TEN","LV","LV",2.5,51.5,"Sun 4:05p"], ["SF","KC","SF",3,47.5,"Sun 4:25p"], ["JAX","DAL","JAX",3.5,54.5,"Sun 8:20p"], ["NYG","DET","DET",6,49.5,"Mon 8:15p"]]
assert len(GAMES) == 16 and len({t for x in GAMES for t in x[:2]}) == 32 and all(x[2] in x[:2] for x in GAMES)
rows = [', '.join(json.dumps(x, separators=(',', ':')) for x in GAMES[i:i + 4]) for i in range(0, 16, 4)]
src = src[:g.start()] + 'var GAMES = [\n  ' + ',\n  '.join(rows) + '\n];' + src[g.end():]
sub('  // Week 15 forecasts load once they are reliable (games Dec. 17–21). Indoors: LAC, LAR, LV, MIN; roofs: HOU, ARI; outdoor cold-weather games: PHI, BUF, GB, NYG, PIT, TEN, WAS, KC.',
    '  // Week 16 forecasts load once they are reliable (games Dec. 24–28). Indoors: MIN, NO, LV, DET; roofs: ATL, IND, DAL; outdoor cold-weather games: PHI, CHI, DEN, SEA, BAL, NYJ, PIT, KC.')
# ---- the words at the top of the page
sub('<title>Start/Sit Lab – Week 15</title>', '<title>Start/Sit Lab – Week 16</title>')
sub('<div class="pill">NFL Week 15 · Dec. 17–21, 2026</div>', '<div class="pill">NFL Week 16 · Dec. 24–28, 2026</div>')
sub('<h1>Start/Sit Lab: Week 15</h1>', '<h1>Start/Sit Lab: Week 16</h1>')
old_sub = re.search(r'Week 15 \(Dec\. 17–21\), the first week of the fantasy playoffs\. Data as of Tuesday, Dec\. 15:.*?Byes: none\.</p>', src)
assert old_sub, 'header paragraph'
new_sub = ('Week 16 (Dec. 24–28), the fantasy playoff semifinals. Data as of Tuesday, Dec. 22: every Week 15 game is final and in the official stat feed; season averages, usage, recent form, '
  'snaps, red-zone shares, defense-vs-position grades, splits and yards after the catch run through Week 15 (the blitz and box splits still lack the 13 Week 15 games that have not been charted). '
  'Week 15 projection accuracy is under Players → Accuracy. The league’s Week 15 playoff lineups and the Week 16 pairings are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
  'Week 16 projected team points are in (nflverse schedule file, Dec. 22); injury reports and forecasts come in as they are published. Byes: none.</p>')
src = src[:old_sub.start()] + new_sub + src[old_sub.end():]
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
ot = setvar.get('OUT_THRU'); gone = [k for k, v in ot.items() if v < 16]; assert gone == [], gone      # every entry runs through Week 17 or later
print('step 1 done; build stamp', now.strftime('%b %d, %H:%M'))
