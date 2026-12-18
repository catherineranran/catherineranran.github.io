#!/usr/bin/env python3
"""Weekly search for new papers for the FutureU literature map (future self, self-regulation, outcomes).

Runs the same OpenAlex searches that built papers.json, keeps works published since
the last run (with a 30-day overlap, because OpenAlex indexes late), drops anything
already in papers.json, in excluded.txt or already in candidates.json, applies the
relevance rules in extract.py, and writes the rest to candidates.json and
candidates.md for review. It never edits papers.json; build.py does that after review.

Standard library only.

    python3 update.py                    # since the last run
    python3 update.py --since 2026-11-01 # explicit start date
    OPENALEX_API_KEY=... python3 update.py   # optional, raises OpenAlex's daily budget

Without an API key OpenAlex allows a small free budget per day; one run uses about
15 search requests ($0.015).
"""
import argparse
import datetime as dt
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
import extract  # noqa: E402

PAPERS = os.path.join(HERE, "papers.json")
EXCLUDED = os.path.join(HERE, "excluded.txt")
CAND_JSON = os.path.join(HERE, "candidates.json")
CAND_MD = os.path.join(HERE, "candidates.md")
STATE = os.path.join(HERE, "update_state.json")

SELECT = ("id,doi,title,publication_year,publication_date,cited_by_count,authorships,primary_location,type,"
          "abstract_inverted_index,referenced_works,topics,language")
# (label, OpenAlex search field, query) - the searches used for the first build (see gather.py)
QUERIES = [
    ("future self-continuity", "title_and_abstract",
     '"future self-continuity" OR "future self continuity" OR "future self-identification" OR '
     '"future self identification" OR "connectedness to the future self" OR "future self-connectedness" OR '
     '"FutureU"'),
    ("future self (title)", "title", '"future self" OR "future selves" OR "future-self"'),
    ("future-self interventions", "title_and_abstract",
     '"age-progressed" OR "age progressed" OR "aged avatar" OR "future self avatar" OR "letter to the future self" '
     'OR "letters to the future self" OR "letter to future self" OR "future self-avatar"'),
    ("possible selves", "title", '"possible selves" OR "possible self"'),
    ("future orientation", "title",
     '"future orientation" OR "future-orientation" OR "time perspective" OR "consideration of future consequences" '
     'OR "temporal orientation" OR "future time perspective"'),
    ("self-control", "title",
     '("self-control" OR "self control") AND (trait OR goal OR goals OR depletion OR future OR "long-term" OR '
     'wellbeing OR "well-being" OR success OR outcomes OR "self-regulation" OR habits OR temptation OR conflict)'),
    ("self-control and crime", "title",
     '("self-control" OR "self control") AND (crime OR criminal OR delinquency OR delinquent OR offending OR '
     'deviance OR victimization OR antisocial)'),
    ("goal pursuit", "title",
     '"implementation intention" OR "implementation intentions" OR "mental contrasting" OR "goal setting" OR '
     '"goal pursuit" OR "goal attainment" OR "goal striving" OR "goal progress"'),
    ("episodic future thinking", "title",
     '"episodic future thinking" OR "future thinking" OR "prospection" OR "episodic foresight" OR '
     '"imagining the future" OR "future-directed thinking" OR "future-oriented thinking" OR "mental time travel"'),
    ("delay discounting", "title",
     '("delay discounting" OR "temporal discounting" OR "intertemporal choice" OR "time preference" OR '
     '"time preferences") AND (future OR self OR "self-control" OR crime OR delinquency OR offending OR episodic '
     'OR depression OR personality OR adolescents OR impulsivity)'),
    ("future thinking and mental health", "title",
     '("future thinking" OR "future orientation" OR hopelessness OR "future expectations" OR "future self" OR '
     '"positive future" OR "anticipated future" OR "future-directed") AND (depression OR depressive OR anxiety OR '
     'suicide OR suicidal OR "mental health" OR "well-being" OR wellbeing OR psychopathology)'),
    ("future orientation and crime", "title",
     '("future orientation" OR "future self" OR "future expectations" OR "life expectancy" OR '
     '"anticipated early death" OR "time horizon" OR "time discounting" OR "present orientation" OR '
     '"consideration of future" OR "time preference" OR "future outlook") AND (crime OR criminal OR delinquency OR '
     'delinquent OR offending OR offenders OR antisocial OR violence OR recidivism)'),
]


