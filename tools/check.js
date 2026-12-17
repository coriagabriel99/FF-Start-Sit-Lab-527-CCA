#!/usr/bin/env node
/* Check the master and the two built copies before they go live.

     node tools/check.js          exit code 0 = everything passed, 1 = something failed

   1. The data in the master is sane (injury, role and note blocks name real
      players and teams, no key written twice, week numbers agree, every
      projection is a number).
   2. index.html is exactly the master with the ASK flag turned off.
   3. Every inline script in all three files parses.
   4. Each file opens in a browser with no script error, and no tab or
      player card shows "undefined" or "NaN".

   Needs Playwright (already installed in Claude cloud sessions; elsewhere
   `npm install playwright`). No network is used: outside requests are
   blocked, so the ESPN pictures simply do not load. */
const fs = require('fs'), path = require('path');
const ROOT = path.dirname(__dirname);
const FILES = ['start-sit-week10-v2.html', 'index.html', 'start-sit-lab-blank.html'];
const fails = [];
/* Players who carry an injury tag although they were dropped from the pool (out for the season).
   Anyone else named in INJ, ROLE or OUT_THRU must be in the pool, so a mistyped slug fails the check. */
const NOT_IN_POOL_OK = ['ricky-pearsall'];
const fail = (where, what) => { fails.push(where + ': ' + what); };
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');

