#!/usr/bin/env python3
"""First build of the FutureU literature map: fetch candidate works from OpenAlex.

Step 1 of 2 (step 2 is build_initial.py). Runs the OpenAlex searches listed in
QUERIES, then fetches the works most often cited by the hits. Every response is
cached as JSON in a scratch directory, so a rerun costs nothing. No e-mail address
or name is sent; requests carry a generic User-Agent only.

    python3 futureU-overview/gather.py --cache /tmp/futureU-cache

OpenAlex without a key: a search page costs $0.001 and a filter page $0.0001 of a
$0.10 daily budget shared by everyone on the same IP address. This script uses
about $0.03. Standard library only.
"""
import argparse
import collections
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SELECT = ("id,doi,title,publication_year,publication_date,cited_by_count,authorships,primary_location,type,"
          "abstract_inverted_index,referenced_works,primary_topic,language")

# (label, search field, query, pages sorted by citations, pages of 2018+ works sorted by citations)
QUERIES = [
    ("future self-continuity", "title_and_abstract",
     '"future self-continuity" OR "future self continuity" OR "future self-identification" OR '
     '"future self identification" OR "connectedness to the future self" OR "future self-connectedness" OR '
     '"FutureU"', 2, 0),
    ("future self (title)", "title", '"future self" OR "future selves" OR "future-self"', 2, 0),
    ("future-self interventions", "title_and_abstract",
     '"age-progressed" OR "age progressed" OR "aged avatar" OR "future self avatar" OR "letter to the future self" '
     'OR "letters to the future self" OR "letter to future self" OR "future self-avatar"', 1, 0),
    ("possible selves", "title", '"possible selves" OR "possible self"', 1, 1),
    ("future orientation", "title",
     '"future orientation" OR "future-orientation" OR "time perspective" OR "consideration of future consequences" '
     'OR "temporal orientation" OR "future time perspective"', 2, 1),
    ("self-control", "title",
     '("self-control" OR "self control") AND (trait OR goal OR goals OR depletion OR future OR "long-term" OR '
     'wellbeing OR "well-being" OR success OR outcomes OR "self-regulation" OR habits OR temptation OR conflict)',
     2, 1),
    ("self-control and crime", "title",
     '("self-control" OR "self control") AND (crime OR criminal OR delinquency OR delinquent OR offending OR '
     'deviance OR victimization OR antisocial)', 2, 1),
    ("goal pursuit", "title",
     '"implementation intention" OR "implementation intentions" OR "mental contrasting" OR "goal setting" OR '
     '"goal pursuit" OR "goal attainment" OR "goal striving" OR "goal progress"', 2, 1),
    ("episodic future thinking", "title",
     '"episodic future thinking" OR "future thinking" OR "prospection" OR "episodic foresight" OR '
     '"imagining the future" OR "future-directed thinking" OR "future-oriented thinking" OR "mental time travel"',
     2, 1),
    ("delay discounting", "title",
     '("delay discounting" OR "temporal discounting" OR "intertemporal choice" OR "time preference" OR '
     '"time preferences") AND (future OR self OR "self-control" OR crime OR delinquency OR offending OR episodic '
     'OR depression OR personality OR adolescents OR impulsivity)', 1, 1),
    ("future thinking and mental health", "title",
     '("future thinking" OR "future orientation" OR hopelessness OR "future expectations" OR "future self" OR '
     '"positive future" OR "anticipated future" OR "future-directed") AND (depression OR depressive OR anxiety OR '
     'suicide OR suicidal OR "mental health" OR "well-being" OR wellbeing OR psychopathology)', 1, 1),
    ("future orientation and crime", "title",
     '("future orientation" OR "future self" OR "future expectations" OR "life expectancy" OR '
     '"anticipated early death" OR "time horizon" OR "time discounting" OR "present orientation" OR '
     '"consideration of future" OR "time preference" OR "future outlook") AND (crime OR criminal OR delinquency OR '
     'delinquent OR offending OR offenders OR antisocial OR violence OR recidivism)', 1, 1),
]


class Budget(Exception):
    pass


def get(url, cache):
    key = hashlib.sha1(url.encode()).hexdigest()
    fn = os.path.join(cache, key + ".json")
    if os.path.exists(fn):
        return json.load(open(fn))
    for _ in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "futureU-overview-build/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                cost = r.headers.get("x-ratelimit-cost-usd")
                left = r.headers.get("x-ratelimit-remaining-usd")
                d = json.load(r)
            print(f"  cost {cost}, left {left}", file=sys.stderr)
            json.dump(d, open(fn, "w"))
            time.sleep(1.2)
            return d
        except urllib.error.HTTPError as e:
            if e.code == 429:
                body = e.read().decode()[:300]
                if "a second" in body:  # boolean searches: at most one per second
                    time.sleep(2)
                    continue
                raise Budget(body)
            if e.code >= 500:
                time.sleep(5)
                continue
            raise
    raise SystemExit("OpenAlex keeps failing: " + url)


def works(params, cache):
    params = dict(params, select=SELECT, per_page=200)
    return get("https://api.openalex.org/works?" + urllib.parse.urlencode(params), cache)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="/tmp/futureU-cache")
    ap.add_argument("--top-refs", type=int, default=500, help="most-cited references to fetch")
    args = ap.parse_args()
    os.makedirs(args.cache, exist_ok=True)
    hits = {}
    for label, field, q, pages, recent in QUERIES:
        for page in range(1, pages + 1):
            d = works({"filter": f"{field}.search:{q}", "sort": "cited_by_count:desc", "page": page}, args.cache)
            for w in d["results"]:
                hits.setdefault(w["id"], dict(w, _q=label))
            if len(d["results"]) < 200:
                break
        for page in range(1, recent + 1):
            d = works({"filter": f"{field}.search:{q},from_publication_date:2018-01-01",
                       "sort": "cited_by_count:desc", "page": page}, args.cache)
            for w in d["results"]:
                hits.setdefault(w["id"], dict(w, _q=label))
        print(f"{label}: {len(hits)} works so far", file=sys.stderr)

    # the works most often cited by the hits
    cnt = collections.Counter(r for w in hits.values() for r in (w.get("referenced_works") or []))
    top = [r for r, n in cnt.most_common() if r not in hits and n >= 4][:args.top_refs]
    for i in range(0, len(top), 50):
        ids = "|".join(r.split("/")[-1] for r in top[i:i + 50])
        d = works({"filter": f"openalex_id:{ids}"}, args.cache)
        for w in d["results"]:
            hits.setdefault(w["id"], dict(w, _q="cited by the search hits", _refcount=cnt[w["id"]]))
    print(f"{len(hits)} works in total ({len(top)} most-cited references)", file=sys.stderr)
    json.dump(list(hits.values()), open(os.path.join(args.cache, "all_works.json"), "w"))


if __name__ == "__main__":
    main()
