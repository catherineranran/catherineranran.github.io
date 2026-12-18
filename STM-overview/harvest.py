#!/usr/bin/env python3
"""First build of papers.json for the short-term mindsets literature map.

Steps (every request is cached in --cache, so a rerun costs nothing):
  1. OpenAlex title/abstract searches (QUERIES), most-cited first, all years and 2018+.
  2. Semantic Scholar searches (S2_QUERIES) to find further DOIs; each DOI is then
     fetched as an OpenAlex record (single-work lookups are free).
  3. Named classics, fetched by DOI (CLASSIC_DOIS; DOIs were looked up in Crossref and
     checked against title, first author and year).
  4. The works most often cited by the relevant papers (top REF_TOP), fetched by ID.
  5. Relevance rules (extract.raw_class), citation thresholds, de-duplication, field
     extraction (extract.record_from_openalex, with Crossref for authors and year),
     key flags (KEY_DOIS), theme corrections (THEME_FIX) and citation links.

No e-mail address or personal name is sent with any request. Standard library only.

    python3 STM-overview/harvest.py --cache /tmp/stm_cache
"""
import argparse
import collections
import datetime as dt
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
import extract as E  # noqa: E402

UA = {"User-Agent": "stm-overview-build/1.0"}
SELECT = ("id,doi,title,publication_year,publication_date,cited_by_count,authorships,primary_location,type,"
          "abstract_inverted_index,referenced_works,topics,language")
BUILD_DATE = "2026-12-18"

