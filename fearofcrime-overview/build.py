#!/usr/bin/env python3
"""Merge reviewed candidates into the fear-of-crime map's papers.json.

    python3 build.py                 # merge status "accept", log "reject" in excluded.txt

Accepted papers get added = today, and meta.updated is set to today, so the page's
"New this week" section lists them. Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract  # noqa: E402

PAPERS = os.path.join(HERE, "papers.json")
CAND_JSON = os.path.join(HERE, "candidates.json")
EXCLUDED = os.path.join(HERE, "excluded.txt")


def main():
    argparse.ArgumentParser(description=__doc__.split("\n")[0]).parse_args()
    today = dt.date.today().isoformat()
    data = json.load(open(PAPERS))
    cands = json.load(open(CAND_JSON)) if os.path.exists(CAND_JSON) else []
    ids = {p["id"] for p in data["papers"]}
    accepted = [c for c in cands if c["status"] == "accept" and c["id"] not in ids]
    rejected = [c["id"] for c in cands if c["status"] == "reject"]
    remaining = [c for c in cands if c["status"] == "pending"]

    replaced = {}
    for c in accepted:
        old_id = c.pop("replaces", None)
        old = next((p for p in data["papers"] if p["id"] == old_id), None)
        if old:  # journal version of a preprint already listed: keep its key, MAXLab and theme decisions
            for k in ("key", "maxlab", "theme"):
                if old.get(k):
                    c[k] = old[k]
            c["refs"] = sorted(set(c.get("refs") or []) | set(old.get("refs") or []))
            c["merged"] = (old.get("merged") or []) + [old_id]
            replaced[old_id] = c["id"]
        for k in ("status", "query", "found"):
            c.pop(k, None)
        c["strand"] = extract.THEME_STRAND[c["theme"]]
        c["added"] = today
        c.setdefault("maxlab", False)
        c.setdefault("findings_source", "abstract" if c.get("findings") != extract.NA else extract.NA)
        data["papers"].append(c)
    if replaced:
        data["papers"] = [p for p in data["papers"] if p["id"] not in replaced]
        for p in data["papers"]:
            if p.get("refs"):
                p["refs"] = sorted({replaced.get(r, r) for r in p["refs"]} - {p["id"]})
        with open(EXCLUDED, "a") as f:
            for o, n in replaced.items():
                f.write(f"{o}  # duplicate of {n} (preprint replaced by the published version)\n")
    if accepted:
        data["meta"]["updated"] = today

    data["papers"].sort(key=lambda p: (-(p.get("year") or 0), p["title"]))
    json.dump(data, open(PAPERS, "w"), ensure_ascii=False, separators=(",", ":"))

    if rejected:
        old = open(EXCLUDED).read() if os.path.exists(EXCLUDED) else "# reviewed and off-topic\n"
        have = {l.split("#")[0].strip() for l in old.splitlines()}
        with open(EXCLUDED, "a") as f:
            for r in rejected:
                if r not in have:
                    f.write(r + "\n")
    json.dump(remaining, open(CAND_JSON, "w"), ensure_ascii=False, indent=1)

    print(f"merged {len(accepted)}, rejected {len(rejected)}, {len(remaining)} still pending; "
          f"papers.json has {len(data['papers'])} papers")


if __name__ == "__main__":
    main()
