#!/usr/bin/env python3
"""First build of the FutureU literature map, step 2 of 2 (step 1 is gather.py).

Reads the cached OpenAlex works, applies the relevance and theme rules in
extract.py, the citation thresholds below, the hand exclusions in excluded.txt and
the hand-checked theme and key decisions below, looks every DOI up in Crossref
(author particles, issue year, journal DOI for preprints) and writes papers.json.

    python3 futureU-overview/build_initial.py --cache /tmp/futureU-cache

Standard library only. No e-mail address or name is sent to any API.
"""
import argparse
import concurrent.futures as cf
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract as X  # noqa: E402

TODAY = "2026-12-18"

# Minimum OpenAlex citations (before 2018, 2018 and later), by theme. Niche themes
# keep everything recent; broad literatures (self-control, goals) keep only the
# most cited work.
MIN_CITES = {"fsc": (10, 0), "fsint": (5, 0), "vr": (5, 0), "crimdec": (15, 0), "digital": (15, 3), "fo": (20, 3),
             "possible": (40, 10), "eft": (40, 5), "discount": (60, 10), "goals": (150, 25), "sc": (60, 10),
             "wb": (60, 15), "mh": (40, 5), "crime": (40, 8), "person": (40, 8)}
FUT = r"futur|time perspective|time horizon|life expectancy|early death|discount|self-continuity|possible sel|goal"

# Named works fetched by DOI or ID, and hand corrections of the keyword theme.
THEME = {
    "W4252461681": "fsc", "W4239834750": "fo", "W1974561187": "crime", "W2008515441": "crime", "W2045449171": "crime",
    "W2499154041": "sc", "W4230890977": "mh", "W2168754497": "possible", "W1818536883": "goals", "W2148576023": "fsc",
    "W2033438985": "fsc", "W1550773561": "fsc", "W2893906191": "fsc", "W2940842896": "wb", "W2023131476": "goals",
    "W2167802210": "goals", "W2706581752": "eft", "W2106363968": "eft", "W2060574110": "crimdec",
    "W2094028163": "crimdec", "W4412688324": "person", "W4405492962": "person", "W4405141341": "digital",
    "W4388771320": "fsint", "W4312115190": "vr", "W4406807096": "digital", "W4388841609": "digital",
    "W2170970663": "fo", "W2123780659": "crimdec", "W2794964031": "fsint", "W2117535423": "person",
    "W2078701201": "sc", "W2077057247": "sc", "W2106916639": "digital", "W2335177555": "fo",
    "W2137895352": "possible", "W2030691996": "possible", "W2127100385": "crime", "W3142584172": "fsint",
    "W2164068749": "fsc", "W4313425131": "fsc", "W4407950752": "fsint", "W2149410992": "crime",
    "W2006619603": "discount", "W7124845491": "fsc",
}

# Key literature: founding and agenda-setting works, meta-analyses, and the FutureU line of work.
KEY = """
W4252461681 W4249746737 W2137895352 W2168754497 W2108649253 W2075609656 W2005320215 W4239834750 W2802898499
W2090529416 W2164068749 W4313425131 W2148576023 W2033438985 W1550773561 W2075501719 W2123780659 W2127100385
W2125915116 W2893906191 W2945440967 W3108633780 W2794964031 W3022244271 W3142584172 W2546017558 W4211088613
W4407950752 W4416676355 W2940842896
W4212826470 W4312115190 W4388771320 W4388841609 W4406807096 W4405492962 W4405141341 W7124845491 W7135072778
W7134920127 W4416298542 W4412688324
W2006619603 W2004704125 W2033674186 W2123817056 W2077057247 W2078701201 W2106916639 W2499154041 W2145107370
W4234210156 W2170970663 W4237356565 W2133044046 W1818536883 W2023131476 W2095047274 W2111107077 W2078415415
W2706581752 W2106363968 W3135705586 W2117535423
W2152462550 W2018076297 W4230890977 W2781550573 W2008515441 W1974561187 W2045449171 W2568325873 W3021695310
W2060574110 W2094028163 W2100818548 W2335177555
""".split()

