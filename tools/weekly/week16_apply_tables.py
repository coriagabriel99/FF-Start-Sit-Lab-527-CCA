# Record of the Week 16 roll (2026-12-22). WEEKLY_WORK = the work folder holding out_tables.json (week16_tables.py).
# Step 2: season tables through Week 15.
import sys, re, json
import os
R = os.path.join(os.environ.get('WEEKLY_WORK', '.'), '')
sys.path.insert(0, os.environ.get('WEEKLY_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import setvar
T = json.load(open(R + 'out_tables.json'))
for n in ('GT', 'RZW', 'TEAMRZ', 'RZR', 'YAC', 'SPLITS', 'TEND', 'TEND_RAW', 'TEND_LG', 'PACE', 'DEF_BLITZ', 'TEAMWK', 'SPLIT26'):
    setvar.put(n, T[n])
D = setvar.get('DEF_BY_WEEK'); assert '16' not in D and '15' in D
D['16'] = T['DEF_BY_WEEK_ENTRY']; setvar.put('DEF_BY_WEEK', D)
src = open(setvar.MASTER, encoding='utf-8').read()
m = re.search(r'^var DEF = (\{\n(?:  [A-Z]+:\[[^\]]*\],?\n)+)\};', src, re.M); assert m, 'DEF block'
assert m.group(1).count('\n') == 33
src = src[:m.start(1)] + T['DEF_TEXT'] + '\n' + src[m.end(1):]
open(setvar.MASTER, 'w', encoding='utf-8').write(src)
m = re.search(r'^var DEF = (\{\n(?:  [A-Z]+:\[[^\]]*\],?\n)+)\};', src, re.M); assert m and m.group(1).count('\n') == 33
print('step 2 done')
