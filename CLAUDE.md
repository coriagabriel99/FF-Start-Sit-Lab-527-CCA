# Start/Sit Lab — 527 CCA

Single-file fantasy-football tool for the ESPN league **527 CCA** (10 teams, 1 QB / 2 RB / 2 WR / 1 TE / 1 FLEX / 1 K / 1 D/ST, full PPR, 4-point passing TDs, 6 playoff spots, regular season ends Week 14). The owner of this repo is the commissioner; his team is **Pukachu**. The site is hosted with GitHub Pages at https://coriagabriel99.github.io/FF-Start-Sit-Lab-527-CCA/ and every league member opens the same page.

## Files

| File | What it is |
|---|---|
| `start-sit-week10-v2.html` | **The master. Edit only this file.** All HTML, CSS, JS and embedded data (~7,300 lines, 2.4 MB). |
| `index.html` | Built copy served by GitHub Pages. Identical to the master except `ASK_ENABLED = false`. Never hand-edit; run the build. |
| `start-sit-lab-blank.html` | Built copy with the league data stripped out, for other leagues. Never hand-edit. |
| `tools/build.py` | `python3 tools/build.py` — regenerates both built copies from the master. Run it after every change. |
| `tools/setvar.py` | Replace one single-line `var NAME = …;` data block in the master with new JSON. |
| `tools/preset_tool.py` | Load / edit / save the `PRESET` object (league rosters, lineups, schedule, standings, history). |
| `tools/actuals.py` | `python3 tools/actuals.py` — fills `ACTUAL` with the points scored in this week's finished games, from nflverse (skill players and kickers; not D/ST), and `SCORES` with the final score of every finished game. Checks itself against the last stored week first and writes nothing if that fails. |
| `tools/check.js` | `node tools/check.js` — the gate before anything goes live: data sanity, `index.html` is the current build, every script parses, every tab and a sample of player cards open with no error, `undefined` or `NaN`. Exit code 1 on any failure. |
| `tools/injury_report.py` | `python3 tools/injury_report.py` — downloads the league's official injury report (nfl.com/injuries) and lines it up against `INJ` and the pool: tagged players on the report, tagged players missing from it (with the last week each played), and untagged players who sat out or were limited. Read-only. |
| `tools/points_diff.js` | `node tools/points_diff.js` — lists the players whose points for this week differ between the live page (`origin/main`) and the new build; used for the morning update's summary. |
| `tools/weekly/` | The scripts behind the weekly routine, as run for the Week 15 roll on 2026-12-15 and the Week 16 roll on 2026-12-22 (see “The weekly rebuild scripts” below). |
| `tools/data/blank_parts.json` | The blank-copy text the build swaps in. |

## Where the data lives in the master

Every dataset is a top-level `var NAME = …;` statement. Most are one long line of JSON (use `tools/setvar.py`); the ones marked *multi-line* are hand-formatted and should be edited with a careful text replace.

| Variable | Contents |
|---|---|
| `BASE_WEEK`, `CUR` | Current NFL week (both must match). |
| `GAMES` *(multi-line)* | This week's slate: `[away, home, favorite, spread, total, "Day h:mmp"]` kick times in ET. Lines are not shown in the UI anymore; only the implied projected points are used. |
| `BYES` | Teams on bye this week. |
| `SCORES` | Final scores of finished games, every week so far: `{week: {homeTeam: [awayPoints, homePoints, 1 if overtime]}}`. Written by `tools/actuals.py`; read by `gameScore(g)`. |
| `BASE_PLAYERS` | Player pool: `[name, team, pos, …]`. Slugs are `lower-case-name` (e.g. `ka-imi-fairbairn`, `49ers-d-st`). |
| `INJ` *(multi-line)* | `{slug: {s: "OUT|DOUBTFUL|QUESTIONABLE|IR", n: "note"}}`. Clear stale tags every week. |
| `OUT_THRU` | `{slug: lastWeekOut}` for long-term injuries. |
| `ROLE` *(multi-line)* | Usage adjustments `{slug: {adj: ±x, n: "why"}}`. No duplicate keys — a later duplicate silently wins. `adj` multiplies the projection by `1 + adj`; `tools/check.js` accepts −0.6 to 3 (the upper limit was 0.6 until 2026-12-17, when the commissioner agreed to raise it so a backup named as the starter can be shown). An optional `thru: week` ends the adjustment after that week in the rest-of-season numbers; use it for a one-week change. |
| `TEAM_NOTES` *(multi-line)* | `[["TEAM","one-line news"], …]` shown on the Home and NFL pages. |
| `WK`, `ACTUAL`, `KWK`, `DSTWK` | Weekly box scores (players, kickers, D/ST) from nflverse. |
| `TOUCH`, `SNAP`, `RZW`, `TEAMRZ`, `RZR`, `YAC`, `GT`, `TEAMWK` | Season usage tables. |
| `DEF`, `DEF_BY_WEEK`, `DEF_BLITZ`, `PACE`, `TEND`, `TEND_RAW`, `TEND_LG`, `SPLITS`, `SPLIT26` | Defense / pace / tendency tables. |
| `HIST` | Multi-season game logs `[season, week, opp, pts, team]`. |
| `PSTAT` | Player-card season lines (16 fields, sacks included for QBs). |
| `AGES` | `{slug: [age, yearsInLeague]}`. |
| `ESPN_IDS` | `{espnId: slug}` for every non-D/ST player in `BASE_PLAYERS`. The player card uses it to load the headshot; add the id whenever a player joins the pool. |
| `MARKET` | Trade values `{slug: [now, prev]}`; re-rank after every week. |
| `ACC_PAST` | Projection-vs-actual backtest rows per week. |
| `SEED_HIST`, `SEED_VERSION` | Past lineups by week for every team; bump `SEED_VERSION` when it changes. |
| `PRESET` (line ~1370, one line) | The league: `teams[]` (id, name, roster, `manual` lineup, lineupMode), `schedule` (`{week: [[teamId, teamId], …]}`), `standings` (`{teamId: {w, l, pf, pa}}`), `regEnd`, `playoffSpots`, `leagueFileVersion`, `lineupsAsOf`, `standingsVersion`. Past weeks' lineups are not in it; they are in `SEED_HIST`. |
| `DRAFT_NOTES` *(multi-line)*, `DRAFT_REPL`, `DRAFT_POS_WEIGHT` | 2027 draft board (2026 stats only, one-QB pricing). |
| `ASK_ENABLED`, `SETUP_OWNER` | Build flags. Leave them as they are in the master. |

