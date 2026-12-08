#!/usr/bin/env python3
"""Helpers for editing the league PRESET inside the master.

    from tools.preset_tool import load, save, team, pool
    P = load()
    t = team(P, "Miguel")            # team dict by (partial) name
    t["roster"].append("some-slug")
    save(P, bump_lineups=True)       # bump_lineups=True when manual lineups changed

Every save bumps PRESET.leagueFileVersion (browsers then adopt the file over
an older shared document). bump_lineups=True also sets lineupsAsOf to now so
the baked lineups beat older edits made in Setup.
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setvar  # noqa: E402


def load():
    return setvar.get("PRESET")


def save(P, bump_lineups=False):
    now = int(time.time() * 1000)
    P["leagueFileVersion"] = now
    if bump_lineups:
        P["lineupsAsOf"] = now
    setvar.put("PRESET", P)


def team(P, name):
    name = name.lower()
    hits = [t for t in P.get("teams", []) if name in t.get("name", "").lower()]
    if len(hits) != 1:
        sys.exit("preset_tool: %d teams match %r" % (len(hits), name))
    return hits[0]


def pool(P):
    """Every slug rostered anywhere in the league."""
    s = set(P.get("roster", []))
    for t in P.get("teams", []):
        s.update(t.get("roster", []))
    return s


if __name__ == "__main__":
    P = load()
    print("teams:", [t["name"] for t in P["teams"]])
    print("standingsVersion", P.get("standingsVersion"), "lineupsAsOf", P.get("lineupsAsOf"), "leagueFileVersion", P.get("leagueFileVersion"))
