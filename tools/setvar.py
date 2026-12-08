#!/usr/bin/env python3
"""Replace one single-line data variable in the master with new JSON.

    python3 tools/setvar.py NAME path/to/new.json
    python3 tools/setvar.py NAME - < new.json
    python3 tools/setvar.py --get NAME            # print the current JSON

Works for every variable written as one line `var NAME = {...};` (WK, KWK,
DSTWK, TOUCH, SNAP, PSTAT, MARKET, ACC_PAST, SEED_HIST, PRESET, BYES, ...).
It re-locates the line at write time, so earlier edits never shift it.
Multi-line blocks (GAMES, INJ, ROLE, TEAM_NOTES, DRAFT_NOTES, DEF) are
hand-formatted; edit those with a text replace instead.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "start-sit-week10-v2.html")


def find(src, name):
    m = re.search(r"^var %s = (.*?);[ \t]*(//.*|/\*.*\*/)?[ \t]*$" % re.escape(name), src, re.M)
    if not m:
        sys.exit("setvar: no single-line `var %s = ...;` in the master" % name)
    return m


def get(name):
    src = open(MASTER, encoding="utf-8").read()
    return json.loads(find(src, name).group(1))


def put(name, value):
    src = open(MASTER, encoding="utf-8").read()
    m = find(src, name)
    body = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    tail = m.group(2) or ""
    line = "var %s = %s;%s" % (name, body, (" " + tail) if tail else "")
    out = src[: m.start()] + line + src[m.end():]
    open(MASTER, "w", encoding="utf-8").write(out)
    print("setvar: %s updated (%d bytes)" % (name, len(body)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "--get":
        print(json.dumps(get(a[1]), ensure_ascii=False, indent=1))
    elif len(a) == 2:
        data = json.load(sys.stdin if a[1] == "-" else open(a[1], encoding="utf-8"))
        put(a[0], data)
    else:
        sys.exit(__doc__)
