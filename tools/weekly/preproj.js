// Pre-game projections of every player from older builds of the page (for ACC_PAST):
//   node tools/weekly/preproj.js out.json thu=old/index_thu.html sun=old/index_sun.html mon=old/index_mon.html
// Each label=file is a copy of index.html as it was before those games kicked off (git show <commit>:index.html > file).
// out.json: {label: {cur, n, date, players: {slug: [team, pos, projection]}}}
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const out = {}, args = process.argv.slice(3);
  const b = await chromium.launch();
  for (const a of args) {
    const label = a.split('=')[0], file = path.resolve(a.slice(label.length + 1));
    const ctx = await b.newContext(); const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e)));
    await p.route('**/*', r => { const u = r.request().url(); if (u.startsWith('file:') || u.startsWith('data:')) r.continue(); else r.abort(); });
    await p.goto('file://' + file); await p.waitForTimeout(800);
    out[label] = await p.evaluate(() => { var o = {}; allPlayers().forEach(function (pl) { var v = preProj(pl); o[pl.id] = [pl.team, pl.pos, v === null ? null : Math.round(v * 100) / 100]; }); return { cur: CUR, n: Object.keys(o).length, date: DATA_DATE, players: o }; });
    console.log(label, 'week', out[label].cur, 'players', out[label].n, 'data date', out[label].date, 'errors', errs.length);
    await ctx.close();
  }
  require('fs').writeFileSync(process.argv[2], JSON.stringify(out));
  await b.close();
})();
