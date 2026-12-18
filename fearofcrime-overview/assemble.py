#!/usr/bin/env python3
"""First build: turn the gathered OpenAlex records (/tmp/foc_records.json, written during gathering)
plus curation.json into papers.json. Every key paper is checked against its Crossref record
(title, first author, year, venue); the check is written to key_check.md. Standard library only."""
import datetime as dt, difflib, hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import extract as E

C = "/tmp/foc_cache_crw"; os.makedirs(C, exist_ok=True)


def crw(doi):
    f = os.path.join(C, hashlib.md5(doi.lower().encode()).hexdigest() + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    for i in range(6):
        try:
            req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi),
                                         headers={"User-Agent": "fearofcrime-overview-build/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)["message"]
            json.dump(d, open(f, "w")); time.sleep(0.3); return d
        except urllib.error.HTTPError as e:
            if e.code == 404:
                json.dump(None, open(f, "w")); return None
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3)
    return None


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"<[^>]+>", "", (s or "").lower()))


def main():
    today = dt.date.today().isoformat()
    cur = json.load(open(os.path.join(HERE, "curation.json")))
    keys = set(cur["key"])
    excluded = {l.split("#")[0].strip() for l in open(os.path.join(HERE, "excluded.txt")) if l.split("#")[0].strip()}
    raw = {r["id"]: r for r in json.load(open("/tmp/foc_records.json")) if r["id"] not in excluded}
    # drop duplicate titles (keep the more cited)
    seen = {}
    for r in sorted(raw.values(), key=lambda r: -(r["cites"] or 0)):
        t = norm(r["title"])[:70]
        if t in seen:
            if r["id"] in keys:
                print("WARNING key duplicate", r["id"], seen[t])
            continue
        seen[t] = r["id"]
    papers = [raw[i] for i in seen.values()]
    rows = ["# Key paper check against Crossref", "", f"Run {today}. Title similarity, first author, year and venue "
            "from Crossref next to the OpenAlex record.", "",
            "| ID | DOI | title sim. | first author (map / Crossref) | year (map / Crossref) | venue (Crossref) | ok |",
            "|---|---|---|---|---|---|---|"]
    bad = 0
    for p in papers:
        p["theme"] = cur["theme"].get(p["id"], p["theme"])
        p["strand"] = E.THEME_STRAND[p["theme"]]
        p["key"] = p["id"] in keys
        if re.search(r"Get access|Search for other works|Oxford Academic Google Scholar", p.get("summary") or ""):
            p["summary"] = p["findings"] = E.NA
        if p["id"] in cur.get("findings", {}):
            p["findings"] = cur["findings"][p["id"]]
        if p["id"] in cur.get("authors", {}):
            p["authors"], p["authors_full"], p["author_sort"] = cur["authors"][p["id"]]
        if p["id"] in cur.get("url", {}):
            p["url"] = cur["url"][p["id"]]
        if p["key"]:
            if not p.get("doi"):  # classics without a DOI: checked against their OpenAlex record by hand
                rows.append(f"| {p['id']} | – | – | {p['authors']} | {p['year']} | {p['journal']} | no DOI; checked against OpenAlex |")
                continue
            cr = crw(p["doi"])
            if not cr:
                rows.append(f"| {p['id']} | {p['doi']} | – | – | – | – | **no Crossref record** |"); bad += 1; continue
            # rebuild the author fields and citation year from Crossref
            short, full, sortkey = E.author_fields(p.get("_authorships") or [], cr.get("author"))
            if p["id"] not in cur.get("authors", {}) and short and short != "?":
                p["authors"], p["authors_full"], p["author_sort"] = short, full, sortkey
            ct = " ".join((cr.get("title") or [""])[:1] + (cr.get("subtitle") or [])[:1])
            sim = difflib.SequenceMatcher(None, norm(ct), norm(p["title"])).ratio()
            fam = ((cr.get("author") or [{}])[0].get("family") or (cr.get("author") or [{}])[0].get("name") or "")
            cy = E.citation_year(cr, p["year"])
            venue = (cr.get("container-title") or [""])[0] or cr.get("publisher", "")
            ok = sim > 0.8 and (not fam or E._plain(fam).replace("\u2010", "-").split()[-1] in E._plain(p["authors"] + " " + p["authors_full"]).replace("\u2010", "-"))
            if cy and cy != p["year"]:
                p["year"] = cy; p["era"] = "classic" if cy < 2018 else "recent"
            if venue and p["journal"] in (E.NA, "", None):
                p["journal"] = venue
            rows.append(f"| {p['id']} | {p['doi']} | {sim:.2f} | {p['authors']} / {fam} | {p['year']} / {cy} | "
                        f"{venue} | {'yes' if ok else '**CHECK**'} |")
            bad += not ok
    ids = {p["id"] for p in papers}
    for p in papers:
        p["refs"] = sorted({r for r in p.pop("refs_oa", []) if r in ids and r != p["id"]})
        p["findings_source"] = "abstract" if p["findings"] != E.NA else E.NA
        p["added"] = today
        p["maxlab"] = p["id"] in set(cur.get("maxlab", []))
        for k in ("authors", "authors_full", "author_sort"):
            p[k] = (p.get(k) or "").replace("\u2010", "-")
        for k in ("abstract", "cls", "_authorships"):
            p.pop(k, None)
    papers.sort(key=lambda p: (-(p.get("year") or 0), p["title"]))
    meta = {"updated": today, "baseline": today,
            "source": "OpenAlex (searches, abstracts, citation counts and links), Crossref (searches and key-paper checks)",
            "themes": [{"id": t, "label": l, "strand": s, "desc": cur.get("desc", {}).get(t, "")} for t, l, s in E.THEMES],
            "strands": {"crim": "Fear of crime in criminology", "env": "Environment, place and emotion",
                        "tech": "Methods and technology"}}
    json.dump({"meta": meta, "papers": papers}, open(os.path.join(HERE, "papers.json"), "w"), ensure_ascii=False,
              separators=(",", ":"))
    open(os.path.join(HERE, "key_check.md"), "w").write("\n".join(rows) + "\n")
    print(f"{len(papers)} papers, {sum(p['key'] for p in papers)} key, {bad} key checks need attention")


if __name__ == "__main__":
    main()
