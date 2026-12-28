# Record of the Week 16 roll, the league part. Done in two runs, as the commissioner supplied each piece:
#   python3 week16_league.py league_input.json      (writes out_league.json; with pairings it stops if a semifinal team did not win by those lineups)
#   python3 week16_apply_league.py                  (WEEKLY_WORK = the folder holding out_league.json)
# 2026-12-22, first run: the two Week 15 playoff games with the scores the stored lineups give, on a one-word "yea" from the commissioner to a question in four parts.
# 2026-12-22, second run: that was wrong for one game ("alberto won": the stored lineups gave Josiah's Scary Team the win). Its two lineups came out again and
#   Albertos Awesome Team went in as the named winner ("won15"), with no score.
# 2026-12-22, third run: he gave that game's score ("alberto scored 114.88 ... josiah scored 106.1"): "scores15" in place of "won15". Its lineups are still not recorded.
# 2026-12-28, fourth run: the Week 16 pairings, from his message with the scores before Monday night ("pairings16": Pukachu vs Jasmine's Finest Team,
#   Albertos Awesome Team vs Armandos Astounding Team). The four Week 16 lineups he typed went into PRESET with tools/preset_tool.py, not through this script.
# A playoff week: the standings and standingsVersion stay as they are.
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
    S['15'] = lg['seed15']; setvar.put('SEED_HIST', S); done.append('Week 15 in History (%d teams, %d games, scores stated without lineups: %s; winners named without a score: %s)' % (len(lg['seed15']['teams']), len(lg['seed15']['matchups']), ', '.join('%s %.2f' % kv for kv in lg['seed15'].get('scores', {}).items()) or 'none', ', '.join(lg['seed15'].get('won', [])) or 'none'))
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
PART = 'The Week 15 playoff results are in the Playoffs tab; League → History holds the lineups and score of each game they were confirmed for, and a game shown without a score gets it when the commissioner supplies its lineups. Week 15 projection accuracy is under Players → Accuracy. The Week 16 pairings are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
PARTBOTH = 'The Week 15 playoff results and the Week 16 pairings are in the Playoffs tab; League → History holds the lineups and score of each game they were confirmed for, and a game shown without a score gets it when the commissioner supplies its lineups. Week 15 projection accuracy is under Players → Accuracy. The standings are final: playoff games do not change them. '
STATED = 'The Week 15 playoff scores are in the Playoffs tab and League → History; a game shown there without lineups has the final score the commissioner gave. Week 15 projection accuracy is under Players → Accuracy. The Week 16 pairings are added when the commissioner supplies them; the standings are final and playoff games do not change them. '
STATEDBOTH = 'The Week 15 playoff scores and the Week 16 pairings are in the Playoffs tab and League → History; a game shown there without lineups has the final score the commissioner gave. Week 15 projection accuracy is under Players → Accuracy. The standings are final: playoff games do not change them. '
BOTH = 'The Week 15 playoff games and the Week 16 pairings are in the Playoffs tab and League → History, and Week 15 projection accuracy is under Players → Accuracy. The standings are final: playoff games do not change them. '
part = bool(S['15'].get('won')); stated = bool(S['15'].get('scores'))      # a winner named without a score; a score stated without lineups
want = (PARTBOTH if part else STATEDBOTH if stated else BOTH) if '16' in P['schedule'] else (PART if part else STATED if stated else GAMES)
old = [x for x in (NONE, GAMES, BOTH, PART, PARTBOTH, STATED, STATEDBOTH) if src.count(x) == 1]; assert len(old) == 1, old
src = src.replace(old[0], want)
stamp = re.search(r'<span class="wb-build" id="buildStamp">build [^<]*</span>', src); assert stamp
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
src = src[:stamp.start()] + '<span class="wb-build" id="buildStamp">build %s</span>' % now.strftime('%b %d, %H:%M') + src[stamp.end():]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
print('league part:', '; '.join(done), '| build stamp', now.strftime('%b %d, %H:%M'))
