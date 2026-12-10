#!/usr/bin/env python3
"""The league's official injury report, lined up against the site's tags.

    python3 tools/injury_report.py          # download https://www.nfl.com/injuries/ and print the comparison
    python3 tools/injury_report.py page.html  # use a saved copy of that page

Read-only: it prints what the morning update needs and changes nothing.

  A. players who carry a tag in INJ and are on this week's report
     (practice participation, and the game status once it is published)
  B. players who carry a tag and are NOT on the report, with the last week
     each one played, so a stale tag (he played last week and is healthy)
     can be told from a long absence (injured reserve)
  C. pool players with no tag who sat out, were limited or have a game status
  D. teams with no report yet (Monday-night teams report from Thursday; bye
     teams not at all)

The page gives participation for every listed player but often leaves the
injury blank until later in the week, so the reason behind an absence has to
come from a second source.
"""
import html, json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setvar

URL = "https://www.nfl.com/injuries/"
NICK = {"Cardinals": "ARI", "Falcons": "ATL", "Ravens": "BAL", "Bills": "BUF", "Panthers": "CAR", "Bears": "CHI", "Bengals": "CIN",
        "Browns": "CLE", "Cowboys": "DAL", "Broncos": "DEN", "Lions": "DET", "Packers": "GB", "Texans": "HOU", "Colts": "IND",
        "Jaguars": "JAX", "Chiefs": "KC", "Chargers": "LAC", "Rams": "LAR", "Raiders": "LV", "Dolphins": "MIA", "Vikings": "MIN",
        "Patriots": "NE", "Saints": "NO", "Giants": "NYG", "Jets": "NYJ", "Eagles": "PHI", "Steelers": "PIT", "Seahawks": "SEA",
        "49ers": "SF", "Buccaneers": "TB", "Titans": "TEN", "Commanders": "WAS"}
SHORT = {"Did Not Participate In Practice": "did not practice", "Limited Participation in Practice": "limited", "Full Participation in Practice": "full"}


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def slug(s):
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))


def key(s):                                   # the report writes "Deebo Samuel Sr."; the pool may not
    return re.sub(r"-(jr|sr|ii|iii|iv|v)$", "", slug(s))


def read_page(path):
    src = open(path, encoding="utf-8", errors="replace").read()
    title = text((re.search(r"<title>(.*?)</title>", src, re.S) or [0, ""])[1])
    tok = re.compile(r"<h2[^>]*>(.*?)</h2>|<div class=\"d3-o-section-sub-title\">\s*<span>(.*?)</span>|<tr[^>]*>(.*?)</tr>", re.S)
    rows, team, day = [], None, None
    for m in tok.finditer(src):
        h2, sub, tr = m.groups()
        if h2 is not None: day = text(h2); continue
        if sub is not None: team = NICK.get(text(sub), text(sub)); continue
        c = [text(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        if len(c) >= 5 and c[0] != "Player": rows.append({"day": day, "team": team, "name": c[0], "pos": c[1], "injury": c[2], "practice": SHORT.get(c[3], c[3]), "status": c[4]})
    return title, rows


def main():
    if len(sys.argv) > 1:
        title, rows = read_page(sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "injuries.html")
            if subprocess.run(["curl", "-sS", "-L", "--fail", "--retry", "3", "-m", "120", "-o", path, URL]).returncode != 0:
                sys.exit("injury_report: could not download " + URL)
            title, rows = read_page(path)
    src = open(setvar.MASTER, encoding="utf-8").read()
    week = int(re.search(r"^var BASE_WEEK = (\d+);", src, re.M).group(1))
    print("injury_report: " + title)
    if not rows or ("Week %d " % week) not in title:
        sys.exit("injury_report: the page is not the Week %d report (or has no rows); nothing to compare" % week)
    pool, WK, KWK, TEAMWK = setvar.get("BASE_PLAYERS"), setvar.get("WK"), setvar.get("KWK"), setvar.get("TEAMWK")
    owner = {s: t["name"] for t in setvar.get("PRESET")["teams"] for s in t["roster"]}
    by_slug, by_key = {slug(p[0]): p for p in pool}, {}
    for p in pool: by_key.setdefault(key(p[0]), []).append(p)
    blk = re.search(r"^var INJ = \{\n(.*?)\n\};", src, re.M | re.S).group(1)
    inj = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^\s*"([^"]+)":\s*\{\s*s:\s*"([A-Z]+)",\s*n:\s*"(.*)"\s*\},?\s*$', blk, re.M)}
    rep = {}
    for r in rows:
        same = by_key.get(key(r["name"]), [])
        for p in same:
            if p[1] == r["team"] or len(same) == 1: rep[slug(p[0])] = r
    teams = sorted({r["team"] for r in rows})

    def last_played(s):
        p = by_slug.get(s)
        if not p: return None, None
        if p[2] == "K": wks = [int(w) for w in KWK.get(s, {})]
        else: wks = [x[0] for x in WK.get(s, []) if x[1] or x[2] or x[3] or x[4]]
        tw = [int(w) for w in TEAMWK.get(p[1], {})]
        return (max(wks) if wks else None), (max(tw) if tw else None)

    def line(s, r):
        return "%-24s %-4s %-3s %-16s %-13s %s" % (s, r["team"], r["pos"], r["practice"], r["status"] or "no status", ("injury: " + r["injury"]) if r["injury"] else "")

    print("\nA. Tagged and on the report")
    for s, (st, n) in inj.items():
        if s in rep: print("  " + line(s, rep[s]) + "   [tag %s] %s" % (st, n[:60]))
    print("\nB. Tagged and NOT on the report")
    for s, (st, n) in inj.items():
        if s in rep: continue
        p = by_slug.get(s); t = p[1] if p else "?"
        lp, tl = last_played(s)
        where = "team has no report yet" if t not in teams else ("played his team's last game (Week %s): tag looks stale" % lp if lp and lp == tl else "last played Week %s, team last played Week %s" % (lp, tl))
        print("  %-24s %-4s [tag %-12s] %-58s %s" % (s, t, st, where, n[:60]))
    print("\nC. No tag, but sat out, limited or carrying a game status (skill positions and kickers)")
    for s, r in sorted(rep.items(), key=lambda kv: (kv[1]["team"], kv[0])):
        if s in inj or by_slug[s][2] not in ("QB", "RB", "WR", "TE", "K"): continue
        if r["practice"] == "full" and not r["status"]: continue
        print("  " + line(s, r) + "   %.1f points/game%s" % (by_slug[s][3] or 0, (", on " + owner[s]) if s in owner else ""))
    print("\nD. Teams on the report: %s" % " ".join(teams))
    print("   Teams with no report yet: %s" % (" ".join(sorted(set(NICK.values()) - set(teams))) or "none"))


if __name__ == "__main__":
    main()
