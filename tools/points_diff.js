#!/usr/bin/env node
/* Which players' points for this week changed between the live page and the new build.

     node tools/points_diff.js                 compares origin/main's index.html with the index.html on disk
     node tools/points_diff.js old.html new.html

   Prints one line per player whose number moved by half a point or more
   (projected points, or points scored once his game is final), biggest
   moves first, rostered players marked with their league team. Used for
   the morning update's summary. Needs Playwright; uses no network. */
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const ROOT = path.dirname(__dirname);
let [oldFile, newFile] = process.argv.slice(2);
if (!newFile) {
  newFile = path.join(ROOT, 'index.html');
  oldFile = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'points-')), 'old.html');
  fs.writeFileSync(oldFile, execFileSync('git', ['-C', ROOT, 'show', 'origin/main:index.html'], { maxBuffer: 64 * 1024 * 1024 }));
}
function snapshot() {                         // runs inside the page
  const out = {};
  allPlayers().forEach(p => { const e = evalPlayer(p), o = typeof ownerName === 'function' ? ownerName(p) : '';
    out[p.id] = { name: p.name, team: p.team, pos: p.pos, owner: o || '', v: e.bye ? null : Math.round((e.val || 0) * 10) / 10, final: !!e.final, out: !!e.out, bye: !!e.bye }; });
  return out;
}
(async () => {
  const { chromium } = require('playwright'), browser = await chromium.launch(), shots = [];
  for (const f of [oldFile, newFile]) {
    const ctx = await browser.newContext();
    await ctx.route('**/*', r => (r.request().url().startsWith('file:') ? r.continue() : r.abort()));
    const page = await ctx.newPage(); await page.goto('file://' + path.resolve(f)); await page.waitForLoadState('load');
    shots.push(await page.evaluate(snapshot)); await ctx.close();
  }
  await browser.close();
  const [a, b] = shots, rows = [];
  Object.keys(b).forEach(id => { const x = a[id], y = b[id]; if (!x || x.v == null || y.v == null) return;
    const d = y.v - x.v; if (Math.abs(d) < 0.5 && x.final === y.final && x.out === y.out) return;
    rows.push({ d, text: y.name + ' (' + y.team + ' ' + (y.pos === 'DST' ? 'D/ST' : y.pos) + (y.owner ? ', on ' + y.owner : ', free agent') + '): ' +
      x.v.toFixed(1) + ' projected points → ' + y.v.toFixed(1) + (y.final ? ' points scored' : ' projected points') + (y.out && !x.out ? ' (ruled out)' : !y.out && x.out ? ' (no longer out)' : '') }); });
  rows.sort((p, q) => Math.abs(q.d) - Math.abs(p.d));
  console.log('points_diff: ' + rows.length + ' players changed by half a point or more' + (rows.length > 40 ? ' (40 biggest shown)' : ''));
  rows.slice(0, 40).forEach(r => console.log('  ' + r.text));
})().catch(e => { console.error('points_diff failed: ' + e.message); process.exit(1); });