CR_CACHE = None


def crossref_cached(doi):
    fn = os.path.join(CR_CACHE, hashlib.sha1(doi.lower().encode()).hexdigest() + ".json")
    if os.path.exists(fn):
        return json.load(open(fn)) or None
    msg = None
    for i in range(5):
        try:
            req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi),
                                         headers={"User-Agent": "futureU-overview-build/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                msg = json.load(r)["message"]
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                msg = {}
                break
            time.sleep(2 + 3 * i)
        except Exception:
            time.sleep(2 + 3 * i)
    if msg is not None:
        json.dump(msg, open(fn, "w"))
    return msg or None


def journal_version(r):
    """For a record filed under a preprint DOI: the journal DOI with the same title (Crossref search), or None."""
    q = urllib.parse.quote(r["title"][:200])
    fn = os.path.join(CR_CACHE, "search_" + hashlib.sha1(q.encode()).hexdigest() + ".json")
    if os.path.exists(fn):
        items = json.load(open(fn))
    else:
        items = []
        for i in range(4):
            try:
                url = ("https://api.crossref.org/works?rows=8&select=DOI,title,type&query.bibliographic=" + q)
                req = urllib.request.Request(url, headers={"User-Agent": "futureU-overview-build/1.0"})
                with urllib.request.urlopen(req, timeout=40) as resp:
                    items = json.load(resp)["message"]["items"]
                json.dump(items, open(fn, "w"))
                break
            except Exception:
                time.sleep(3 + 3 * i)
    nt = norm_title(r["title"])
    for it in items:
        if it.get("type") == "journal-article" and not X.is_preprint_doi(it["DOI"]) \
                and norm_title((it.get("title") or [""])[0]) == nt:
            return it["DOI"].lower()
    return None


def fix_record(r):
    """Journal DOI for preprint records; Hershfield's name as printed on each paper."""
    if r.get("doi") and X.is_preprint_doi(r["doi"]):
        jd = journal_version(r)
        cr = crossref_cached(jd) if jd else None
        if cr:
            r["preprint_doi"], r["doi"], r["url"] = r["doi"], jd, "https://doi.org/" + jd
            r["year"] = X.citation_year(cr, r["year"])
            r["date"] = X.first_date(cr, r["date"])
            r["era"] = "classic" if (r["year"] or 0) < 2018 else "recent"
            venue = (cr.get("container-title") or [None])[0]
            if venue:
                r["journal"] = venue
    if "Ersner" in (r.get("authors_full") or ""):
        # Hal Hershfield published as Ersner-Hershfield until 2010; use the name printed on the paper
        fams = [a.get("family", "") for a in (crossref_cached(r["doi"]) or {}).get("author", [])] if r.get("doi") else []
        if ("Hershfield" in fams and not any("Ersner" in f for f in fams)) or (not fams and (r["year"] or 0) >= 2011):
            for k in ("authors", "authors_full", "author_sort"):
                r[k] = re.sub(r"(?i)ersner[-‐ ]hershfield", "Hershfield", r[k]).replace("hershfield", "hershfield")
            r["author_sort"] = r["author_sort"].lower()
    return r


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:120]


def load(cache):
    hits = {}
    for f in glob.glob(os.path.join(cache, "*.json")):
        d = json.load(open(f))
        if isinstance(d, dict) and "results" in d:
            for w in d["results"]:
                hits.setdefault(w["id"], dict(w, _src="search"))
    for name, src in (("crossref_works.json", "search"), ("ref_works.json", "ref")):
        fn = os.path.join(cache, name)
        if os.path.exists(fn):
            for w in json.load(open(fn)):
                hits.setdefault(w["id"], dict(w, _src=src))
    for f in glob.glob(os.path.join(cache, "extra*.json")):
        for w in json.load(open(f)):
            hits[w["id"]] = dict(w, _src="named")
    return hits


