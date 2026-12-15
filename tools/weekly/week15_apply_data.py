# Record of the Week 15 roll (2026-12-15), kept as the template for the next one; it checks for the Week 14 state first, so it cannot run twice.
# WEEKLY_WORK = the work folder holding out_core.json and out_league.json.
# Weekly update, step 1: Week 14 box scores, the league (standings, Week 15 pairings, history), the Week 15 slate and week settings.
import sys, re, json, time, datetime
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
def slug(s): return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))
core = json.load(open(R + 'out_core.json')); lg = json.load(open(R + 'out_league.json'))
assert setvar.get('BASE_WEEK') == 14 and setvar.get('CUR') == 14, 'the master is not on Week 14'

# ---- box scores
TEAM_MOVES = {  # the league's weekly roster file (Week 14), and the stats file for the team each man last played for
  'j-k-dobbins': ('DEN', 'JAX'), 'daniel-carlson': ('NO', 'MIA'), 'cody-white': ('LV', 'MIN'), 'jake-moody': ('BAL', 'ATL'), 'riley-patterson': ('MIA', 'BAL'),
  'daniel-jones': ('IND', 'ATL'), 'kendre-miller': ('NO', 'DAL'), 'aj-dillon': ('CAR', 'PHI'), 'brandon-aiyuk': ('SF', 'WAS'), 'jaleel-mclaughlin': ('CLE', 'LAC'),
  'devin-duvernay': ('ARI', 'BAL'), 'lajohntay-wester': ('BAL', 'NYG'), 'dameon-pierce': ('PHI', 'CHI') }
bp = core['BASE_PLAYERS']; seen = set()
for p in bp:
    s = slug(p[0])
    if s in TEAM_MOVES:
        assert p[1] == TEAM_MOVES[s][0], p; p[1] = TEAM_MOVES[s][1]; seen.add(s)
    if s == 'kyle-mccord': assert p[5] is True and p[4] == 5; p[5] = False   # his stats are loaded now (five games), so the average is no longer an estimate
assert seen == set(TEAM_MOVES)
for n in ('WK', 'KWK', 'DSTWK', 'PSTAT', 'HIST', 'TOUCH', 'SNAP'): setvar.put(n, core[n])
setvar.put('BASE_PLAYERS', bp)
setvar.put('ACTUAL', {})

# ---- the league
P = setvar.get('PRESET')
assert P['standingsVersion'] == 16 and '15' not in P['schedule'] and P['regEnd'] == 14
P['standings'] = lg['standings']; P['schedule']['15'] = lg['schedule15']; P['standingsVersion'] = 17
P['leagueFileVersion'] = int(time.time() * 1000)      # browsers adopt the new file; lineupsAsOf stays, no new lineups are baked
setvar.put('PRESET', P)
S = setvar.get('SEED_HIST'); assert '14' not in S; S['14'] = lg['seed14']; setvar.put('SEED_HIST', S)
A = setvar.get('ACC_PAST'); assert '14' not in A; A['14'] = lg['acc14']; setvar.put('ACC_PAST', A)

# ---- week settings (text edits)
src = open(setvar.MASTER, encoding='utf-8').read()
def sub(old, new, count=1):
    global src
    assert src.count(old) == count, (old[:80], src.count(old)); src = src.replace(old, new)