# (label, OpenAlex search field, query)
QUERIES = [
    ("short-term mindsets", "title_and_abstract",
     '"short-term mindset" OR "short-term mindsets" OR "short term mindset" OR "short term mindsets"'),
    ("future orientation", "title_and_abstract",
     '"future orientation" AND (delinquency OR delinquent OR crime OR criminal OR offending OR antisocial OR violence '
     'OR "risk behavior" OR "risk behaviour" OR "risk taking" OR "substance use" OR health OR poverty OR adversity OR '
     'parenting OR education OR saving)'),
    ("consideration of future consequences", "title", '"consideration of future consequences" OR "future consequences"'),
    ("time perspective", "title",
     '"time perspective" OR "temporal orientation" OR "time orientation" OR "temporal focus"'),
    ("discounting: antecedents", "title_and_abstract",
     '("delay discounting" OR "temporal discounting" OR "time preference" OR "time preferences") AND (poverty OR '
     'scarcity OR "socioeconomic" OR income OR childhood OR "early life" OR harsh OR unpredictab OR stress OR '
     '"life history" OR mortality OR parenting)'),
    ("discounting: consequences", "title_and_abstract",
     '("delay discounting" OR "temporal discounting" OR "time preference" OR "time preferences") AND (crime OR '
     'criminal OR offending OR delinquency OR addiction OR "substance use" OR smoking OR obesity OR "health behavior" '
     'OR saving OR debt OR education OR "risk taking" OR gambling)'),
    ("present bias", "title",
     '"present bias" OR "present-biased" OR "present biased" OR "hyperbolic discounting" OR "quasi-hyperbolic" OR '
     '"present-focused" OR "present focus"'),
    ("scarcity", "title_and_abstract",
     '(scarcity OR poverty) AND ("cognitive function" OR bandwidth OR tunneling OR mindset OR "time horizon" OR '
     '"short-sighted" OR "future-oriented" OR myopi OR "decision making" OR "intertemporal choice")'),
    ("self-control and crime", "title",
     '("self-control" OR "self control" OR impulsivity OR impulsiveness OR impulsive) AND (crime OR criminal OR '
     'delinquency OR delinquent OR offending OR offenders OR deviance OR antisocial OR victimization)'),
    ("life history", "title_and_abstract",
     '("life history strategy" OR "life history strategies" OR "life history theory" OR "fast life history" OR '
     '"slow life history" OR "life-history") AND (harsh OR unpredictab OR adversity OR impulsiv OR "risk taking" OR '
     '"future" OR discount OR crime OR delinquency OR mortality OR "time preference")'),
    ("harsh environments", "title_and_abstract",
     '("harsh environment" OR "harsh environments" OR "environmental unpredictability" OR "childhood unpredictability" '
     'OR "unpredictable environment" OR "early-life adversity" OR "childhood adversity" OR "childhood poverty" OR '
     '"childhood socioeconomic") AND (impulsiv OR "delay discounting" OR "future orientation" OR "present" OR '
     '"self-control" OR "time preference" OR "risk taking" OR "delay of gratification")'),
    ("delay of gratification", "title",
     '"delay of gratification" OR "delay gratification" OR "delayed gratification" OR "marshmallow test" OR '
     '"marshmallow"'),
    ("life expectancy", "title_and_abstract",
     '("subjective life expectancy" OR "perceived life expectancy" OR "anticipated early death" OR "anticipated early '
     'mortality" OR "expected lifespan" OR "perceived mortality") AND (risk OR crime OR delinquency OR offending OR '
     'health OR saving OR "future orientation" OR discount)'),
    ("future self", "title",
     '"future self" OR "future selves" OR "future self-continuity" OR "future self continuity" OR "possible selves"'),
    ("childhood self-control", "title",
     '("self-control" OR "self control" OR impulsivity) AND (childhood OR "life course" OR adulthood OR "later life" '
     'OR "health, wealth" OR "socioeconomic")'),
]
# Semantic Scholar bulk-search syntax (+ = AND, | = OR)
S2_QUERIES = [
    ("life history 2", '"life history" + (impulsivity | "delay discounting" | "future orientation" | "time preference" | delinquency | crime | "risk taking")'),
    ("harsh 2", '(unpredictability | harshness | "early adversity" | "childhood adversity") + (impulsivity | "delay discounting" | "future orientation" | "self-control" | "risk taking" | "temporal discounting")'),
    ("scarcity 2", 'scarcity + (poverty | mindset | bandwidth | cognitive | "decision making")'),
    ("poverty and cognition", 'poverty + ("cognitive function" | "decision making" | "time preference" | discounting | psychology)'),
    ("general theory of crime", '"general theory of crime" | "self-control theory" | "low self-control"'),
    ("intertemporal choice", '"intertemporal choice"'),
    ("episodic future thinking", '"episodic future thinking" + (discounting | impulsive | health | obesity | smoking | alcohol)'),
    ("crime and discounting", '(crime | criminal | offending | delinquency | deterrence) + ("present orientation" | "time discounting" | "discount rate" | "time horizon" | "present bias" | impatience)'),
    ("self-control over the life course", '"self-control" + (childhood | "life course") + (health | wealth | crime | outcomes)'),
    ("present bias 2", '"present bias" | "hyperbolic discounting" | "quasi-hyperbolic"'),
    ("short-term mindsets 2", '"short-term mindset" | "short-term mindsets"'),
    ("future self 2", '"future self-continuity" | ("future self" + (saving | delinquency | ethical | health | discounting | virtual))'),
]
CLASSIC_DOIS = json.load(open(os.path.join(HERE, "classics.json")))["dois"]
# Highly cited works that the keyword rules miss (no construct word in the title), added by hand.
WHITELIST_IDS = ["W4251562186", "W1963883253", "W2027182904", "W2054515032", "W2016124154", "W2113390049",
                 "W2164030952", "W2089457241", "W1658393192"]
REF_TOP = 700
# Journal articles that OpenAlex files under a CrimRxiv/SSRN DOI without a Crossref link to the journal version.
# Journal DOIs found by Crossref search and checked against title, authors and venue.
DOI_FIX = {
    "10.21428/cb6ab371.ecf6c2e7": "10.1146/annurev-criminol-022422-124536",
    "10.21428/cb6ab371.2f674652": "10.1007/s40865-024-00249-2",
    "10.21428/cb6ab371.c916f57c": "10.1111/jora.12973",
    "10.21428/cb6ab371.fb5255a7": "10.1186/s40814-025-01709-2",
    "10.21428/cb6ab371.b66c1f3c": "10.1007/s11121-023-01609-y",
    "10.21428/cb6ab371.69c45e6d": "10.2147/prbm.s391406",
    "10.21428/cb6ab371.0b707fe2": "10.1186/s40359-022-01025-x",
    "10.21428/cb6ab371.0281e740": "10.1146/annurev-criminol-011419-041344",
    "10.2139/ssrn.2157916": "10.1016/j.jdeveco.2015.07.007",
}

