#!/usr/bin/env python3
"""Crossref searches that supplement the OpenAlex searches (Crossref costs nothing and needs no key).
Matched DOIs are then looked up one by one in OpenAlex (single-work lookups are free).
Anonymous requests; no e-mail address is sent."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request, hashlib, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import extract as E
UA = {"User-Agent": "fearofcrime-overview-build/1.0"}
CACHE = "/tmp/foc_cache_cr"; os.makedirs(CACHE, exist_ok=True)
CR_QUERIES = [
    "virtual reality fear of crime", "immersive virtual environment perceived safety crime",
    "virtual reality perceived safety street", "experience sampling fear of crime",
    "smartphone situational fear of crime", "ecological momentary assessment perceived safety",
    "street lighting fear of crime", "street view imagery perceived safety", "green space perceived safety crime",
    "fear of cybercrime", "fear of online victimization", "fear of sexual violence women public space",
    "situational fear of crime", "fear of crime physiological eye tracking", "perceived safety night walking women",
    "measuring fear of crime worry frequency", "functional fear of crime", "personality fear of crime",
    "fear of crime disorder incivilities", "fear of crime victimization paradox", "fear of crime media",
    "fear of crime police legitimacy", "fear of crime public transport", "fear of crime meta-analysis",
    "fear of crime review", "prospect refuge fear of crime", "CCTV fear of crime", "fear of crime older people",
    "geography of fear women", "fear of crime gender", "fear of crime neighbourhood",
    "fear of terrorism", "fear of crime well-being health", "fear of crime avoidance behaviour",
]
AUTHOR_QUERIES = [("van Gelder", "virtual reality"), ("van Gelder", "fear of crime"), ("Toet", "fear of crime"),
                  ("Solymosi", "fear of crime"), ("Jackson", "fear of crime"), ("Farrall", "fear of crime"),
                  ("Gray", "worry about crime"), ("Hale", "fear of crime"), ("Ferraro", "fear of crime"),
                  ("Warr", "fear of crime"), ("Chataway", "fear of crime"), ("Castro-Toledo", "fear of crime"),
                  ("Nasar", "fear of crime"), ("Valentine", "fear"), ("Pain", "fear"), ("Kitchen", "fear of crime")]


def cr(params):
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    f = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    import time
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                d = json.load(r)["message"]["items"]
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(3 * (i + 1))
    else:
        print("  Crossref refused:", url[:100], file=sys.stderr); return []
    time.sleep(0.4)
    json.dump(d, open(f, "w"))
    return d


def run():
    jobs = [{"query.bibliographic": q, "rows": 100, "select": "DOI,title,abstract,type"} for q in CR_QUERIES]
    jobs += [{"query.author": a, "query.bibliographic": q, "rows": 60, "select": "DOI,title,abstract,type"}
             for a, q in AUTHOR_QUERIES]
    dois = {}
    with cf.ThreadPoolExecutor(1) as ex:
        for items in ex.map(cr, jobs):
            for it in items:
                t = (it.get("title") or [""])[0]
                a = it.get("abstract") or ""
                a = __import__("re").sub(r"<[^>]+>", " ", a)
                if E.raw_class(t, a, "article", "en"):
                    dois[it["DOI"].lower()] = t
    return dois


if __name__ == "__main__":
    d = run()
    json.dump(d, open("/tmp/foc_cr_dois.json", "w"), indent=0)
    print(len(d), "Crossref DOIs pass the relevance rule")