sub('var SEED_VERSION = 9;', 'var SEED_VERSION = 10;')
sub('var BASE_WEEK = 14; ', 'var BASE_WEEK = 15; ')
sub('var CUR = 14; ', 'var CUR = 15; ')
sub('var thu = new Date(2026, 11, 10);', 'var thu = new Date(2026, 11, 17);')
sub('var BYES = ["ARI","DAL"];', 'var BYES = [];')
sub('var INJ_PREV = {};', 'var INJ_PREV = {};', 1)
g = re.search(r'^var GAMES = \[\n.*?\n\];', src, re.M | re.S)
GAMES = [["SF","LAC","SF",11.5,49.5,"Thu 8:15p"], ["SEA","PHI","SEA",11.5,39.5,"Sat 5:00p"], ["CHI","BUF","BUF",2.5,56.5,"Sat 8:20p"], ["CIN","CAR","CIN",3.5,55.5,"Sun 1:00p"],
  ["MIA","GB","GB",13.5,43.5,"Sun 1:00p"], ["JAX","HOU","HOU",3.5,43.5,"Sun 1:00p"], ["CLE","NYG","NYG",3,39.5,"Sun 1:00p"], ["BAL","PIT","PIT",2.5,38.5,"Sun 1:00p"],
  ["NO","TB","TB",6.5,42.5,"Sun 1:00p"], ["IND","TEN","IND",1.5,48.5,"Sun 1:00p"], ["ATL","WAS","WAS",5.5,41.5,"Sun 1:00p"], ["NYJ","ARI","NYJ",3.5,43.5,"Sun 4:05p"],
  ["DAL","LAR","LAR",3.5,51.5,"Sun 4:25p"], ["DEN","LV","DEN",6.5,44.5,"Sun 4:25p"], ["DET","MIN","MIN",3.5,45.5,"Sun 8:20p"], ["NE","KC","KC",10.5,38.5,"Mon 8:15p"]]
assert len(GAMES) == 16 and len({t for x in GAMES for t in x[:2]}) == 32 and all(x[2] in x[:2] for x in GAMES)
rows = [', '.join(json.dumps(x, separators=(',', ':')) for x in GAMES[i:i + 4]) for i in range(0, 16, 4)]
src = src[:g.start()] + 'var GAMES = [\n  ' + ',\n  '.join(rows) + '\n];' + src[g.end():]
sub('  // Week 14 forecasts load once they are reliable (games Dec. 10–14). Indoors: DET, LV, NO(away), ATL(away); outdoor cold-weather games: NE, BAL, CLE, DEN, PHI, GB, PIT, NYJ, CHI(away).',
    '  // Week 15 forecasts load once they are reliable (games Dec. 17–21). Indoors: LAC, LAR, LV, MIN; roofs: HOU, ARI; outdoor cold-weather games: PHI, BUF, GB, NYG, PIT, TEN, WAS, KC.')
# ---- the words at the top of the page
sub('<title>Start/Sit Lab – Week 14</title>', '<title>Start/Sit Lab – Week 15</title>')
sub('<div class="pill">NFL Week 14 · Dec. 10–14, 2026</div>', '<div class="pill">NFL Week 15 · Dec. 17–21, 2026</div>')
sub('<h1>Start/Sit Lab: Week 14</h1>', '<h1>Start/Sit Lab: Week 15</h1>')
old_sub = re.search(r'Week 14 \(Dec\. 10–14\), the last week of the regular season\. Data as of Tuesday, Dec\. 8:.*?Byes: Cardinals, Cowboys\.</p>', src)
assert old_sub, 'header paragraph'
new_sub = ('Week 15 (Dec. 17–21), the first week of the fantasy playoffs. Data as of Tuesday, Dec. 15: every Week 14 game is final and in the official stat feed; season averages, usage, recent form, '
  'snaps, red-zone shares, defense-vs-position grades, splits and yards after the catch run through Week 14. Week 14 lineups and results are in League → History, Standings and Week recap, and its '
  'projection accuracy is under Players → Accuracy. Week 15 projected team points are in (nflverse schedule file, Dec. 15); injury reports and forecasts come in as they are published. Byes: none.</p>')
src = src[:old_sub.start()] + new_sub + src[old_sub.end():]
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
ot = setvar.get('OUT_THRU'); gone = [k for k, v in ot.items() if v < 15]; assert sorted(gone) == ['christian-kirk', 'colston-loveland'], gone
for k in gone: del ot[k]
setvar.put('OUT_THRU', ot)
print('step 1 done; build stamp', now.strftime('%b %d, %H:%M'))
