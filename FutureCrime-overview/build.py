#!/usr/bin/env python3
"""Merge reviewed candidates into papers.json (Future of Crime literature map; copy of futureU-overview/build.py).

    python3 build.py                 # merge status "accept", log "reject" in excluded.txt
    python3 build.py --zotero        # also look up Zotero item keys by DOI/title (Zotero must be running)
    python3 build.py --ris new.ris   # also write RIS for accepted candidates with key: true (for Zotero import)

Accepted papers get added = today, and meta.updated is set to today, so the page's
"New this week" section lists them. Standard library only.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract  # noqa: E402

PAPERS = os.path.join(HERE, "papers.json")
CAND_JSON = os.path.join(HERE, "candidates.json")
EXCLUDED = os.path.join(HERE, "excluded.txt")
ZOTERO = "http://127.0.0.1:23119/api/users/0/items/top?format=json&limit=100&start="


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:70]


def zotero_index():
    by_doi, by_title, start = {}, {}, 0
    while True:
        batch = json.load(urllib.request.urlopen(ZOTERO + str(start), timeout=60))
        for it in batch:
            d = it["data"]
            if d.get("DOI"):
                by_doi.setdefault(d["DOI"].lower(), it["key"])
            if len(norm_title(d.get("title"))) > 20:
                by_title.setdefault(norm_title(d.get("title")), it["key"])
        if len(batch) < 100:
            return by_doi, by_title
        start += 100


def ris(p):
    out = ["TY  - JOUR", f"TI  - {p['title']}"]
    for name in (p.get("authors_full") or "").replace(" et al.", "").split(", "):
        if name and name != extract.NA:
            fam = extract.split_display(name)  # keeps particles: "van Gelder"
            given = name[: len(name) - len(fam)].strip()
            out.append(f"AU  - {fam}, {given}" if given else f"AU  - {name}")
    if p.get("year"):
        out.append(f"PY  - {p['year']}")
    if p.get("journal") and p["journal"] != extract.NA:
        out.append(f"JO  - {p['journal']}")
    if p.get("doi"):
        out.append(f"DO  - {p['doi']}")
    out.append(f"UR  - {p['url']}")
    if p.get("summary") and p["summary"] != extract.NA:
        out.append(f"AB  - {p['summary']}")
    label = {t[0]: t[1] for t in extract.THEMES}[p["theme"]]
    out += ["KW  - FutureCrime-overview", f"KW  - fc: {label}", "KW  - key-lit", "ER  - "]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zotero", action="store_true")
    ap.add_argument("--ris")
    args = ap.parse_args()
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
        if old:  # journal version of a preprint already listed: keep its key/Zotero/theme decisions
            for k in ("key", "zotero", "in_zotero_before", "theme"):
                if old.get(k):
                    c[k] = old[k]
            c["refs"] = sorted(set(c.get("refs") or []) | set(old.get("refs") or []))
            c["merged"] = (old.get("merged") or []) + [old_id]
            replaced[old_id] = c["id"]
        for k in ("status", "query", "found"):
            c.pop(k, None)
        c["strand"] = extract.THEME_STRAND[c["theme"]]
        c["added"] = today
        c.setdefault("zotero", None)
        c.setdefault("in_zotero_before", False)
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

    if args.zotero:
        by_doi, by_title = zotero_index()
        for p in data["papers"]:
            if not p.get("zotero"):
                p["zotero"] = by_doi.get((p.get("doi") or "").lower()) or by_title.get(norm_title(p["title"]))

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

    if args.ris:
        keys = [c for c in accepted if c.get("key") and not c.get("zotero")]
        open(args.ris, "w").write("\n\n".join(ris(c) for c in keys) + "\n")
        print(f"wrote {len(keys)} RIS records to {args.ris}")
    print(f"merged {len(accepted)}, rejected {len(rejected)}, {len(remaining)} still pending; "
          f"papers.json has {len(data['papers'])} papers")


if __name__ == "__main__":
    main()