KEY_DOIS = set(json.load(open(os.path.join(HERE, "classics.json")))["key"])
THEME_FIX = json.load(open(os.path.join(HERE, "classics.json")))["theme_fix"]
THEME_DESC = {
    "stm": "Work by van Gelder, Frankenhuis and colleagues that treats short-term mindsets as a present-focused "
           "orientation that can shift within persons, and links it to punitive parenting, victimization, peers, "
           "harsh environments and delinquency.",
    "lht": "Evolutionary accounts in which harsh or unpredictable conditions favour faster, more present-oriented "
           "strategies; includes formal models and critiques of life-history theory in psychology.",
    "harsh": "Antecedents: childhood adversity, unpredictability, low socioeconomic status, mortality cues and "
             "subjective life expectancy.",
    "futself": "Future-self continuity, episodic future thinking and interventions (including VR and smartphone "
               "apps) that try to lengthen people's time horizons.",
    "scarcity": "Scarcity and poverty as causes of present-focused choice, cognitive load and borrowing.",
    "gtc": "Gottfredson and Hirschi's general theory of crime and the large literature testing low self-control "
           "as a cause of offending and victimization.",
    "crimtime": "Time discounting, present orientation, deterrence and anticipated early death in criminal "
                "decision-making.",
}


# ------------------------------------------------------------------- fetching (cached)
def cached(path, fetch):
    if os.path.exists(path):
        return json.load(open(path))
    d = fetch()
    if d is not None:
        json.dump(d, open(path, "w"))
    return d


def urlget(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            if e.code in (429, 503):
                time.sleep(5 + 5 * i)
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(3)
    raise SystemExit("gave up on " + url)


def oa_list(cache, params):
    params = dict(params)
    params.setdefault("select", SELECT)
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    return cached(os.path.join(cache, "raw", hashlib.md5(url.encode()).hexdigest() + ".json"), lambda: urlget(url))


def oa_one(cache, key):
    k = key if key.startswith("W") else "doi:" + key
    url = "https://api.openalex.org/works/" + urllib.parse.quote(k, safe=":/") + "?select=" + SELECT
    d = cached(os.path.join(cache, "single", hashlib.md5(k.lower().encode()).hexdigest() + ".json"),
               lambda: (time.sleep(0.12), urlget(url))[1])
    return d or None


def s2_bulk(cache, q, year=None, n=300):
    params = {"query": q, "fields": "externalIds,title,year,citationCount", "sort": "citationCount:desc"}
    if year:
        params["year"] = year
    url = "https://api.semanticscholar.org/graph/v1/paper/search/bulk?" + urllib.parse.urlencode(params)

    def f():
        d = urlget(url)
        d["data"] = (d.get("data") or [])[:n]
        d.pop("token", None)
        time.sleep(1.2)
        return d
    return cached(os.path.join(cache, "s2", hashlib.md5(url.encode()).hexdigest() + ".json"), f)


def crossref_cached(cache, need):
    """Crossref record for a DOI. The anonymous Crossref pool is slow, so new lookups are made only for
    DOIs in `need` (key papers, preprint DOIs, author names with particles); other records keep
    OpenAlex authors and year."""
    def cw(doi):
        url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
        p = os.path.join(cache, "crossref", hashlib.md5(doi.lower().encode()).hexdigest() + ".json")
        if not os.path.exists(p) and doi.lower() not in need:
            return None
        d = cached(p, lambda: (time.sleep(0.25), urlget(url))[1])
        return (d or {}).get("message")
    return cw


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:80]


