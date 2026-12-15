#!/usr/bin/env python3
"""Points scored in this week's finished games, from nflverse.

    python3 tools/actuals.py            # download, self-check, write ACTUAL into the master
    python3 tools/actuals.py --dry      # same, but only print what would change
    python3 tools/actuals.py --check    # self-check only
    python3 tools/actuals.py --week 13  # show what an earlier week would give (never written)

Fills `ACTUAL` for the current week (`BASE_WEEK`) with one row per pool
player whose team has finished its game:

    slug: [week, points, carries, catches, targets, "OPP", passing TDs, snap %, team]

Covers quarterbacks, running backs, wide receivers, tight ends and kickers.
D/ST points are NOT rebuilt here (they need the play-by-play file; the
weekly update does them with tools/weekly/dst14.py), so a D/ST keeps its
projection until then.
Rows already in ACTUAL for this week that the rebuild does not produce
(a D/ST typed in by hand, say) are kept.

A game counts as finished only when nflverse has both its final score and
player rows for both teams, so a half-posted game is never written as zeros.

Also fills `SCORES` with the final score of every finished game through
this week: SCORES[week][home team] = [away points, home points], with a
third item 1 when the game went to overtime. The games tab and the Home
games list show them.

Self-check: the last finished week is rebuilt the same way and compared
with the rows stored in WK and KWK. If fewer than 97% of the player rows or
90% of the kicker rows come out identical, nothing is written and the exit
code is 2. (A few rows always differ: later stat corrections.)

Scoring is what nflverse calls PPR with 4-point passing touchdowns, which
is this league's scoring. Kickers, as ESPN scores them in this league: 3 per
field goal, +1 from 40-49 yards, +2 from 50-59, +3 from 60 or more, 1 per
extra point, -1 per missed or blocked field goal. A missed or blocked extra
point costs nothing (ESPN's Week 14 box scores: a kicker who made 4 of 6
extra points scored 4.0). A kicker's points go to the man who kicked, under
his own name, whatever team the pool lists him on.
"""
import csv, json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setvar

SEASON = 2026
BASE = "https://github.com/nflverse/nflverse-data/releases/download/"
FILES = {
    "stats": "stats_player/stats_player_week_%d.csv" % SEASON,
    "snaps": "snap_counts/snap_counts_%d.csv" % SEASON,
    "players": "players/players.csv",
    "games": "schedules/games.csv",
}
TEAM = {"LA": "LAR"}          # nflverse code -> code used on the site
MIN_PLAYER_MATCH, MIN_KICKER_MATCH = 0.97, 0.90


def slug(s):
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))


def download(folder):
    paths = {}
    for key, rel in FILES.items():
        paths[key] = os.path.join(folder, key + ".csv")
        r = subprocess.run(["curl", "-sS", "-L", "--fail", "--retry", "3", "-m", "300", "-o", paths[key], BASE + rel])
        if r.returncode != 0 or os.path.getsize(paths[key]) < 1000:
            sys.exit("actuals: could not download %s" % rel)
    return paths


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def num(r, k):
    return float(r.get(k) or 0)


def code(t):
    return TEAM.get(t, t)


def kicker_points(r):
    return (3 * num(r, "fg_made") + num(r, "fg_made_40_49") + 2 * num(r, "fg_made_50_59") + 3 * num(r, "fg_made_60_")
            + num(r, "pat_made") - num(r, "fg_missed") - num(r, "fg_blocked"))


def load(paths, pool, espn):
    """Everything the rebuild needs, keyed by slug and week."""
    pos = {slug(p[0]): p[2] for p in pool}
    team = {slug(p[0]): p[1] for p in pool}
    gsis, pfr = {}, {}
    for r in rows(paths["players"]):
        s = espn.get(r["espn_id"])
        if s:
            if r["gsis_id"]: gsis[r["gsis_id"]] = s
            if r["pfr_id"]: pfr[r["pfr_id"]] = s
    by_name = {(slug(p[0]), p[1]): slug(p[0]) for p in pool}
    snap = {}
    for r in rows(paths["snaps"]):
        if r["game_type"] != "REG": continue
        s = pfr.get(r["pfr_player_id"]) or by_name.get((slug(r["player"]), code(r["team"])))
        if s: snap[(s, int(r["week"]))] = round(float(r["offense_pct"] or 0) * 100)
    stat, played, teams_with_rows = {}, {}, set()
    for r in rows(paths["stats"]):
        if r["season_type"] != "REG": continue
        w = int(r["week"])
        if num(r, "attempts") or num(r, "carries") or num(r, "targets"): teams_with_rows.add((code(r["team"]), w))
        s = gsis.get(r["player_id"])
        if not s or pos.get(s) == "DST": continue
        opp = code(r["opponent_team"])
        if pos.get(s) == "K":
            stat[(s, w)] = [w, kicker_points(r), 0, 0, 0, opp, 0, None]
            played[(s, w)] = code(r["team"])
        else:
            stat[(s, w)] = [w, round(num(r, "fantasy_points_ppr") + 1e-9, 2), int(num(r, "carries")), int(num(r, "receptions")),
                            int(num(r, "targets")), opp, int(num(r, "passing_tds")), snap.get((s, w))]
            played[(s, w)] = code(r["team"])
    final, scores = {}, {}
    for g in rows(paths["games"]):
        if g["season"] != str(SEASON) or g["game_type"] != "REG" or g["home_score"] in ("", "NA") or g["away_score"] in ("", "NA"): continue
        a, h, w = code(g["away_team"]), code(g["home_team"]), int(g["week"])
        final[(a, w)], final[(h, w)] = h, a
        scores[(w, h)] = [int(float(g["away_score"])), int(float(g["home_score"]))] + ([1] if (g.get("overtime") or "0") not in ("0", "NA") else [])
    return pos, team, stat, played, final, teams_with_rows, scores