def main():
    global CR_CACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="/tmp/futureU-cache")
    args = ap.parse_args()
    CR_CACHE = os.path.join(args.cache, "crossref_works")
    os.makedirs(CR_CACHE, exist_ok=True)
    X.crossref_work = crossref_cached

    excluded = {l.split("#")[0].strip() for l in open(os.path.join(HERE, "excluded.txt"))
                if l.split("#")[0].strip()}
    hits = load(args.cache)
    chosen = []
    for w in hits.values():
        wid = w["id"].split("/")[-1]
        if wid in excluded:
            continue
        t = w.get("title") or ""
        a = X.abstract_text(w.get("abstract_inverted_index"))
        th = THEME.get(wid) or X.raw_class(t, a, w.get("type"), w.get("language"), abstract_ok=w["_src"] == "named")
        if th is None:
            continue
        y, c = w.get("publication_year") or 0, w.get("cited_by_count") or 0
        if wid not in THEME and wid not in KEY:
            lo = MIN_CITES[th]
            if th in ("crime", "mh", "wb", "person") and X.has(FUT, t):
                lo = (15, 0)
            if th == "mh" and X.has(r"hopeless", t) and not X.has(r"futur", t):
                lo = (150, 20)
            if (y < 2018 and c < lo[0]) or (y >= 2018 and c < lo[1]) or y > 2026:
                continue
        chosen.append((w, th))
    print(f"{len(chosen)} works pass the rules", file=sys.stderr)

    def rec(item):
        w, th = item
        r = X.record_from_openalex(w, cls=th, theme=th)
        return fix_record(r) if r else None

    with cf.ThreadPoolExecutor(3) as ex:
        recs = [r for r in ex.map(rec, chosen) if r]

    # duplicates: same DOI or same title -> keep the most cited record
    recs.sort(key=lambda r: (r["id"] not in KEY, -(r["cites"] or 0)))
    seen_doi, seen_t, papers, merged_into = {}, {}, [], {}
    for r in recs:
        d, nt = (r.get("doi") or "").lower(), norm_title(r["title"])
        keep = seen_doi.get(d) if d else None
        keep = keep or seen_t.get(nt)
        if keep:
            keep.setdefault("merged", []).append(r["id"])
            keep["refs_oa"] = sorted(set(keep["refs_oa"]) | set(r["refs_oa"]))
            keep["key"] = keep["key"] or r["id"] in KEY
            merged_into[r["id"]] = keep["id"]
            continue
        r["key"] = r["id"] in KEY
        if d:
            seen_doi[d] = r
        seen_t[nt] = r
        papers.append(r)
    ids = {p["id"] for p in papers}
    for p in papers:
        p["refs"] = sorted({merged_into.get(x, x) for x in p.pop("refs_oa")} & ids - {p["id"]})
        p["findings_source"] = "abstract" if p["findings"] != X.NA else X.NA
        p["added"] = TODAY
        p["in_zotero_before"] = False
    missing = [k for k in KEY if k not in ids and k not in merged_into]
    if missing:
        print("KEY papers missing from the map:", missing, file=sys.stderr)
    papers.sort(key=lambda p: (-(p.get("year") or 0), p["title"]))
    meta = {
        "updated": TODAY, "baseline": TODAY,
        "source": "OpenAlex (abstracts and citation links), Crossref (authors, issue years, DOI checks)",
        "strands": {"self": "The future self", "reg": "Self-regulation and goal pursuit",
                    "out": "Outcomes: mental health and crime", "bridge": "Bridges between strands"},
        "themes": [{"id": i, "label": l, "strand": s, "desc": X.THEME_DESC.get(i, "")} for i, l, s in X.THEMES],
    }
    json.dump({"meta": meta, "papers": papers}, open(os.path.join(HERE, "papers.json"), "w"),
              ensure_ascii=False, separators=(",", ":"))
    nk = sum(p["key"] for p in papers)
    print(f"papers.json: {len(papers)} papers, {nk} key", file=sys.stderr)


if __name__ == "__main__":
    main()
