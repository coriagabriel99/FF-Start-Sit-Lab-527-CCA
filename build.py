#!/usr/bin/env python3
"""Build the two published copies from the master file.

    python3 tools/build.py

Reads  start-sit-week10-v2.html  (the master; edit THIS file)
Writes index.html                (hosted league copy: ASK_ENABLED=false)
       start-sit-lab-blank.html  (empty copy for other leagues)

The blank copy differs from index.html in a handful of places; the
blank-side texts live in tools/data/blank_parts.json so they survive
edits to the master.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "start-sit-week10-v2.html")
INDEX = os.path.join(ROOT, "index.html")
BLANK = os.path.join(ROOT, "start-sit-lab-blank.html")
PARTS_PATH = os.path.join(ROOT, "tools", "data", "blank_parts.json")

ASK_ON = 'var ASK_ENABLED = true;   /* ASK-FLAG */'
ASK_OFF = 'var ASK_ENABLED = false;  /* ASK-FLAG: hosted copy, no Claude connection */'


def must_replace(s, old, new, label, count=1):
    n = s.count(old)
    if n != count:
        sys.exit("build: expected %d occurrence(s) of %s, found %d" % (count, label, n))
    return s.replace(old, new)


def line_with(s, needle):
    i = s.index(needle)
    a = s.rfind("\n", 0, i) + 1
    b = s.index("\n", i)
    return s[a:b]


def load_parts(master):
    """The blank-side texts. If tools/data/blank_parts.json is missing, recover
    them from the blank copy already in the repo and write the file for next time."""
    if os.path.exists(PARTS_PATH):
        return json.load(open(PARTS_PATH, encoding="utf-8"))
    if not os.path.exists(BLANK):
        sys.exit("build: neither tools/data/blank_parts.json nor start-sit-lab-blank.html exists; cannot build the blank copy")
    b = open(BLANK, encoding="utf-8").read()
    parts = {
        "PRESET_blank": line_with(b, "var PRESET = {"),
        "HELP_master": line_with(master, "'<li><b>Setup</b> (⚙️)"),
        "HELP_blank": line_with(b, "'<li><b>Start in Setup</b> (⚙️)"),
        "CREDITS_master": line_with(master, "<h2>Credits</h2>"),
        "CREDITS_blank": line_with(b, "<h2>Credits</h2>"),
    }
    os.makedirs(os.path.dirname(PARTS_PATH), exist_ok=True)
    json.dump(parts, open(PARTS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("build: recovered blank-copy texts into tools/data/blank_parts.json")
    return parts


def main():
    m = open(MASTER, encoding="utf-8").read()
    if ASK_ON not in m:
        sys.exit("build: master is missing the ASK-FLAG line")
    PARTS = load_parts(m)

    # ---- index.html: identical to master except the Ask flag
    idx = must_replace(m, ASK_ON, ASK_OFF, "ASK-FLAG")
    open(INDEX, "w", encoding="utf-8").write(idx)

    # ---- blank copy
    b = idx
    b = must_replace(b, line_with(b, "var PRESET = {"), PARTS["PRESET_blank"], "PRESET")
    b = must_replace(b, '"startsit-w10"', '"startsit-blank"', "storage key", count=b.count('"startsit-w10"'))
    b = must_replace(b, line_with(b, "<h2>Credits</h2>"), PARTS["CREDITS_blank"], "Credits")
    help_master = PARTS["HELP_master"]
    if help_master in b:
        b = b.replace(help_master, PARTS["HELP_blank"])
    else:  # the master help line was edited: re-locate it by its opening text
        b = must_replace(b, line_with(b, "'<li><b>Setup</b> (⚙️)"), PARTS["HELP_blank"], "Help li")
    b = must_replace(b, line_with(b, "/* SETUP-OWNER */"),
                     'var SETUP_OWNER = null;        /* SETUP-OWNER */  // only this team’s manager sees Setup; null = everyone',
                     "SETUP_OWNER")
    b = must_replace(b, line_with(b, "var SEED_HIST = {"), "var SEED_HIST = {};", "SEED_HIST")
    open(BLANK, "w", encoding="utf-8").write(b)

    print("built index.html (%d bytes) and start-sit-lab-blank.html (%d bytes)" % (len(idx), len(b)))


if __name__ == "__main__":
    main()