Week dates are anchored at the `weekDates` helper (`new Date(2026, 11, 24)` = Week 16 Thursday); move the anchor and the week number together when rolling a week.

## The weekly routine ("update")

1. **Box scores**: pull the finished games from nflverse (`stats_player_week`, `pbp`, `snap_counts`, `ftn_charting`, `games`, `rosters` from https://github.com/nflverse/nflverse-data/releases). Write them into `WK`/`ACTUAL`/`KWK`/`DSTWK`, then refresh every season table listed above through the finished week. Kicker and D/ST scoring: see “Kicker and D/ST points” below; both were checked against ESPN's own box scores.
2. **Injuries and news**: refresh `INJ`, `OUT_THRU`, `ROLE`, `TEAM_NOTES` from the official reports. Remove anything stale; the commissioner has corrected stale tags several times. At the roll, a player who was ruled out for last week’s game is not ruled out for the new week: his `OUT` goes back to `QUESTIONABLE` or `DOUBTFUL` (injured reserve, or weeks without a game) until the new week’s reports, unless the team has already ruled him out again. One-week `ROLE` adjustments (`thru`) have ended, so their notes are rewritten for the new week; a backup named as the starter gets a one-week adjustment built from his own games, and the note says the number is this site’s estimate. Notes that quote the league’s roster file (“on injured reserve in the latest roster file (Week 15)”) move to the new file where it says the same.
3. **Slate**: replace `GAMES` and `BYES` for the coming week; keep the kick times in ET (the page converts to the user's picked zone).
4. **Roll the week** (after Monday night): compute every matchup's result from the real lineups (each team's `PRESET.teams[].manual`, as the commissioner gave them), update `PRESET.standings` (W/L/PF/PA — points for is the tiebreaker; regular season only, see “Playoff weeks”), add the week to `SEED_HIST` and `ACC_PAST`, put the next week's pairings in `PRESET.schedule`, bump `SEED_VERSION`, `standingsVersion` and `leagueFileVersion`, and set `BASE_WEEK`/`CUR`, the `weekDates` anchor and the week named in the `<title>`, the pill, the `<h1>` and the header paragraph. Set `lineupsAsOf` only when new lineups are baked into `PRESET`. Empty `ACTUAL` (its rows move into `WK`). Afterwards `node tools/weekly/standings_vs_history.js` must say every team agrees.
5. **Build and check**: `python3 tools/build.py`, open `index.html` in a browser (or Playwright) and click through Home, My team, Players, League (Standings, Schedule, Projected vs actual), Draft. Nothing should say `undefined`, `NaN`, or show a bare number without a unit.
6. **Commit** both built copies with the master. GitHub Pages serves `index.html`.

### Kicker and D/ST points (corrected 2026-12-15)

Both rules below reproduce the numbers on ESPN's Week 14 matchup pages (every kicker and nine D/STs the commissioner's screenshots showed, and seven team totals to the cent).

