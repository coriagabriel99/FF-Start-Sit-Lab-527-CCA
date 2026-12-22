# Record of the Week 16 roll, the league part. Run once the commissioner has sent the Week 15 playoff lineups and ESPN's Week 16 pairings:
#   python3 week16_league.py league_input.json      (writes out_league.json; it stops if a semifinal team did not win by those lineups)
#   python3 week16_apply_league.py                  (WEEKLY_WORK = the folder holding out_league.json)
# Week 15 lineups and games go into History and the Week 16 pairings into the schedule. A playoff week: the standings and standingsVersion stay as they are.
import sys, re, json, time, datetime
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.environ.get('WEEKLY_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
lg = json.load(open(R + 'out_league.json'))
assert setvar.get('BASE_WEEK') == 16 and setvar.get('CUR') == 16, 'run week16_apply_data.py first'
P = setvar.get('PRESET')
assert P['standingsVersion'] == 17 and '16' not in P['schedule'] and '15' in P['schedule'] and P['regEnd'] == 14
P['schedule']['16'] = lg['schedule16']
P['leagueFileVersion'] = int(time.time() * 1000)      # browsers adopt the new file; lineupsAsOf stays unless new lineups are baked
setvar.put('PRESET', P)
S = setvar.get('SEED_HIST'); assert '15' not in S and '14' in S; S['15'] = lg['seed15']; setvar.put('SEED_HIST', S)
src = open(setvar.MASTER, encoding='utf-8').read()
def sub(old, new, count=1):
    global src
    assert src.count(old) == count, (old[:80], src.count(old)); src = src.replace(old, new)
sub('var SEED_VERSION = 10;', 'var SEED_VERSION = 11;')
sub('Week 15 projection accuracy is under Players → Accuracy. The league’s Week 15 playoff lineups and the Week 16 pairings are added when the commissioner supplies them; the standings are final and playoff games do not change them. ',
    'Week 15 playoff lineups and results are in League → History and Week recap, and its projection accuracy is under Players → Accuracy. The standings are final: playoff games do not change them. ')
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
print('league part done; build stamp', now.strftime('%b %d, %H:%M'))
