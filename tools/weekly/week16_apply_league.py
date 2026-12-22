# Record of the Week 16 roll, the league part. Done in two runs, as the commissioner supplied each piece:
#   python3 week16_league.py league_input.json      (writes out_league.json; with pairings it stops if a semifinal team did not win by those lineups)
#   python3 week16_apply_league.py                  (WEEKLY_WORK = the folder holding out_league.json)
# 2026-12-22: the two Week 15 playoff games, after the commissioner confirmed the scores the stored lineups give (only those four teams go into History).
# The Week 16 pairings are added by a second run once he gives them. A playoff week: the standings and standingsVersion stay as they are.
import sys, re, json, time, datetime
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.environ.get('WEEKLY_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
lg = json.load(open(R + 'out_league.json'))
assert setvar.get('BASE_WEEK') == 16 and setvar.get('CUR') == 16, 'run week16_apply_data.py first'
P = setvar.get('PRESET')
assert P['standingsVersion'] == 17 and '15' in P['schedule'] and P['regEnd'] == 14
S = setvar.get('SEED_HIST'); assert '14' in S; done = []
if S.get('15') != lg['seed15']:      # Week 15 lineups and games into History
    S['15'] = lg['seed15']; setvar.put('SEED_HIST', S); done.append('Week 15 in History (%d teams, %d games)' % (len(lg['seed15']['teams']), len(lg['seed15']['matchups'])))
if lg.get('schedule16') and P['schedule'].get('16') != lg['schedule16']:      # the Week 16 pairings, as given
    P['schedule']['16'] = lg['schedule16']; done.append('Week 16 pairings (%d games)' % len(lg['schedule16']))
assert done, 'nothing new in out_league.json'
P['leagueFileVersion'] = int(time.time() * 1000)      # browsers adopt the new file; lineupsAsOf stays unless new lineups are baked
setvar.put('PRESET', P)
src = open(setvar.MASTER, encoding='utf-8').read()
if any(d.startswith('Week 15') for d in done):
    m = re.search(r'var SEED_VERSION = (\d+);', src); assert m and src.count(m.group(0)) == 1
    src = src.replace(m.group(0), 'var SEED_VERSION = %d;' % (int(m.group(1)) + 1))
# the sentence in the header paragraph (About repeats it) says what is in and what is still to come
NONE = 'Week 15 projection accuracy is under Players → Accuracy. The league’s Week 15 playoff lineups and the Week 16 pairings are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
GAMES = 'The Week 15 playoff games are in the Playoffs tab and League → History, and Week 15 projection accuracy is under Players → Accuracy. The Week 16 pairings are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
BOTH = 'The Week 15 playoff games and the Week 16 pairings are in the Playoffs tab and League → History, and Week 15 projection accuracy is under Players → Accuracy. The standings are final: playoff games do not change them. '
want = BOTH if '16' in P['schedule'] else GAMES
old = [x for x in (NONE, GAMES, BOTH) if src.count(x) == 1]; assert len(old) == 1, old
src = src.replace(old[0], want)
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
print('league part:', '; '.join(done), '| build stamp', now.strftime('%b %d, %H:%M'))