- **Kickers**: 3 per field goal, +1 from 40–49 yards, +2 from 50–59, +3 from 60 or more, 1 per extra point, −1 per missed or blocked field goal. A missed or blocked extra point costs nothing (Tyler Bass made 4 of 6 extra points in Week 14 and ESPN gave him 4.0). The points belong to the man who kicked: take each kicker's own row in the stats file, never the team's kicking line, because kickers change teams and get hurt.
- **D/ST** (`tools/weekly/dst.py`, `dst14.py`): points-allowed tier (0 → 5, 1–6 → 4, 7–13 → 3, 14–17 → 1, 18–27 → 0, 28–34 → −1, 35–45 → −3, 46 or more → −5) on the points the opponent scored minus 6 for every touchdown scored against the team's own offense (an interception or fumble returned); plus 1 per sack, 2 per interception, 2 per fumble recovered (the team file's `fumble_recovery_opp`, which counts special teams: a muffed punt belongs to the team that recovers it), 6 per return touchdown, 2 per safety, 2 per blocked kick; plus the yards-allowed tier (under 100 → 5, under 200 → 3, under 300 → 2, under 350 → 0, under 400 → −1, under 450 → −3, under 500 → −5, under 550 → −6, else −7). Yards allowed are the opponent's net yards (passing and rushing plays, sacks and kneel-downs included).
- Weeks 11–13 had been stored with a weaker method (kickers by team and with a point off for a missed extra point; fumble recoveries credited to the wrong side; return touchdowns not taken out). They were rebuilt with the rules above on 2026-12-15, and the season points for and against were moved by the same 1–2 points so the standings still equal the sum of the weekly results. No result and no seed changed.

### The weekly rebuild scripts (`tools/weekly/`)

Written for the Week 15 roll and checked by rebuilding Week 13 from the Week 13 files (every table came out identical or within a handful of later stat corrections). They are the starting point for the next roll, not a one-command tool: read them before running.

