#!/usr/bin/env python3
"""First build of papers.json for the fear-of-crime map: OpenAlex searches, then the
works most often cited by the matched papers, then named classics by DOI.
Caches raw OpenAlex responses in /tmp/foc_cache so a rerun costs nothing.
Never sends an e-mail address. Standard library only."""
import hashlib, json, os, sys, time, urllib.parse, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CACHE = "/tmp/foc_cache"; os.makedirs(CACHE, exist_ok=True)
SELECT = ("id,doi,title,publication_year,publication_date,cited_by_count,authorships,primary_location,type,"
          "abstract_inverted_index,referenced_works,topics,language")
UA = {"User-Agent": "fearofcrime-overview-build/1.0"}


def get(path, params=None):
    url = "https://api.openalex.org/" + path + ("?" + urllib.parse.urlencode(params) if params else "")
    f = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                rem = r.headers.get("x-ratelimit-remaining")
                d = json.load(r)
            json.dump(d, open(f, "w"))
            print(f"  fetched ({rem} credits left) {url[:120]}", file=sys.stderr)
            return d
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 503):
                print("  rate limited:", e.read()[:200], file=sys.stderr); time.sleep(20); continue
            raise
    raise SystemExit("OpenAlex refused")


def search(field, q, pages=1, extra="", sort="cited_by_count:desc"):
    out = []
    for p in range(1, pages + 1):
        d = get("works", {"filter": f"{field}.search:{q}" + extra, "select": SELECT, "per_page": 200,
                          "page": p, "sort": sort})
        out += d["results"]
        if len(d["results"]) < 200:
            break
    return out


def by_ids(ids):
    out = []
    ids = list(ids)
    for i in range(0, len(ids), 100):
        d = get("works", {"filter": "openalex_id:" + "|".join(ids[i:i + 100]), "select": SELECT, "per_page": 100})
        out += d["results"]
    return out


def by_dois(dois):
    out = []
    for i in range(0, len(dois), 50):
        d = get("works", {"filter": "doi:" + "|".join(dois[i:i + 50]), "select": SELECT, "per_page": 50})
        out += d["results"]
    return out


# The two OpenAlex searches that ran for the first build (18 Dec 2026). Further OpenAlex searches
# were planned but the shared free daily budget ran out; crossref_supplement.py covered those topics.
FIRST_BUILD = [
    ("fear of crime (title)", "title", '"fear of crime" OR "fear of victimization" OR "fear of victimisation" OR '
                                       '"worry about crime" OR "crime worry" OR "crime fear"',
     [(2, ""), (2, ",from_publication_date:2018-01-01"), (1, ",from_publication_date:2024-01-01")]),
    ("perceived safety", "title_and_abstract",
     '("perceived safety" OR "feelings of safety" OR "feeling unsafe" OR "feeling safe" OR "sense of safety" OR '
     '"perceptions of safety" OR "safety perception") AND (crime OR victimization OR victimisation OR violence OR '
     'harassment OR "at night")', [(1, ""), (1, ",from_publication_date:2018-01-01")]),
]

if __name__ == "__main__":
    raw = {}
    for label, field, q, plan in FIRST_BUILD:
        for pages, extra in plan:
            for w in search(field, q, pages, extra):
                w["_q"] = label
                raw.setdefault(w["id"].split("/")[-1], w)
        print(label, len(raw), file=sys.stderr)
    json.dump(raw, open("/tmp/foc_raw_search.json", "w"))
    print(len(raw), "unique works from searches")
