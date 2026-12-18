#!/usr/bin/env python3
"""First-build collection for the partners-in-crime literature map.

Runs the OpenAlex searches listed in QUERIES (each: the 200 most cited works, plus the
200 most cited since 2018 when a query has more than 200 hits), then fetches the works
most often cited by the hits. Raw OpenAlex records go to a cache directory (default
/tmp/pic-cache, outside the repo); make_papers.py turns them into papers.json.
No e-mail address is sent with any request. Standard library only.

    python3 partnersincrime-overview/collect.py            # searches
    python3 partnersincrime-overview/collect.py --refs 160 # also the 160 most cited references
"""
import argparse, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

CACHE = os.environ.get("PIC_CACHE", "/tmp/pic-cache")
SELECT = ("id,doi,title,publication_year,publication_date,cited_by_count,authorships,primary_location,type,"
          "abstract_inverted_index,referenced_works,topics,language")
AND_CRIME = "(delinquency OR delinquent OR crime OR criminal OR offending OR antisocial OR deviance OR deviant OR aggression OR violence)"
# (label, search field, query). The label is kept with each work as "q".
QUERIES = [
    ("peer selection/influence", "title",
     '"peer influence" OR "peer influences" OR "peer selection" OR "peer socialization" OR "friend selection" OR '
     '"friend influence" OR "selection and influence" OR "selection and socialization" OR "influence and selection" OR homophily'),
    ("peer pressure/presence", "title",
     '"peer pressure" OR "peer presence" OR "presence of peers" OR "susceptibility to peer" OR "resistance to peer" OR "peer conformity"'),
    ("deviant peers/contagion", "title",
     '"deviancy training" OR "peer contagion" OR "deviant peers" OR "deviant peer" OR "deviant friends" OR '
     '"antisocial friends" OR "antisocial peers" OR "aggressive peers" OR "aggressive friends"'),
    ("conformity/norms", "title",
     '(conformity OR "social contagion" OR "behavioral contagion" OR "descriptive norms" OR "social norms" OR "norm violation" OR "broken windows") AND '
     '(unethical OR dishonest OR dishonesty OR cheating OR antisocial OR deviant OR deviance OR aggression OR crime OR delinquency OR littering OR stealing)'),
    ("friends/partners", "title",
     '(friendship OR friendships OR friends OR "romantic partner" OR "romantic partners" OR "romantic relationships" OR "dating partner") AND '
     '(delinquency OR delinquent OR antisocial OR deviance OR deviant OR "risk taking" OR "risk-taking" OR offending OR crime OR "problem behavior")'),
    ("collaborative dishonesty", "title_and_abstract",
     '"collaborative dishonesty" OR "group dishonesty" OR "corrupt collaboration" OR "joint dishonesty" OR "dishonest collaboration" OR '
     '"collaborative cheating" OR "collective dishonesty" OR "lying in groups"'),
    ("dishonesty social", "title",
     '(cheating OR cheat OR dishonesty OR dishonest OR lying OR lie OR "unethical behavior" OR "unethical behaviour" OR "unethical conduct") AND '
     '(peer OR peers OR group OR groups OR team OR teams OR dyad OR dyads OR pairs OR partner OR partners OR social OR others OR contagion OR collaboration OR collaborative OR together OR observing)'),
    ("academic cheating peers", "title",
     '("academic dishonesty" OR "academic cheating" OR "academic misconduct" OR "student cheating" OR plagiarism) AND (peer OR peers OR friends OR social OR contextual OR norms OR classmates)'),
    ("co-offending", "title",
     'co-offending OR cooffending OR co-offender OR co-offenders OR cooffender OR cooffenders OR "group offending" OR "group crime" OR '
     'accomplice OR accomplices OR "lone offender" OR "solo offending" OR "solo offenders" OR "crime partners" OR "partners in crime"'),
    ("delinquent peers", "title",
     '"delinquent peers" OR "delinquent friends" OR "peer delinquency" OR "friends\' delinquency" OR "peer deviance" OR "peer effects" OR '
     '"delinquent peer" OR "peer association" OR "peer associations" OR "peer offending"'),
    ("social learning", "title",
     '("differential association" OR "social learning") AND (crime OR delinquency OR delinquent OR deviance OR offending OR criminal OR violence)'),
    ("unstructured socializing", "title_and_abstract",
     '("unstructured socializing" OR "unstructured socialising" OR "situational peer" OR "peer presence" OR "group context") AND (delinquency OR crime OR offending)'),
    ("networks selection/influence", "title_and_abstract",
     '("social network" OR "network analysis" OR SIENA OR "stochastic actor") AND (delinquency OR delinquent OR "co-offending" OR antisocial) AND selection AND influence'),
    ("gangs and groups", "title",
     '(gang OR gangs OR "youth groups" OR "troublesome youth") AND (peer OR peers OR group OR selection OR facilitation OR friends OR network OR networks OR membership)'),
    ("VR/experiments peers", "title_and_abstract",
     '("virtual reality" OR immersive) AND (peer OR peers OR group OR friend OR friends OR partner) AND (delinquency OR crime OR offending OR antisocial OR cheating OR dishonest OR dishonesty OR "risk taking")'),
    ("online peers", "title",
     '(online OR cyber OR "social media" OR internet OR digital) AND (peer OR peers OR friends OR network) AND (delinquency OR offending OR crime OR deviance OR deviant OR cybercrime)'),
    ("self-control & peers", "title",
     '("self-control" OR personality OR impulsivity OR "short-term mindsets" OR temperament OR "callous-unemotional") AND (peer OR peers OR friends) AND '
     + AND_CRIME),
]