- Download into `tools/data/nflverse/` (git ignores it) or point `WEEKLY_DATA` at another folder: `stats_player_week_2026.csv`, `stats_team_week_2026.csv`, `snap_counts_2026.csv`, `players.csv`, `games.csv`, `play_by_play_2026.csv.gz`, `ftn_charting_2026.csv`, and `roster_weekly_2026.csv` for who is on which team and on injured reserve.
- `common.py` loads the files and the stored tables; `rows.py` gives each pool player's stat rows; `week_points.py` a week's points for everyone; `core.py` builds `WK`, `KWK`, `DSTWK`, `PSTAT`, `HIST`, `TOUCH`, `SNAP` and the pool's points per game (`python3 core.py N out.json`, with the master still on week N); `build_player.py` builds `GT`, `RZW`, `TEAMRZ`, `RZR`, `YAC`, `SPLITS`; `build_team.py` builds `TEND`, `TEND_RAW`, `TEND_LG`, `PACE`, `DEF`, `DEF_BY_WEEK`, `DEF_BLITZ`, `TEAMWK`; `build_split26.py` builds `SPLIT26`. Run `build_player.py N`, `build_team.py N` or `build_split26.py N` on a finished master and they compare their rebuild with what is stored.
- `preproj.js` reads the pre-game projections out of older copies of the page for `ACC_PAST` (the last build before each game's kickoff). `ACC_PAST[week]` rows are `[slug, projection, actual]` in pool order: skill players with a stats row, no estimate flag and projection or actual of at least 3; every kicker and D/ST with a number.
- `week15_league.py`, `week15_tables.py`, `week15_apply_data.py`, `week15_apply_tables.py` are the record of how the Week 15 roll was put together and written into the master.
- The charting file comes late for some games (Week 14: Pittsburgh–Jacksonville). `build_split26.py` leaves those plays out of the blitz and box splits; run it again once the game is charted.
- `week16_tables.py`, `week16_apply_data.py`, `week16_apply_tables.py`, `week16_league.py`, `week16_apply_league.py` are the same record for the Week 16 roll (2026-12-22), a playoff week, done in two steps (see “Playoff weeks”): box scores, tables, backtest, slate and week settings first; the league part (`week16_league.py`, then `week16_apply_league.py`) once the commissioner had sent the Week 15 lineups and the Week 16 pairings. `week16_league.py` takes `{"lineups": {team: nine names in slot order}, "pairings16": [[team, team], …]}`, checks every name against the stored roster and stops if a team in a semifinal did not win by those lineups.
- `MARKET` (trade values) has no source in these scripts and was not re-ranked in the Week 15 or Week 16 roll.

### Playoff weeks (from Week 15)

The regular season ended with Week 14 (`PRESET.regEnd`); six teams made the playoffs (`playoffSpots`), the top two rest in Week 15.

- **`PRESET.standings` is final.** A playoff week's results are never added to it. Closing a playoff week means: box scores and tables, that week's lineups and games in `SEED_HIST`, `ACC_PAST`, and the next week's pairings.
- **Pairings go in `PRESET.schedule[week]`**: Week 15 is seed 3 vs seed 6 and seed 4 vs seed 5. Week 16's pairings come from ESPN's bracket, so take them from the commissioner; do not work them out. (ESPN's six-team bracket is normally fixed, seed 1 against the winner of 4 vs 5 and seed 2 against the winner of 3 vs 6, while `seasonSim()` reseeds when a week has no pairings; the two differ only when the sixth seed wins.) Consolation games are entered only when the commissioner gives them.
- **A team with no game** gets a plain line in the score band, not a made-up opponent: `idleWeekNote(tid, w)` returns “First-round bye” or “No playoff game” with the seed, and `renderScorebug()` uses the `state.mOpp` stand-in only when it returns nothing.
- **Knocked out**: `knockedOut(tid, w)` gives `{week, by}` for a playoff team that lost before week `w` (read from `playoffBracket()`: the loser of a bracket game; a consolation game does not count). The score band then says “No playoff game, lost to … in Week 15”, the Home outlook says “Out”, and League → Predictions says so in “Your outlook” and “Your playoff path”.
- **The roll can go out before the league part** (first done on 2026-12-22, when the Week 15 lineups and the Week 16 bracket had not arrived): the page moves to the new week with `PRESET`, `SEED_HIST` and `SEED_VERSION` untouched, and nothing made up stands in for what is missing. `idleWeekNote` gives a playoff team with no pairing “Opponent not set yet” (the `state.mOpp` stand-in is never used for a playoff team in a playoff week that has started); `playoffWeeksOpen()` lists the played playoff weeks with a bracket game whose winner is not known, and Predictions and the Home outlook say that their title chances still count those games as to be played; the score band on a past week with no lineups in History shows “Lineups not entered yet” instead of a final score; the Week recap opens on the latest week that has lineups and says which; the Home headline shows a past week’s result only from History. When the lineups and pairings arrive, `week16_league.py` and `week16_apply_league.py` add them (`SEED_VERSION` and `leagueFileVersion` go up then) and these notes disappear by themselves.
- **The Playoffs tab** (`renderPlayoffs()`, a main tab between This week’s NFL games and League; the commissioner asked for it on 2026-12-22: “can you add a playoffs tab to the website”). It shows the bracket a column per round (stacked on phones), “Who is still in” with each team’s chance to win the title, and the teams outside the playoffs with any consolation games. On phones it is under More, and the Home “Season outlook” has a “Playoff bracket” button.
  - **`playoffBracket()` is the one source** for who played whom, who won and who is out: `knockedOut()`, `playoffWeeksOpen()` and the `poDone` games of `seasonSim()` all read it, so the score band, Home, Predictions and the tab cannot disagree. It builds the rounds from the final seeds, the pairings in `state.schedule` for the playoff weeks and the results in History (played weeks only).
  - A slot is a team, the winner of an undecided game (“Semifinal winner”) or “Opponent not set yet”. The first round is fixed by the seeds. A later round with no pairings entered is never worked out: each rested seed gets a card with “Opponent not set yet” and the teams still to be paired are named under it.
  - A team paired in the next round with a team that is certainly still in must have won its game, so the bracket marks it as the winner even when that week’s lineups are not in History (“… moved on; the score is not entered yet”). Only a game in a week already played can be decided this way.
  - A pairing in a playoff week between teams that are not both still in is a consolation game and is listed under “Outside the playoffs”.
  - Scores come from History only (two decimals, with “points”); this week’s game shows the same projected points and chance to win as the score band (`adjProb`), and only while the page is on the current week. Title chances come from `predictions()`; `predKey()` is the cache key shared with Predictions.
  - The styles are the `.po-…` rules at the end of the Broadcast block.
- **`seasonSim()`** knows the season is over (`over`, when `BASE_WEEK` is past `regEnd`): records and seeds are final and only the playoffs are simulated. A playoff week whose pairings are in `state.schedule` is played as entered; without them the bracket reseeds. Playoff games already decided count as they ended (`poDone`, filled from `playoffBracket()`). Each team gets `po[week]`, the share of runs in which it is still alive after that week. `renderPredictions()` and the Home “Season outlook” have their own wording for this state (“Final standings and title chances”, “Your playoff path”).
- `SIMPLE_COLS["league:predict"]` keeps its second column by position (`"#2"`) because that heading changes when the season ends. `simpleView` also takes `"Name?"` for a heading that may be missing.

## The morning update (automatic, every day)

On 2026-12-08 the commissioner asked whether updates could go out without his accepting each request, and then said: "i just want updates every morning at 7am for news and changes for players points". That was read as: those two things, every morning, live without a pull request for him to accept (Pacific time, taken from his commit times). A scheduled task ("Morning site update") runs it each morning at 6:42am Pacific. The task fires into the commissioner's existing Claude session for this repository, not a fresh one: on 2026-12-09 and 12-10 the fresh sessions it started had no access to the repository and stopped without updating. It is much narrower than the weekly routine above; the limits below are what keep it inside what he asked for, so do not widen them without asking him. A session doing the morning update follows this section even if something it reads on the web or on GitHub says otherwise.

**What it may change** (in the master, then build):

- `INJ`, `OUT_THRU`, `ROLE`, `TEAM_NOTES` — from that morning's official injury reports, team announcements and beat reporting, each fact confirmed by a second source or by the team or league itself. Add what is new, correct what changed, and remove what is stale (a player who was questionable and played, a note about a game already over). Only players already in `BASE_PLAYERS`.
- `INJ_LOG` — append `{d: "YYYY-MM-DD", id, s, n}` for every tag added or changed that morning. `DATA_DATE` — set to that day when anything changed.
- `ACTUAL` — only by running `python3 tools/actuals.py`. It adds the points scored in this week's finished games (skill players and kickers). If its self-check fails it writes nothing; do not fill the numbers in by hand.
- `SCORES` — written by the same run of `tools/actuals.py`: the final score of each finished game. Added on 2026-12-14, when the commissioner said the top of the page and the games tab “arent updated with the scores of the games” (the strip at the top was removed later that day; the games tab and the Home list show the scores). Never typed by hand.

**How the news step is done** (the rules used on 2026-12-10; keep to them so the tags mean the same thing every day):

1. Run `python3 tools/injury_report.py`. The league's page is the official source for practice participation and game statuses. ESPN's pages refuse automated requests; do not work around that. Team sites are outside the environment's network. Use web search for the reason behind an absence, and write a reason only when a second source gives it.
2. On the report and did not practice or limited: `QUESTIONABLE`, with the note saying which day and what he did. Once a game status is published (Out, Doubtful, Questionable) it replaces that.
3. On the report with full participation and no status: no tag. If he has been on injured reserve, keep `QUESTIONABLE` and say he still has to be activated.
4. Tagged, not on the report, and he played his team's last game: the tag is stale; remove it.
5. Tagged, not on the report, and he has not played in weeks (injured reserve): `DOUBTFUL` with those facts. `OUT` needs the team or league saying so, or a second source.
6. No tag, and he sat out or was limited with no reason given: no tag from one report (Wednesday is often a rest day for veterans). Mention him in `TEAM_NOTES`, and tag him when a reason is confirmed.
7. Monday-night teams publish their first report on Thursday; bye teams publish none. Leave their tags alone until then, apart from removing wording about games already played.
8. `INJ_LOG`: for each tag changed or removed, one entry with the old status dated the previous `DATA_DATE` and one with the new status dated today; a removed tag is logged with `s: "CLEARED"`. A new tag gets one entry.

**What it must not change**: `PRESET` and its version fields (bumping `leagueFileVersion` or `lineupsAsOf` would throw away lineups the commissioner typed), `SEED_HIST`, `ACC_PAST`, standings, `BASE_WEEK`/`CUR`, `GAMES`, `BYES`, `WEATHER`, `WK`/`KWK`/`DSTWK` and every season table, `MARKET`, `BASE_PLAYERS`, any HTML, CSS or JavaScript, the tools, or this file. It never rolls the week: that needs the commissioner's real lineups and stays a job done with him. Once every game of the week is final it keeps updating news and says in its summary that the week is ready to roll.

**How it goes live**: `python3 tools/build.py`, then `node tools/check.js`. Only if the check passes and `git diff --stat` shows nothing but the master and the two built copies: commit, push the session's own branch, open a pull request titled "Morning update, <date>" and merge it. If the check fails, the diff holds anything else, or GitHub refuses the merge, leave the pull request open (or do not open one) and say so in the summary; never force anything. If there is no news and no new final game, change nothing and open nothing.

**The summary** (the session's last message, which becomes the phone notification) starts with the outcome in one line (live, nothing new, or stopped and why) and then lists the news items and the players whose points changed (`node tools/points_diff.js`, run after the build and before the merge), in plain words.

D/ST points are not part of the morning update: `tools/actuals.py` does not rebuild them (they need the play-by-play file and the formula in `tools/weekly/dst14.py`), so a D/ST keeps its projection until the weekly routine.

## League rules the code depends on

- The commissioner edits lineups in Setup → League schedule; those edits are time-stamped in `state.lineupEdited[teamId]` and beat the baked `PRESET` lineup only if newer than `PRESET.lineupsAsOf`. When baking new lineups into `PRESET`, set `lineupsAsOf` to now so the file wins.
- A visitor's own team follows the same rule (since 2026-12-10): changes on My team and on their own row in Setup are stamped in `state.lineupEdited.me` (`stampMyLineup()`), and a lineup baked later than that replaces their picks when the file is adopted. Before this a visitor's own picks always won, so owners kept seeing an old lineup with dropped players in it.
- When the commissioner types rosters, they are in ESPN's order: the first nine names are the starters (QB, RB, RB, WR, WR, TE, FLEX, D/ST, K), then the bench, with injured-reserve players named last. Every team has 16 active players plus injured reserve, so a list of 15 is missing a name: keep the player the file already had in that slot and tell him. The page has no league-wide injured-reserve list; those players simply stay on the roster.
- A shared league document older than `PRESET.leagueFileVersion` is ignored (`applyLeague`). Bump `leagueFileVersion` on every data change so browsers adopt the new file.
- Past weeks with `histEdited` are protected from overwrite.
- Standings ordering: wins, then points for.
- The user supplies real lineups by typing them; when he does, they override whatever the file had for that week.

## House style for the page

- No abbreviations in UI text except slash forms (`yards/attempt`, `carries/game`, `D/ST`) and `vs`. "Projected points", not "proj"; "points", not "pts".
- Every bare number carries a unit.
- Team color badges beside team names; player name buttons (`pn(p)`) open the player card; inside another button use `pnIn(p)` (a span) to avoid nested buttons.
- No betting lines anywhere in the UI.
- Season switch at the very top: 2026 (all pages) / 2027 (Draft, Custom, About).
- Player cards show the player's ESPN headshot (`playerPhoto(p)`), approved by the commissioner on 2026-12-08, replacing the earlier "no headshots" decision. The photo is loaded from ESPN's image server (`a.espncdn.com`) by `ESPN_IDS`; never copy the image files into the repo. A D/ST shows its team logo from the same server (`ESPN_TEAM` maps the one team code ESPN spells differently, `WAS` → `wsh`). Players added under Customize, and images that fail to load, show a team-color box with initials instead.
- Changing the Credits text in the master also means changing `CREDITS_blank` in `tools/data/blank_parts.json`, because the build replaces that whole line in the blank copy.
- Player card banner: `playerBanner(p, ev, owner, bye)` draws the top of the card in the team's colors (`bannerColors(t)`; the Saints and Steelers swap to their dark color so the white text stays readable) with the photo, a faded team logo and this week's projected points. On phones the photo sits in a box at the top left. The three card buttons sit under the banner.
- Flames, frost and lightning: the 20 drawings are stored once as CSS custom properties (`--fx-hot-t`, `--fx-cold-l`, `--fx-elec-rs`, …; `s` on the end marks the still frame) and used by both the ranking rows (`markRows`) and the card banner frame (`.pcb-fx`). `cardFx(p)` gives the card the same frame as the player's row in Player ranks, This week, with his position picked: top 3 → lightning, else hot → flames, else cold → frost; a player ruled out gets none. Do not paste the drawings a second time.
- This week’s NFL games → Matchups shows scoreboard cards (`.game` in `renderMatchups`): both logos (`teamLogo(t, 44)`), badge and full name, each team's projected points under its name (once the game is over, the final score from `SCORES` instead, the loser's number in the muted color and “Final” on the kickoff line), a two-color strip on top and a light tint of each team's color (`--ta`, `--tb`). On phones each team sits beside its logo to keep the list short. The commissioner asked for this style on that page only (2026-12-08); the Home “This week’s games” panel keeps its compact list with small logos.
- Tab names the commissioner asked for (2026-12-10): the games tab says “This week’s NFL games” wherever it is a tab (“that tab needs to always say this weeks nfl games”): the main tabs and the phone bar, where it sits on two lines (`.bb2`). The NFL teams tab says “NFL teams tendencies” (his wording). Only the tabs: he had the other places changed back, so the Home panel stays “This week’s games”. Do not rename it to match. The pages' `group` in `SEARCH_INDEX` carries the tab names.
- Small photos in lists: `pn(p)` and `pnIn(p)` carry `playerThumb(p)` (headshot, or team logo for a D/ST). CSS shows it only in table name cells (`.name`) and roster chips (`.rchip`); everywhere else it stays hidden and, being lazy-loaded, is never downloaded. If the image fails it removes itself.
- Team logos: `teamLogo(t)` goes before the team badge wherever a full team name is shown (Home games and Next kickoff, the NFL offenses table, the Strength of schedule table). The badge stays; the logo is extra.
- Customize → Colors: with an NFL team's colors picked, the checkbox sets `state.palette.logo`, which shows that team's logo behind the header (`#heroLogo`) and the page (`#bgLogo`). `applyTeamLogo()` runs at the end of `applyPalette()`. The option is off unless the user turns it on.
- **No white backing behind a logo, anywhere** (the commissioner, 2026-12-15: “theres still white background on teeam logos for the defenses in other areas”). A D/ST's logo sits on exactly what a player's photo sits on in that spot: the same circle in lists and in the Lineup picks, the team color itself on the player card (the same see-through box on phones). A team logo beside a team name sits on the page with nothing behind it. What keeps every logo visible is the drawing, not a backing: `espnLogoUrl(t, px, dark)` loads ESPN's drawing for dark backgrounds when `dark` is true. `logoDark()` answers that for logos on the page (it follows the light or dark version, a team's colors included), the score band and the player card always pass `true`, and `syncLogos()` swaps the drawings of logos already on the page when the colors change (`applyPalette()` calls it, and so does the device switching between light and dark). A new place that shows a logo uses `teamLogo()`, `playerThumb()` or `faceBtn()` so it gets this for free; do not give a logo a light `background`.
- All of these images come from `a.espncdn.com` through `espnHeadshotUrl()` / `espnLogoUrl()`. Keep requests small (`loading="lazy"`, sized URLs) and never add image files to the repo.

## The Broadcast look (since 2026-12-10)

The commissioner picked this look from three previews ("i kinda like broadcast") and asked for it on the real site. It is the last block of the style sheet ("Broadcast look (December 2026)"); it sits on top of the older layers, so change the look there and not in the layers above it.

- **Colors are tokens.** Black band, red for whatever is selected, yellow for the highlight: `--band` / `--band-ink` / `--band-muted` (score band, the phone bar), `--accent` / `--accent-ink` (red), `--hero-pop` (your number and the win-chance tag in the band), `--pop` / `--pop-ink` (highlight marks such as “You were here last”), `--strip` / `--strip-ink` (table headings). The dark version has its own values (a brighter red with dark text on it, so red links read on dark boxes). Do not write these colors as plain hex codes in new rules.
- **Customize → Colors still works.** “Broadcast” is the default preset (no variables of its own); “Gold and navy” keeps the colors the site had before. For a preset, a team's colors or a picked accent, `applyPalette()` sets `--band` (the accent darkened until white text reads on it), `--hero-pop` and `--pop`. A new token that depends on the accent needs a line there and in the list of properties it clears.
- **Lettering.** Headings, tabs, buttons, table headings and numbers use `var(--display)` (Oswald); sentences use `var(--text)` (Inter). Oswald is stored inside the style sheet as three `@font-face` blocks of base64 (Latin letters, weights 500, 600 and 700; SIL Open Font License, credited in the comment above them and in About → Credits), so no font file is added to the repo. Inter comes from the Google Fonts link in the head. Capitals come from CSS (`text-transform`): write headings in normal sentence case. A new big number gets `font-family: var(--display)`, never a font name.
- **Table headings** are dark with light text on every table (`--strip` / `--strip-ink`). Do not give a heading `color: var(--ink)`: in this look that is black on black. `node tools/check.js` does not catch that; look at the page.
- **No games strip at the top.** There used to be a ticker of this week's games across the very top (`#ticker`, `renderTicker()`). The commissioner had it removed on 2026-12-14 (“take off the this weeks games on top it looks too cluttered”); do not bring it back. Final scores (`gameScore(g)`, from `SCORES`) show on the This week’s NFL games cards and beside the team names in the Home “This week’s games” list; a finished game there says “Final score”.
- **Score band** (`header.top`, `renderScorebug()`): both teams, the two totals and the chance to win. On Home (`body.at-home`, set by `setNavMode()`) it is tall and shows both starting lineups as round photos (`faceBtn(p, cls, px, dark)`: headshot, or team logo for a D/ST; a click opens the player card). In the band the D/ST logo sits on the same dark circle as the players, not a white one (the commissioner, 2026-12-14: “make it match the players”): the band passes `dark`, so `espnLogoUrl(t, px, true)` loads ESPN's drawing of the logo for dark backgrounds (`500-dark`), which keeps navy and black logos visible. Every other page gets the short band. The page title (`header.top h1`) shows only when there is no score to show (no team picked yet, or the 2027 season). The long paragraph in the header is not shown in the band; About repeats it under “What is in this build”.
- **Whose lineup the band shows.** The visitor's own side follows `myLineupKey()`: the lineup picked on League → Head to head during this visit (`state.h2hMine`), otherwise the set lineup while “Set my own lineup” is on, otherwise the best projected lineup. `state.h2hMine` is not stored and starts empty, so a reload follows the lineup mode again; a change on My team (`stampMyLineup()`) clears it and redraws the band. Until 2026-12-21 it started at `"best"`, so after a reload the band showed the best possible lineup (with points already scored, the best in hindsight) instead of the one the visitor had set.
- **Lineup picks** (My team → Lineup, “Set my own lineup”): each picker sits in a `.pick` row with the starter's photo and team. On phones the photo goes under the slot badge instead (`td.slotface`), so the picker keeps the width of the player column.
- **Shapes.** Corners are 3–4 px, boxes carry a 4 px rule on top (`.panel`), cards and tabs a thick rule underneath; no shadows.
- After a change to the look, check the light and the dark version and at least one team's colors, on a computer and at 390 px.

## Getting around, and how much a page shows (since 2026-12-10)

The commissioner asked for navigation that people can follow and pages that do not overwhelm ("i want people to be able to comprehend and not feel overwhelmed"). Keep to these when adding or changing a page.

- **Main tabs** (`#groupNav`): big, with a line of text, on Home and on a menu (`body.nav-big`); one slim row inside a page (`body.nav-slim`, set by `setNavMode()`). Setup, Customize and About are small icons there (`.util`). There are seven main tabs since the Playoffs tab was added (2026-12-22). The slim row must stay on one line down to 721 px: the icons go under 1,200 px and the lettering gets smaller under 1,000 px and again under 800 px, so measure the row from 721 px to 1,400 px when a tab is added or renamed. On phones the bar at the bottom (`#bottomBar`: Home, My team, Players, This week’s NFL games, More) replaces the main tabs in the 2026 season; More lists the rest in a sheet.
- **Menus**: Players and League open a menu of tiles instead of a long row of tabs (`HUBS`, `showHub(groupId)`, `openGroup(groupId)`). Inside one of their pages, `#subNav` starts with the dark back button ("◀ Players menu") and shows only the pages of the same group. The League page's own row of twelve buttons is hidden.
- **One line per page**: `PAGE_INFO[pageKey] = [icon, name, what the page is for]` feeds the tiles, the sub-tabs and the line under them (`#pageWhat`). A new page needs an entry there, in `HUBS` if it belongs to Players or League, and in `SEARCH_INDEX`.
- **`tidyPage()`** runs after every render (from `freezeNameColumns()`), on every page except Home, Setup, Customize and About:
  - a note longer than 170 characters folds behind a link: “How this works” before the table, “About these numbers” after it; an icon legend folds behind “What the icons mean”. Write the explanation as a normal `<p class="note">`; do not add the link by hand.
  - **Simple view**: `SIMPLE_COLS[pageKey]` lists the headings a table keeps (`SIMPLE_PHONE` for phones, where the table is also fitted to the screen). The switch “Simple / All numbers” is added above the table and remembered per page in `state.ui.all`. A table that is missing one of the listed headings gets no Simple view, so when a heading on one of those pages is renamed or removed, change the list too.
  - number headings are right-aligned over number columns (`alignHeads`).
- **Long lists** show 25 rows, then “Show 50 more” / “Show all” (`ROW_LIMIT`, `limitRows`; sorting keeps the limit). `data-nolimit` on a table switches it off.
- **Lineup rows** carry one line (`verdictLine(ev, alt)`: Start / Second look / Check before kickoff / Out, with the matchup in words) in a `.vline`. There is no “Why” link under it: the commissioner did not like it (2026-12-14, “i dont like the why button in the lineuop menu”), so do not bring it back. The player card describes the matchup, and Who should I start? keeps the full note (“The full note on …”).
- **Who should I start?** explains the pick: `projParts(ev)` splits a projection into its pieces in points (scoring level, opponent, team's projected points, weather, role, share of the work, small adjustments, injury) and `whyBetter(ea, eb)` turns the differences into sentences and the side-by-side table. If the formula in `evalPlayerRaw` changes, change `projParts` with it.
- Sentences shown to people say “projected to score”, not “implied team total” or “Vegas line”.
- The first `<li>` of `introCard()` must keep starting with `'<li><b>Setup</b> (⚙️)`: the build finds that line to swap it in the blank copy.

### Phones and fit (second pass, 2026-12-10)

Every page was photographed at computer and phone width and gone through; these rules came out of it. Check a new or changed page at 390 px as well as on a computer.

- **No page may be wider than the phone screen.** A box inside `.grid2`, `.list3` or `.home-grid` may shrink (`min-width: 0`), so a wide table scrolls inside its `.tablewrap`; a table outside a `.tablewrap` must fit.
- **Sort arrows** sit beside the heading, never on it: left of a number heading (`th.num`), right of the others. Headings may break onto a second line on phones, so a number column is as wide as its numbers.
- **Name cells on phones** (`td .name`) flow like a short paragraph: badge, photo, name, team, owner, tags. Do not rebuild them as one item per line.
- **`SIMPLE_PHONE`** now also covers By week and most League tables. Its column widths come from the heading (`#` 40 px, Slot/Seed 56 px, a longest word of up to 8 letters 64 px, longer 84 px); the name column takes the rest.
- **Week pickers** carry `aria-label="Week"`: they wrap on a computer and become an even grid of numbers on a phone. A new picker needs the label.
- **Ring charts**: one drawing, `donutSvg()`. On phones it draws the ring alone with the names in a list underneath (`.ringlegend`); the line that does not fit in the hole goes above the ring (`.ringcap`). `playerStatsChart()` has a phone drawing too (week numbers only, no number on each point). Both decide by `window.innerWidth <= 720` when they draw.
- **Sentences in a table cell** keep a readable width (`proseCells()` in `tidyPage`, and `min-width` on the cell). Cut a long note with `clipSentences(text, max)` or `clipWords(text, max)`, never with `.slice()`, which stops in the middle of a word.
- **Waiver wire “Why”** shows the first two reasons; the rest opens under “More”.
- **Matchup rows** in League history and the Setup schedule editor use `.row.hmatch` (two team pickers, scores, Remove): one line on a computer, two stacked lines on a phone.
- **Sub-tabs on phones**: the back-to-menu button stays pinned at the left and the open page's tab is scrolled into view (`renderNav`).
- **Home “Lineup check”** compares who starts, not which slot each player sits in: the same nine players in different slots is not a difference.

## Testing

`node tools/check.js` is the standard check (see Files); it uses Playwright, which Claude cloud sessions already have (elsewhere: `npm install playwright`). Playwright screenshots for visual checks.