# ------------------------------------------------------------------- build
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default="/tmp/stm-overview-cache")
    args = ap.parse_args()
    C = args.cache
    for d in ("raw", "single", "s2", "crossref"):
        os.makedirs(os.path.join(C, d), exist_ok=True)
    need = set()
    E.crossref_work = crossref_cached(C, need)

    pool, origin = {}, {}

    def add(w, how):
        if w and w.get("id"):
            wid = w["id"].split("/")[-1]
            pool[wid] = w
            origin.setdefault(wid, how)

    for label, field, q in QUERIES:
        for extra in ("", ",publication_year:>2017"):
            for w in oa_list(C, {"filter": f"{field}.search:{q}{extra}", "sort": "cited_by_count:desc",
                                 "per_page": 200}).get("results", []):
                add(w, "openalex:" + label)
    have_doi = {(w.get("doi") or "").lower().replace("https://doi.org/", "") for w in pool.values()}
    for label, q in S2_QUERIES:
        for yr in (None, "2018-"):
            for p in s2_bulk(C, q, yr).get("data", []):
                doi = ((p.get("externalIds") or {}).get("DOI") or "").lower()
                t, y, c = p.get("title") or "", p.get("year") or 0, p.get("citationCount") or 0
                if doi and doi not in have_doi and E.raw_class(t, "", "article", "en") and \
                        (c >= 25 if y < 2018 else c >= 3):
                    add(oa_one(C, doi), "s2:" + label)
    forced = set()
    for doi in CLASSIC_DOIS:
        w = oa_one(C, doi)
        if w:
            add(w, "classic")
            forced.add(w["id"].split("/")[-1])
    for wid in WHITELIST_IDS:
        add(oa_one(C, wid), "whitelist")
        forced.add(wid)

    def classify(w):
        t = w.get("title") or ""
        a = E.abstract_text(w.get("abstract_inverted_index"))
        return E.raw_class(t, a, w.get("type"), w.get("language"))

    rel = {wid for wid, w in pool.items() if classify(w)}
    cnt = collections.Counter(r.split("/")[-1] for wid in rel for r in (pool[wid].get("referenced_works") or []))
    for wid, _ in [(k, c) for k, c in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
                   if k not in pool and c >= 5][:REF_TOP]:
        add(oa_one(C, wid), "cited-by-map")
    print(f"pool: {len(pool)} works", file=sys.stderr)

    excluded = {l.split("#")[0].strip() for l in open(os.path.join(HERE, "excluded.txt"))
                if l.split("#")[0].strip()} if os.path.exists(os.path.join(HERE, "excluded.txt")) else set()
    sel = []
    for wid, w in sorted(pool.items()):
        if wid in excluded:
            continue
        doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
        c = "core" if wid in forced else classify(w)
        if not c:
            continue
        t = w.get("title") or ""
        a = E.abstract_text(w.get("abstract_inverted_index"))
        th = THEME_FIX.get(doi) or THEME_FIX.get(wid) or E.theme_for(c, t, a)
        y, n = w.get("publication_year") or 0, w.get("cited_by_count") or 0
        keep = wid in forced or doi in KEY_DOIS or th == "stm" or \
            (n >= 50 if y < 2018 else (n >= 8 if y < 2025 else n >= 2))
        if keep:
            sel.append((w, c, th))

    for w, c, th in sel:
        doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
        names = " ".join((a.get("author") or {}).get("display_name") or "" for a in w.get("authorships") or [])
        if doi in DOI_FIX:
            need.add(DOI_FIX[doi])
        if doi and (doi in KEY_DOIS or E.is_preprint_doi(doi) or th == "stm" or
                    re.search(r"\b(van|von|de|der|den|di|da|du|la|le|ter|ten)\b", names)):
            need.add(doi)
    print(f"selected: {len(sel)}; Crossref lookups allowed for {len(need)}", file=sys.stderr)

    # de-duplicate by title: published version first, then more citations
    sel.sort(key=lambda x: (E.is_preprint_doi((x[0].get("doi") or "").replace("https://doi.org/", "")),
                            not x[0].get("doi"),
                            x[0].get("type") not in ("article", "review", "book", "book-chapter"),
                            -(x[0].get("cited_by_count") or 0)))
    seen, recs, merged = {}, [], collections.defaultdict(list)
    for w, c, th in sel:
        nt = norm_title(w.get("title"))
        wid = w["id"].split("/")[-1]
        if nt in seen:
            merged[seen[nt]].append(wid)
            continue
        oa_doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
        if oa_doi in DOI_FIX:
            r = E.record_from_openalex(dict(w, doi="https://doi.org/" + DOI_FIX[oa_doi]), cls=c, theme=th)
            r["preprint_doi"] = oa_doi
        else:
            r = E.record_from_openalex(w, cls=c, theme=th)
        if r is None:
            continue
        if r["year"] and r["year"] >= 2010:  # he published as Hal E. Hershfield from 2010 on (Crossref bylines)
            r["authors_full"] = r["authors_full"].replace("Hal Ersner-Hershfield", "Hal E. Hershfield")
            if r["authors"].startswith("Ersner-Hershfield"):
                r["authors"] = r["authors"].replace("Ersner-Hershfield", "Hershfield", 1)
                r["author_sort"] = r["author_sort"].replace("ersner-hershfield", "hershfield", 1)
        seen[nt] = r["id"]
        if (r.get("doi") or "").lower() in {x.get("doi") for x in recs if x.get("doi")}:
            merged[[x["id"] for x in recs if x.get("doi") == r["doi"].lower()][0]].append(wid)
            continue
        r["doi"] = (r.get("doi") or "").lower() or None
        if not r["doi"]:  # landing pages of DOI-less records are often library catalogues; OpenAlex is stable
            r["url"] = "https://openalex.org/" + r["id"]
        r["key"] = (r["doi"] or "") in KEY_DOIS or (r.get("preprint_doi") or "").lower() in KEY_DOIS or \
            r["id"] in KEY_DOIS
        r["findings_source"] = "abstract" if r["findings"] != E.NA else E.NA
        r["source"] = origin.get(wid, "")
        r["added"] = BUILD_DATE
        r["zotero"] = None
        recs.append(r)
        if len(recs) % 200 == 0:
            print(f"  {len(recs)} records", file=sys.stderr)
    ids = {r["id"] for r in recs}
    alias = {m: k for k, ms in merged.items() for m in ms}
    for r in recs:
        refs = {alias.get(x, x) for x in r.pop("refs_oa")}
        r["refs"] = sorted((refs & ids) - {r["id"]})
        if merged.get(r["id"]):
            r["merged"] = merged[r["id"]]

    recs.sort(key=lambda p: (-(p.get("year") or 0), p["title"]))
    meta = {
        "updated": BUILD_DATE,
        "baseline": BUILD_DATE,
        "source": "OpenAlex (records, abstracts and citation links), Semantic Scholar (search), Crossref "
                  "(DOI, author and year checks)",
        "themes": [dict(id=t[0], label=t[1], strand=t[2], **({"desc": THEME_DESC[t[0]]} if t[0] in THEME_DESC else {}))
                   for t in E.THEMES],
        "strands": {"psy": "Psychology: time perspective, future orientation, self-control",
                    "econ": "Economics & decision science: discounting, present bias, scarcity",
                    "crim": "Criminology: short-term mindsets, self-control theory, offending",
                    "bridge": "Bridges: life history, harsh environments, future-self interventions"},
    }
    json.dump({"meta": meta, "papers": recs}, open(os.path.join(HERE, "papers.json"), "w"),
              ensure_ascii=False, separators=(",", ":"))
    k = sum(r["key"] for r in recs)
    print(f"papers.json: {len(recs)} papers, {k} key", file=sys.stderr)
    missing = KEY_DOIS - {r["doi"] for r in recs} - {(r.get("preprint_doi") or "").lower() for r in recs} - ids
    if missing:
        print("key DOIs not in papers.json:", sorted(missing), file=sys.stderr)


if __name__ == "__main__":
    main()