def self_check(week, pos, stat, WK, KWK):
    n = same = kn = ksame = 0
    for s, stored in WK.items():
        if pos.get(s) in ("K", "DST"): continue
        for row in stored:
            if row[0] != week: continue
            c = stat.get((s, week))
            if c is None:
                if row[1:5] == [0, 0, 0, 0]: continue      # a zero row for someone who did not play
                n += 1; continue
            n += 1
            same += row[:8] == c
    for s, wk in KWK.items():
        if str(week) in wk:
            kn += 1
            c = stat.get((s, week))
            ksame += bool(c) and c[1] == wk[str(week)]
    ok = n > 50 and kn > 10 and same / n >= MIN_PLAYER_MATCH and ksame / kn >= MIN_KICKER_MATCH
    print("actuals: self-check on Week %d: %d of %d player rows and %d of %d kicker rows identical to the stored ones -> %s"
          % (week, same, n, ksame, kn, "pass" if ok else "FAIL"))
    return ok


def main():
    args = sys.argv[1:]
    src = open(setvar.MASTER, encoding="utf-8").read()
    week = int(re.search(r"^var BASE_WEEK = (\d+);", src, re.M).group(1))
    pool, espn = setvar.get("BASE_PLAYERS"), setvar.get("ESPN_IDS")
    WK, KWK, old = setvar.get("WK"), setvar.get("KWK"), setvar.get("ACTUAL")
    with tempfile.TemporaryDirectory() as folder:
        pos, team, stat, played, final, posted, scores = load(download(folder), pool, espn)
    if not self_check(week - 1, pos, stat, WK, KWK):
        sys.exit(2)
    if "--check" in args:
        return
    dry = "--dry" in args
    old_scores, new_scores = setvar.get("SCORES"), {}
    for (w, h) in sorted(scores):
        if w <= week: new_scores.setdefault(str(w), {})[h] = scores[(w, h)]
    if "--week" in args:
        week, dry, old = int(args[args.index("--week") + 1]), True, {}
    done = sorted({t for (t, w) in final if w == week and (t, w) in posted and (final[(t, w)], w) in posted})
    waiting = sorted({t for (t, w) in final if w == week} - set(done))
    new = {}
    for s in pos:
        if pos[s] == "DST": continue
        r = stat.get((s, week))
        if r and played[(s, week)] in done:            # the team he actually played for, if the pool has an old one
            new[s] = r + [team[s]]
        elif not r and team[s] in done and pos[s] != "K":
            new[s] = [week, 0, 0, 0, 0, final[(team[s], week)], 0, None, team[s]]
    kept = {s: v for s, v in old.items() if s not in new and isinstance(v, list) and v and v[0] == week}
    merged = dict(kept); merged.update(new)
    added = sorted(s for s in new if s not in old)
    changed = sorted(s for s in new if s in old and old[s] != new[s])
    print("actuals: Week %d, teams finished: %s" % (week, ", ".join(done) or "none"))
    if waiting: print("actuals: final score posted but player rows not yet: %s (left alone)" % ", ".join(waiting))
    print("actuals: %d rows new, %d changed, %d kept as they were, %d total" % (len(added), len(changed), len(kept), len(merged)))
    top = sorted(((new[s][1], s) for s in added + changed if new[s][1]), reverse=True)[:25]
    for pts, s in top: print("  %-28s %6.2f points" % (s, pts))
    for s in changed: print("  changed %-22s %s -> %s points" % (s, old[s][1], new[s][1]))
    count = lambda d: sum(len(v) for v in d.values())
    print("actuals: final scores for %d games through Week %d (%d stored before)" % (count(new_scores), max([int(w) for w in new_scores] or [0]), count(old_scores)))
    wrote = False
    if not dry and merged != old:
        setvar.put("ACTUAL", merged); wrote = True
    if not dry and new_scores != old_scores:
        setvar.put("SCORES", new_scores); wrote = True
    if not wrote:
        print("actuals: nothing written" + ("" if dry else " (no change)"))


if __name__ == "__main__":
    main()