def get(path, params):
    url = "https://api.openalex.org/" + path + "?" + urllib.parse.urlencode(params)
    if os.environ.get("OPENALEX_API_KEY"):
        url += "&api_key=" + os.environ["OPENALEX_API_KEY"]
    h = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + ".json")
    if os.path.exists(h):
        return json.load(open(h))
    for _ in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "partnersincrime-overview-build/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                rem = r.headers.get("x-ratelimit-remaining")
                d = json.load(r)
            json.dump(d, open(h, "w"))
            time.sleep(1.2 if path == "works" else 0.15)
            print(f"  ok (credits left {rem})", file=sys.stderr)
            return d
        except urllib.error.HTTPError as e:
            body = e.read().decode()[:300]
            if e.code == 429 and "a second" in body:
                time.sleep(3)
                continue
            if e.code == 429:
                print("  OpenAlex budget used up; skipped. " + body[:120], file=sys.stderr)
                return None
            print("  HTTP", e.code, body, file=sys.stderr)
            if e.code == 404:
                return None
            time.sleep(5)
    raise SystemExit("OpenAlex kept failing")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", type=int, default=0)
    ap.add_argument("--ids", help="file with extra OpenAlex IDs or DOIs to fetch (one per line)")
    a = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)
    rawf = os.path.join(CACHE, "raw.json")
    raw = json.load(open(rawf)) if os.path.exists(rawf) else {}

    def keep(w, label):
        wid = w["id"].split("/")[-1]
        r = raw.setdefault(wid, w)
        r.setdefault("q", [])
        if label not in r["q"]:
            r["q"].append(label)

    for label, field, q in QUERIES:
        print(label, file=sys.stderr)
        d = get("works", {"filter": f"{field}.search:{q}", "select": SELECT, "per_page": 200, "sort": "cited_by_count:desc"})
        if d is None:
            continue
        for w in d["results"]:
            keep(w, label)
        if d["meta"]["count"] > 200:
            d = get("works", {"filter": f"{field}.search:{q},from_publication_date:2018-01-01", "select": SELECT,
                              "per_page": 200, "sort": "cited_by_count:desc"})
            for w in (d or {}).get("results", []):
                keep(w, label)
        print(f"  hits {(d or {}).get('meta', {}).get('count')}", file=sys.stderr)

    def fetch_ids(ids, label):
        # single-work requests (/works/W.. or /works/doi:..) cost nothing against OpenAlex's daily budget
        for i in ids:
            w = get("works/" + (("doi:" + i) if i.startswith("10.") else i), {"select": SELECT})
            if w and w.get("id"):
                keep(w, label)

    if a.ids:
        lines = [l.split("#")[0].strip() for l in open(a.ids)]
        lines = [l for l in lines if l]
        fetch_ids(sorted({l for l in lines if l.startswith("W")} - set(raw)), "named")
        have_doi = {(w.get("doi") or "").lower().replace("https://doi.org/", "") for w in raw.values()}
        fetch_ids(sorted({l.lower() for l in lines if l.startswith("10.")} - have_doi), "named")
    if a.refs:
        sel = json.load(open(os.path.join(CACHE, "relevant_ids.json"))) if os.path.exists(os.path.join(CACHE, "relevant_ids.json")) else list(raw)
        c = Counter(r.split("/")[-1] for wid in sel for r in raw[wid].get("referenced_works") or [])
        top = [w for w, n in c.most_common() if w not in raw][:a.refs]
        fetch_ids(top, "cited by the search hits")
    json.dump(raw, open(rawf, "w"))
    print(len(raw), "works in", rawf)


if __name__ == "__main__":
    main()
