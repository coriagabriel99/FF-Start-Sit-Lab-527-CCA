# Record of the Week 15 roll (2026-12-15), kept as the template for the next one. WEEKLY_WORK = the work folder holding out_tables.json.
# Weekly update, step 2: season tables through Week 14 (from out_tables.json)
import sys, re, json
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
T = json.load(open(R + 'out_tables.json'))
for n in ('GT', 'RZW', 'TEAMRZ', 'RZR', 'YAC', 'SPLITS', 'TEND', 'TEND_RAW', 'TEND_LG', 'PACE', 'DEF_BLITZ', 'TEAMWK', 'SPLIT26'):
    setvar.put(n, T[n])
D = setvar.get('DEF_BY_WEEK'); assert '15' not in D and '14' in D
D['15'] = T['DEF_BY_WEEK_ENTRY']; setvar.put('DEF_BY_WEEK', D)
src = open(setvar.MASTER, encoding='utf-8').read()
m = re.search(r'^var DEF = (\{\n(?:  [A-Z]+:\[[^\]]*\],?\n)+)\};', src, re.M); assert m, 'DEF block'
assert m.group(1).count('\n') == 33
src = src[:m.start(1)] + T['DEF_TEXT'] + '\n' + src[m.end(1):]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
m = re.search(r'^var DEF = (\{\n(?:  [A-Z]+:\[[^\]]*\],?\n)+)\};', src, re.M); assert m and m.group(1).count('\n') == 33
print('step 2 done')
