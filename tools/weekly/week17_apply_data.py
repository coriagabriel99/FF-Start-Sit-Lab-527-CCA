# Record of the Week 17 roll (2026-12-29). It checks for the Week 16 state first, so it cannot run twice.
# WEEKLY_WORK = the work folder holding out_core.json (core.py 16) and out_league.json (week17_league.py; only its acc16 rows are used here:
# they compare pool players' pre-game projections with their points, and no league lineup is involved).
# Step 1: Week 16 box scores, the Week 16 projection backtest, the Week 17 slate and week settings.
# The league part (Week 16 semifinals into History, the championship pairing) is week17_apply_league.py. PRESET, SEED_HIST and SEED_VERSION are not touched here.
import sys, re, json, time, datetime
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.environ.get('WEEKLY_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
def slug(s): return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))
core = json.load(open(R + 'out_core.json')); acc = json.load(open(R + 'out_league.json'))['acc16']
assert setvar.get('BASE_WEEK') == 16 and setvar.get('CUR') == 16, 'the master is not on Week 16'

# ---- box scores
TEAM_MOVES = {  # the league's weekly roster file (Week 16): Cooper Rush is on Pittsburgh's roster (inactive); he was last in the file with Tampa Bay's practice squad
  'cooper-rush': ('ATL', 'PIT') }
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
A = setvar.get('ACC_PAST'); assert '16' not in A and '15' in A; A['16'] = acc; setvar.put('ACC_PAST', A)

# ---- week settings (text edits)
src = open(setvar.MASTER, encoding='utf-8').read()
def sub(old, new, count=1):
    global src
    assert src.count(old) == count, (old[:80], src.count(old)); src = src.replace(old, new)
sub('var BASE_WEEK = 16; ', 'var BASE_WEEK = 17; ')
sub('var CUR = 16; ', 'var CUR = 17; ')
sub('var thu = new Date(2026, 11, 24);', 'var thu = new Date(2026, 11, 31);')
assert src.count('var BYES = [];') == 1      # no byes in Week 17 either
g = re.search(r'^var GAMES = \[\n.*?\n\];', src, re.M | re.S)
# nflverse schedule file, Dec. 29 (kick times in ET; Thursday is New Year's Eve, and two games are on Saturday)
GAMES = [["BAL","CIN","CIN",8.5,51.5,"Thu 8:15p"], ["WAS","JAX","JAX",7,45.5,"Sat 4:30p"], ["KC","LAC","KC",7,43.5,"Sat 8:00p"], ["NO","ATL","NO",3,44.5,"Sun 1:00p"],
  ["SEA","CAR","SEA",3,45.5,"Sun 1:00p"], ["IND","CLE","CLE",4.5,40.5,"Sun 1:00p"], ["NYG","DAL","DAL",3,53.5,"Sun 1:00p"], ["BUF","MIA","BUF",17.5,43.5,"Sun 1:00p"],
  ["MIN","NYJ","MIN",4.5,37.5,"Sun 1:00p"], ["LAR","TB","LAR",3.5,40.5,"Sun 1:00p"], ["PIT","TEN","PIT",1.5,37.5,"Sun 1:00p"], ["LV","ARI","LV",5.5,46.5,"Sun 4:05p"],
  ["DET","CHI","CHI",3.5,50.5,"Sun 4:25p"], ["PHI","SF","SF",17.5,41.5,"Sun 4:25p"], ["DEN","NE","DEN",3,38.5,"Sun 8:20p"], ["HOU","GB","GB",3.5,42.5,"Mon 8:15p"]]
assert len(GAMES) == 16 and len({t for x in GAMES for t in x[:2]}) == 32 and all(x[2] in x[:2] for x in GAMES)
rows = [', '.join(json.dumps(x, separators=(',', ':')) for x in GAMES[i:i + 4]) for i in range(0, 16, 4)]
src = src[:g.start()] + 'var GAMES = [\n  ' + ',\n  '.join(rows) + '\n];' + src[g.end():]
sub('  // Week 16 forecasts load once they are reliable (games Dec. 24–28). Indoors: MIN, NO, LV, DET; roofs: ATL, IND, DAL; outdoor cold-weather games: PHI, CHI, DEN, SEA, BAL, NYJ, PIT, KC.',
    '  // Week 17 forecasts load once they are reliable (games Dec. 31–Jan. 4). Indoors: LAC; roofs: ATL, DAL, ARI; outdoor cold-weather games: CIN, CLE, NYJ, TEN, CHI, NE, GB.')
# ---- the words at the top of the page
sub('<title>Start/Sit Lab – Week 16</title>', '<title>Start/Sit Lab – Week 17</title>')
sub('<div class="pill">NFL Week 16 · Dec. 24–28, 2026</div>', '<div class="pill">NFL Week 17 · Dec. 31, 2026–Jan. 4, 2027</div>')
sub('<h1>Start/Sit Lab: Week 16</h1>', '<h1>Start/Sit Lab: Week 17</h1>')
old_sub = re.search(r'Week 16 \(Dec\. 24–28\), the fantasy playoff semifinals\. Data as of Tuesday, Dec\. 22:.*?Byes: none\.</p>', src)
assert old_sub, 'header paragraph'
new_sub = ('Week 17 (Dec. 31–Jan. 4), the fantasy championship week. Data as of Tuesday, Dec. 29: every Week 16 game is final and in the official stat feed; season averages, usage, recent form, '
  'snaps, red-zone shares, defense-vs-position grades, splits and yards after the catch run through Week 16 (the blitz and box splits still lack the one Week 16 game that has not been charted, Giants at Detroit). '
  'Week 16 projection accuracy is under Players → Accuracy. The league’s Week 16 semifinal lineups and the championship pairing are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
  'Week 17 projected team points are in (nflverse schedule file, Dec. 29); injury reports and forecasts come in as they are published. Byes: none.</p>')
src = src[:old_sub.start()] + new_sub + src[old_sub.end():]
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
ot = setvar.get('OUT_THRU'); gone = [k for k, v in ot.items() if v < 17]; assert gone == [], gone      # every entry runs through Week 17 or later
print('step 1 done; build stamp', now.strftime('%b %d, %H:%M'))
