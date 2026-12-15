// node tools/weekly/standings_vs_history.js [page.html]
// Each team's points for and against in the standings beside the sum of its weekly results in History
// (regular season only). Every difference must be 0 after a roll. Exit code 1 otherwise.
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage(); const errs = [];
  pg.on('pageerror', e => errs.push(String(e)));
  await pg.route('**/*', r => { const u = r.request().url(); if (u.startsWith('file:') || u.startsWith('data:')) r.continue(); else r.abort(); });
  await pg.goto('file://' + path.resolve(process.argv[2] || path.join(__dirname, '..', '..', 'index.html'))); await pg.waitForTimeout(1500);
  const out = await pg.evaluate(() => {
    var ids = allTeamIds().filter(function (i) { return standingOf(i).g; }), sum = {}, pa = {}, last = Math.min(BASE_WEEK - 1, state.regEnd || 14);
    ids.forEach(function (i) { sum[i] = 0; pa[i] = 0; });
    for (var w = 1; w <= last; w++) (weekResults(w) || []).forEach(function (r) { if (r.a in sum && r.b in sum) { sum[r.a] += r.pa; sum[r.b] += r.pb; pa[r.a] += r.pb; pa[r.b] += r.pa; } });
    return ids.map(function (i) { var s = standingOf(i); return [teamNameById(i), s.w + '-' + s.l, s.pf, +sum[i].toFixed(2), (+(sum[i] - s.pf).toFixed(2) || 0), s.pa, +pa[i].toFixed(2), (+(pa[i] - s.pa).toFixed(2) || 0)]; });
  });
  let bad = errs.length;
  for (const r of out) { if (r[4] || r[7]) bad++; console.log(r[0].padEnd(28), r[1], '| points for', r[2], 'History', r[3], 'difference', r[4], '| against', r[5], 'History', r[6], 'difference', r[7]); }
  console.log(bad ? 'standings_vs_history: ' + bad + ' problems' : 'standings_vs_history: all ' + out.length + ' teams agree', errs.slice(0, 3).join(' '));
  await b.close(); process.exit(bad ? 1 : 0);
})();
