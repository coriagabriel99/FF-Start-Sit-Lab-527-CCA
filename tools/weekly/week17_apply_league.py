# Record of the Week 17 roll (2026-12-29), the league part:
#   python3 week17_league.py league_input.json      (writes out_league.json; it stops if a championship team did not win its semifinal by the lineups in the page)
#   python3 week17_apply_league.py                  (WEEKLY_WORK = the folder holding out_league.json; run after week17_apply_data.py)
# The four Week 16 lineups are the ones the commissioner typed on 2026-12-28 (in PRESET since that day; each added up to the score he had given before Monday night).
# The championship pairing is the two semifinal winners: with two teams left there is nothing to work out (playoffBracket() pairs them by itself; the pairing goes in
# the schedule so their score band shows the game). No consolation game is entered: those come from the commissioner.
# A playoff week: the standings and standingsVersion stay as they are.
import sys, re, json, time, datetime
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.environ.get('WEEKLY_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
lg = json.load(open(R + 'out_league.json'))
assert setvar.get('BASE_WEEK') == 17 and setvar.get('CUR') == 17, 'run week17_apply_data.py first'
P = setvar.get('PRESET')
assert P['standingsVersion'] == 17 and '16' in P['schedule'] and P['regEnd'] == 14
S = setvar.get('SEED_HIST'); assert '15' in S; done = []
if S.get('16') != lg['seed16']:      # Week 16 lineups and games into History
    S['16'] = lg['seed16']; setvar.put('SEED_HIST', S); done.append('Week 16 in History (%d teams, %d games)' % (len(lg['seed16']['teams']), len(lg['seed16']['matchups'])))
if lg.get('schedule17') and P['schedule'].get('17') != lg['schedule17']:      # the Week 17 pairing
    P['schedule']['17'] = lg['schedule17']; done.append('Week 17 pairings (%d games)' % len(lg['schedule17']))
assert done, 'nothing new in out_league.json'
P['leagueFileVersion'] = int(time.time() * 1000)      # browsers adopt the new file; lineupsAsOf stays unless new lineups are baked
setvar.put('PRESET', P)
src = open(setvar.MASTER, encoding='utf-8').read()
if any(d.startswith('Week 16') for d in done):
    m = re.search(r'var SEED_VERSION = (\d+);', src); assert m and src.count(m.group(0)) == 1
    src = src.replace(m.group(0), 'var SEED_VERSION = %d;' % (int(m.group(1)) + 1))
# the sentence in the header paragraph (About repeats it) says what is in and what is still to come
NONE = 'Week 16 projection accuracy is under Players → Accuracy. The league’s Week 16 semifinal lineups and the championship pairing are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
GAMES = 'The Week 16 semifinals are in the Playoffs tab and League → History, and Week 16 projection accuracy is under Players → Accuracy. The championship pairing is added when the commissioner supplies it; the standings are final and playoff games do not change them. '
BOTH = 'The Week 16 semifinals and this week’s championship game are in the Playoffs tab and League → History, and Week 16 projection accuracy is under Players → Accuracy. The standings are final: playoff games do not change them. '
want = BOTH if '17' in P['schedule'] else GAMES
old = [x for x in (NONE, GAMES, BOTH) if src.count(x) == 1]; assert len(old) == 1, old
src = src.replace(old[0], want)
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
print('league part:', '; '.join(done), '| build stamp', now.strftime('%b %d, %H:%M'))