def get(params, tries=6):
    params = dict(params)
    if os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "futureU-overview-update/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode()[:300]
            if e.code == 429 and "a second" in body:  # boolean searches: at most one per second
                time.sleep(2)
                continue
            if e.code in (429, 503):
                try:
                    wait = int(json.loads(body).get("retryAfter", 15))
                except Exception:
                    wait = 15
                print(f"  rate limited, waiting {wait}s", file=sys.stderr)
                time.sleep(wait + 1)
                continue
            raise SystemExit(f"OpenAlex error {e.code}: {body}")
    raise SystemExit("OpenAlex kept refusing; try again later or set OPENALEX_API_KEY.")


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:80]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", help="YYYY-MM-DD; default: last run minus 30 days")
    ap.add_argument("--max-pages", type=int, default=3, help="pages of 200 per query (default 3)")
    args = ap.parse_args()

    today = dt.date.today().isoformat()
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"last_run": "2026-12-18"}
    since = args.since or (dt.date.fromisoformat(state["last_run"]) - dt.timedelta(days=30)).isoformat()

    data = json.load(open(PAPERS))
    have_ids = {p["id"] for p in data["papers"]}
    have_doi = {(p.get(k) or "").lower() for p in data["papers"] for k in ("doi", "preprint_doi") if p.get(k)}
    have_title = {norm_title(p["title"]) for p in data["papers"]}
    # preprints in papers.json, by title: a later journal version replaces them (see build.py)
    preprints = {norm_title(p["title"]): p["id"] for p in data["papers"]
                 if extract.is_preprint_doi(p.get("doi")) or re.search(r"preprint|rxiv|ssrn|proceedings",
                                                                        (p.get("journal") or "").lower())}
    excluded = {l.split("#")[0].strip() for l in open(EXCLUDED) if l.split("#")[0].strip()} \
        if os.path.exists(EXCLUDED) else set()
    cands = json.load(open(CAND_JSON)) if os.path.exists(CAND_JSON) else []
    cand_ids = {c["id"] for c in cands}

    found, kept = 0, []
    for label, field, q in QUERIES:
        for page in range(1, args.max_pages + 1):
            d = get({"filter": f"{field}.search:{q},from_publication_date:{since}", "select": SELECT,
                     "per_page": 200, "page": page})
            res = d.get("results", [])
            found += len(res)
            for w in res:
                wid = w["id"].split("/")[-1]
                doi = (w.get("doi") or "").replace("https://doi.org/", "").lower()
                nt = norm_title(w.get("title"))
                replaces = preprints.get(nt) if (doi and not extract.is_preprint_doi(doi)
                                                 and (w.get("type") == "article")) else None
                if wid in have_ids or wid in excluded or wid in cand_ids or (doi and doi in have_doi) \
                        or (nt in have_title and not replaces):
                    continue
                rec = extract.record_from_openalex(w)
                if rec is None:
                    continue
                if (rec.get("doi") or "").lower() in have_doi:
                    continue  # the journal version of a preprint we already list
                if replaces:
                    rec["replaces"] = replaces
                rec["refs"] = [r for r in rec.pop("refs_oa") if r in have_ids]
                rec.update({"status": "pending", "query": label, "found": today, "key": False})
                kept.append(rec)
                cand_ids.add(wid)
                have_title.add(norm_title(w.get("title")))
            if len(res) < 200:
                break
        print(f"{label}: searched", file=sys.stderr)

    cands.extend(kept)
    json.dump(cands, open(CAND_JSON, "w"), ensure_ascii=False, indent=1)
    write_md(cands)
    json.dump({"last_run": today, "last_since": since}, open(STATE, "w"), indent=1)
    pending = sum(c["status"] == "pending" for c in cands)
    print(f"{found} works returned since {since}; {len(kept)} new candidates; {pending} pending review "
          f"in candidates.json / candidates.md")


def write_md(cands):
    themes = {t[0]: t[1] for t in extract.THEMES}
    lines = ["# Candidates for the FutureU overview", "",
             "Set `status` in candidates.json to `accept` or `reject` (optionally change `theme` or set "
             "`key: true`), then run `python3 build.py`.", ""]
    for c in sorted(cands, key=lambda c: (c["status"] != "pending", c["theme"], -(c.get("cites") or 0))):
        lines.append(f"- [{c['status']}] **{c['title']}** - {c['authors']} ({c['year']}), *{c['journal']}*. "
                     f"Theme: {themes.get(c['theme'], c['theme'])}. {c['url']} `{c['id']}`"
                     + (f" (published version of `{c['replaces']}`; accepting it replaces that record)"
                        if c.get("replaces") else ""))
        if c.get("findings") and c["findings"] != extract.NA:
            lines.append(f"  - {c['findings']}")
    open(CAND_MD, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
