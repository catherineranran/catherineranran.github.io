#!/usr/bin/env python3
"""Put the key papers of papers.json into Ranran's two Zotero collections.

    python3 zotero_add.py          # dry run: says what it would do, changes nothing
    python3 zotero_add.py --yes    # do it

Collections (fixed; created 15 Dec 2026):
    key papers, strands psy / crim / bridge -> PostDoc: Psych x Crim / Criminology and beyond / § Bystandership / Key literature  (JKNRNWBN)
    key papers, strand foc                  -> PostDoc: Psych x Crim / Criminology and beyond / § future of crime                (YR78WAF4)

What it does, in this order:
 1. Stops (exit 2) if Zotero is not running. Nothing is imported then; say so in the report.
 2. Looks every key paper up in the library by DOI and by title. A paper that is already in the
    library is never imported again and the existing item is never edited.
 3. Key papers already in the library but not yet in their collection are added to it with
    Better BibTeX collection.scanAUX (this only adds the collection link).
 4. Key papers not in the library are imported through the Zotero connector and then moved into
    the right collection with /connector/updateSession. The connector first drops new items into
    the collection that happens to be selected in Zotero, so the script checks that the target
    collection exists at the expected path before importing, and stops if updateSession fails.
    It never imports into whatever is selected.
 5. Writes the Zotero item keys back into papers.json (field "zotero"; new items also get
    "imported": today).

Standard library only. Talks only to Zotero on 127.0.0.1.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402  (RIS writer)

PAPERS = os.path.join(HERE, "papers.json")
BASE = "http://127.0.0.1:23119"
API = BASE + "/api/users/0"
COLLECTIONS = {
    "byst": {"key": "JKNRNWBN",
             "path": ["PostDoc: Psych x Crim", "Criminology and beyond", "§ Bystandership", "Key literature"]},
    "foc": {"key": "YR78WAF4",
            "path": ["PostDoc: Psych x Crim", "Criminology and beyond", "§ future of crime"]},
}
SELECTED_TARGET = ["python3", os.path.expanduser("~/.claude/skills/zotero/scripts/zotero.py"), "selected-target", "--json"]


def http(url, data=None, ctype="application/json", timeout=60):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": ctype} if data else {},
                                 method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode()


def rpc(method, *params):
    _, body = http(BASE + "/better-bibtex/json-rpc",
                   json.dumps({"jsonrpc": "2.0", "method": method, "params": list(params), "id": 1}).encode())
    d = json.loads(body)
    if "error" in d:
        raise SystemExit(f"Better BibTeX {method} failed: {d['error']}")
    return d["result"]


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:70]


def library_index():
    by_doi, by_title, start = {}, {}, 0
    while True:
        batch = json.loads(http(f"{API}/items/top?format=json&limit=100&start={start}")[1])
        for it in batch:
            d = it["data"]
            if d.get("DOI"):
                by_doi.setdefault(d["DOI"].lower().strip(), it["key"])
            if len(norm_title(d.get("title"))) > 20:
                by_title.setdefault(norm_title(d.get("title")), it["key"])
        if len(batch) < 100:
            return by_doi, by_title
        start += 100


def members(coll_key):
    out, start = set(), 0
    while True:
        keys = http(f"{API}/collections/{coll_key}/items/top?format=keys&limit=100&start={start}")[1].split()
        out |= set(keys)
        if len(keys) < 100:
            return out
        start += 100


def connector_target(path):
    """Connector id ("C585") of the collection at this path, from the targets list of selected-target."""
    res = subprocess.run(SELECTED_TARGET, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit("selected-target failed: " + res.stderr[:300])
    targets = json.loads(res.stdout)["targets"]
    stack = []
    for t in targets:
        lvl = t["level"]
        stack = stack[:lvl - 1] + [t["name"]] if lvl >= 1 else []
        if stack == path:
            return t["id"]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--yes", action="store_true", help="make the changes (default: dry run)")
    args = ap.parse_args()
    try:
        http(BASE + "/connector/ping", timeout=5)
    except Exception:
        print("Zotero is not running: no Zotero changes made. Report this; run zotero_add.py later.")
        sys.exit(2)

    data = json.load(open(PAPERS))
    key_papers = [p for p in data["papers"] if p.get("key")]
    by_doi, by_title = library_index()
    for p in key_papers:  # already in the library? (fills keys of items Ranran added herself)
        found = by_doi.get((p.get("doi") or "").lower()) or by_title.get(norm_title(p["title"]))
        if found and not p.get("zotero"):
            p["zotero"] = found

    plan = {}
    for name, c in COLLECTIONS.items():
        mine = [p for p in key_papers if (p["strand"] == "foc") == (name == "foc")]
        have = members(c["key"])
        plan[name] = {"add": [p for p in mine if p.get("zotero") and p["zotero"] not in have],
                      "import": [p for p in mine if not p.get("zotero")]}
        print(f"{' / '.join(c['path'])}: {len(mine)} key papers, {len(have)} items in the collection; "
              f"{len(plan[name]['add'])} existing items to add, {len(plan[name]['import'])} new items to import")
        for p in plan[name]["add"]:
            print(f"  add     {p['zotero']}  {p['authors']} ({p['year']}) {p['title'][:70]}")
        for p in plan[name]["import"]:
            print(f"  import  {p['authors']} ({p['year']}) {p['title'][:70]}")
    if not args.yes:
        print("Dry run; nothing changed. Run with --yes to do it.")
        return

    today = dt.date.today().isoformat()
    for name, c in COLLECTIONS.items():
        todo = plan[name]
        if todo["import"]:
            target = connector_target(c["path"])
            if not target:
                raise SystemExit(f"Collection {' / '.join(c['path'])} not found; nothing imported.")
            sid = "bo-" + uuid.uuid4().hex[:10]
            ris = "\n\n".join(build.ris(p) for p in todo["import"]) + "\n"
            status, body = http(f"{BASE}/connector/import?session={sid}", ris.encode(),
                                "application/x-research-info-systems", timeout=120)
            print(f"imported {len(todo['import'])} records (HTTP {status})")
            time.sleep(2)
            try:
                http(BASE + "/connector/updateSession", json.dumps({"sessionID": sid, "target": target}).encode())
            except urllib.error.HTTPError as e:
                raise SystemExit(f"updateSession failed ({e.code}). The new items are in the collection that was "
                                 f"selected in Zotero; report this so Ranran can move them. Session {sid}.")
            time.sleep(2)
            by_doi, by_title = library_index()
            have = members(c["key"])
            for p in todo["import"]:
                k = by_doi.get((p.get("doi") or "").lower()) or by_title.get(norm_title(p["title"]))
                if k:
                    p["zotero"], p["imported"] = k, today
                print(f"  {'ok  ' if k and k in have else 'CHECK'} {k}  {p['authors']} ({p['year']})")
        add = [p for p in todo["add"]]
        if add:
            cite = rpc("item.citationkey", [p["zotero"] for p in add])
            with tempfile.NamedTemporaryFile("w", suffix=".aux", delete=False) as f:
                f.write("\\relax\n" + "".join(f"\\citation{{{cite[p['zotero']]}}}\n" for p in add if cite.get(p["zotero"])))
            rpc("collection.scanAUX", "//" + "/".join(c["path"]), f.name)
            have = members(c["key"])
            print(f"scanAUX: {sum(p['zotero'] in have for p in add)} of {len(add)} added to {c['path'][-1]}")
    json.dump(data, open(PAPERS, "w"), ensure_ascii=False, separators=(",", ":"))
    print("papers.json updated with Zotero keys.")


if __name__ == "__main__":
    main()