/* ---- text checks on the master ---- */
const master = read(FILES[0]);
function block(name) {                       // a hand-formatted `var NAME = {` ... `};` block
  const m = master.match(new RegExp('^var ' + name + ' = [\\[{]\\n([\\s\\S]*?)\\n[\\]}];', 'm'));
  if (!m) { fail(name, 'block not found in the master'); return ''; }
  return m[1];
}
for (const name of ['INJ', 'ROLE']) {
  const keys = (block(name).match(/^\s*"[^"]+"(?=\s*:)/gm) || []).map(k => k.trim().slice(1, -1));
  const seen = {};
  keys.forEach(k => { if (seen[k]) fail(name, 'key written twice: ' + k); seen[k] = 1; });
}
const ON = 'var ASK_ENABLED = true;   /* ASK-FLAG */', OFF = 'var ASK_ENABLED = false;  /* ASK-FLAG: hosted copy, no Claude connection */';
if (master.split(ON).length !== 2) fail('master', 'ASK flag line not found exactly once');
else if (master.replace(ON, OFF) !== read('index.html')) fail('index.html', 'not the current build of the master; run python3 tools/build.py');

/* ---- inline scripts parse ---- */
for (const f of FILES) {
  const re = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g; let m, n = 0;
  while ((m = re.exec(read(f)))) { n++; try { new Function(m[1]); } catch (e) { fail(f, 'script ' + n + ' does not parse: ' + e.message); } }
}

/* ---- in the browser ---- */
function dataChecks(okOutside) {             // runs inside the page, on the master
  const out = [], pool = {}, known = id => pool[id] || okOutside.indexOf(id) >= 0, today = new Date(Date.now() + 36 * 3600 * 1000).toISOString().slice(0, 10);
  allPlayers().forEach(p => { pool[p.id] = p; });
  if (BASE_WEEK !== CUR) out.push('BASE_WEEK ' + BASE_WEEK + ' and CUR ' + CUR + ' differ');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(DATA_DATE) || isNaN(new Date(DATA_DATE + 'T12:00:00')) || DATA_DATE > today) out.push('DATA_DATE is not a real, current date: ' + DATA_DATE);
  Object.keys(INJ).forEach(id => { const e = INJ[id];
    if (!known(id)) out.push('INJ names a player who is not in the pool: ' + id);
    if (!e || ['OUT', 'DOUBTFUL', 'QUESTIONABLE', 'IR'].indexOf(e.s) < 0) out.push('INJ status not allowed for ' + id + ': ' + (e && e.s));
    if (!e || typeof e.n !== 'string' || e.n.trim().length < 4) out.push('INJ note missing for ' + id); });
  Object.keys(ROLE).forEach(id => { const e = ROLE[id];
    if (!pool[id]) out.push('ROLE names a player who is not in the pool: ' + id);
    // adj multiplies the projection by 1 + adj. Down to -0.6; up to 3 (it was 0.6 until 2026-12-17), so a backup named as the starter can be shown.
    if (!e || typeof e.adj !== 'number' || !isFinite(e.adj) || e.adj < -0.6 || e.adj > 3) out.push('ROLE adjustment out of range for ' + id + ': ' + (e && e.adj));
    if (e && e.thru != null && !(Number.isInteger(e.thru) && e.thru >= 1 && e.thru <= 18)) out.push('ROLE thru is not a week for ' + id + ': ' + e.thru);
    if (!e || typeof e.n !== 'string' || e.n.trim().length < 4) out.push('ROLE note missing for ' + id); });
  Object.keys(OUT_THRU).forEach(id => { const w = OUT_THRU[id];
    if (!known(id)) out.push('OUT_THRU names a player who is not in the pool: ' + id);
    if (w !== Math.round(w) || w < 1 || w > 18) out.push('OUT_THRU week out of range for ' + id + ': ' + w); });
  TEAM_NOTES.forEach(t => { if (!Array.isArray(t) || !TEAM_NAMES[t[0]] || typeof t[1] !== 'string' || t[1].trim().length < 4) out.push('TEAM_NOTES entry is not ["TEAM","text"]: ' + JSON.stringify(t).slice(0, 60)); });
  (INJ_LOG || []).forEach(e => { if (!e || !/^\d{4}-\d{2}-\d{2}$/.test(e.d) || !pool[e.id] || !e.s || !e.n) out.push('INJ_LOG entry is not {d, id, s, n}: ' + JSON.stringify(e).slice(0, 80)); });
  Object.keys(ACTUAL).forEach(id => { const r = ACTUAL[id];
    if (!pool[id]) out.push('ACTUAL names a player who is not in the pool: ' + id);
    if (!Array.isArray(r) || r.length !== 9 || r[0] !== BASE_WEEK || typeof r[1] !== 'number' || !isFinite(r[1]) || !TEAM_NAMES[r[5]]) out.push('ACTUAL row is not [week, points, carries, catches, targets, "OPP", passing TDs, snap %, team] for this week: ' + id); });
  GAMES.forEach(g => { if (!TEAM_NAMES[g[0]] || !TEAM_NAMES[g[1]]) out.push('GAMES has an unknown team: ' + g[0] + ' at ' + g[1]); });
  if (typeof SCORES !== 'object' || !SCORES) out.push('SCORES is missing');
  else { Object.keys(SCORES).forEach(w => { if (!(+w >= 1 && +w <= BASE_WEEK)) out.push('SCORES has a week that is not played yet: ' + w);
      Object.keys(SCORES[w]).forEach(h => { const s = SCORES[w][h], n = x => typeof x === 'number' && x >= 0 && x === Math.round(x);
        if (!TEAM_NAMES[h] || !Array.isArray(s) || s.length < 2 || s.length > 3 || !n(s[0]) || !n(s[1])) out.push('SCORES entry is not "HOME": [away points, home points] in Week ' + w + ': ' + h); }); });
    Object.keys(SCORES[BASE_WEEK] || {}).forEach(h => { if (!GAMES.some(g => g[1] === h)) out.push('SCORES names a home team with no home game this week: ' + h); }); }
  allPlayers().forEach(p => { const e = evalPlayer(p); if (typeof e.proj !== 'number' || !isFinite(e.proj) || typeof e.val !== 'number' || !isFinite(e.val)) out.push('projection is not a number for ' + p.id); });
  return out;
}
(async () => {
  let chromium;
  try { chromium = require('playwright').chromium; } catch (e) { fail('browser', 'Playwright is not installed (npm install playwright)'); return; }
  const browser = await chromium.launch();
  for (const f of FILES) {
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } });
    await ctx.route('**/*', r => (r.request().url().startsWith('file:') ? r.continue() : r.abort()));
    const page = await ctx.newPage(), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto('file://' + path.join(ROOT, f)); await page.waitForLoadState('load');
    if (f === FILES[0]) (await page.evaluate(dataChecks, NOT_IN_POOL_OK)).forEach(x => fail('data', x));
    const tabs = await page.evaluate(() => Array.from(new Set(Array.from(document.querySelectorAll('[data-tab]')).map(b => b.getAttribute('data-tab')))));
    if (tabs.length < 10) fail(f, 'only ' + tabs.length + ' tabs found');
    for (const t of tabs) {
      const bad = await page.evaluate(tab => { try { showTab(tab); } catch (e) { return 'threw: ' + e.message; }
        const m = document.body.innerText.match(/.{0,40}\b(undefined|NaN)\b.{0,40}/); return m ? 'shows “' + m[0].replace(/\s+/g, ' ') + '”' : null; }, t);
      if (bad) fail(f + ' tab ' + t, bad);
    }
    const cards = await page.evaluate(() => {      // one card per position, plus everyone hurt or already scored
      const ids = {}, out = [];
      ['QB', 'RB', 'WR', 'TE', 'K', 'DST'].forEach(pos => { const p = allPlayers().filter(q => q.pos === pos)[0]; if (p) ids[p.id] = 1; });
      Object.keys(INJ).concat(Object.keys(ACTUAL).slice(0, 40), Object.keys(ROLE)).forEach(id => { ids[id] = 1; });
      Object.keys(ids).forEach(id => { try { if (!allPlayers().some(p => p.id === id)) return; pcardOpen(id); const m = document.querySelector('#pcardBody').innerText.match(/.{0,40}\b(undefined|NaN)\b.{0,40}/); if (m) out.push(id + ' card shows “' + m[0].replace(/\s+/g, ' ') + '”'); pcardClose(); } catch (e) { out.push(id + ' card threw: ' + e.message); } });
      return { n: Object.keys(ids).length, bad: out };
    });
    cards.bad.forEach(x => fail(f, x));
    errors.forEach(x => fail(f, 'script error: ' + x));
    console.log('check: ' + f + ' — ' + tabs.length + ' tabs, ' + cards.n + ' player cards, ' + errors.length + ' script errors');
    await ctx.close();
  }
  await browser.close();
})().catch(e => fail('check', e.message)).then(() => {
  if (fails.length) { console.log('check: FAILED'); fails.forEach(x => console.log('  ✗ ' + x)); process.exit(1); }
  console.log('check: all passed');
});
