#!/usr/bin/env python3
"""First build of the Future of Crime literature map: fetch candidate works from OpenAlex.

Step 1 of 2 (step 2 is build_initial.py). Fetches the seed (SEED_DOIS, from
Ranran's Zotero collections), runs the OpenAlex searches listed in QUERIES, then fetches the works most often cited by the hits. Every response is
cached as JSON in a scratch directory, so a rerun costs nothing. No e-mail address
or name is sent; requests carry a generic User-Agent only.

    python3 FutureCrime-overview/gather.py --cache /tmp/futurecrime-cache

OpenAlex without a key: a search page costs $0.001 and a filter page $0.0001 of a
$0.10 daily budget shared by everyone on the same IP address. This script uses
about $0.05. Standard library only.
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

# The seed: the papers in Ranran's Zotero collections "§ future of crime" and "AI crime" (read-only), by DOI.
SEED_DOIS = """
10.1093/ojls/gqae018 10.1145/2696454.2696458 10.1109/roman.2016.7745207 10.1016/j.cognition.2024.105958
10.1126/science.aaf2654 10.1109/roman.2006.314398 10.1177/0018720819880641 10.1145/3411764.3445284
10.1016/j.chbah.2024.100107 10.1007/s13347-019-00362-x 10.1109/mitp.2023.3275489 10.1109/sp54263.2024.00182
10.21428/cb6ab371.aaf41028 10.1111/jols.12527 10.56701/shd.1293642 10.1525/nclr.2016.19.3.412
10.1007/s11948-018-00081-0 10.1186/s40163-020-00123-8 10.1177/1741659020917434 10.21428/cb6ab371.ec5fd968
10.1146/annurev-criminol-060326-043332 10.1007/s11186-026-09699-7 10.1038/s41586-025-09194-6
10.48550/arxiv.2506.05981 10.1038/s41586-026-10622-4
""".split()

AI = '("artificial intelligence" OR AI OR "machine learning" OR algorithm OR algorithms OR algorithmic OR robot OR robots OR "language model" OR "language models" OR LLM OR LLMs OR ChatGPT OR "generative AI" OR autonomous)'

# (label, search field, query, pages sorted by citations, pages of 2018+ works sorted by citations)
QUERIES = [
    ("AI and crime", "title",
     AI + ' AND (crime OR crimes OR criminal OR criminology OR criminological OR cybercrime OR offender OR offenders '
     'OR offending OR fraud OR terrorism OR "organized crime" OR "organised crime")', 2, 1),
    ("malicious use of AI", "title_and_abstract",
     '"malicious use of artificial intelligence" OR "malicious use of AI" OR "AI-enabled crime" OR "AI crime" OR '
     '"AI-enabled future crime" OR "artificial intelligence crime" OR "AI-enabled crimes" OR "AI-facilitated"', 1, 0),
    ("deepfakes and synthetic media", "title",
     'deepfake OR deepfakes OR "deep fake" OR "deep fakes" OR "synthetic media" OR "face swap" OR "voice cloning" '
     'OR "AI-generated image" OR "AI-generated images"', 2, 1),
    ("LLM misuse, phishing and fraud", "title",
     '("language model" OR "language models" OR LLM OR LLMs OR ChatGPT OR "generative AI" OR GPT-4 OR "AI-generated") '
     'AND (phishing OR fraud OR scam OR scams OR cybercrime OR malware OR malicious OR misuse OR criminal OR crime OR '
     'jailbreak OR jailbreaking OR hacking OR "social engineering" OR deception OR "dual use" OR "dual-use")', 2, 1),
    ("future and emerging crime", "title",
     '"future crime" OR "future crimes" OR "future of crime" OR "crimes of the future" OR "emerging crime" OR '
     '"emerging crimes" OR "new crimes" OR "crime harvest" OR "horizon scanning" OR "crime exponentiation" OR '
     '"technology and crime" OR "crime and technology"', 1, 0),
    ("cybercrime and technology", "title",
     '(cybercrime OR "cyber crime" OR "cyber-crime" OR "cyber criminals" OR cybercriminals) AND (technology OR '
     'technologies OR future OR emerging OR automation OR automated OR theory OR novelty OR "routine activity" OR '
     'opportunity OR criminology)', 1, 1),
    ("criminal liability of AI and robots", "title",
     '("criminal liability" OR "criminal responsibility" OR "criminal law" OR liability OR "legal personhood" OR '
     'personhood OR "legal personality" OR culpability OR "mens rea" OR punishment OR punishing) AND '
     '("artificial intelligence" OR AI OR robot OR robots OR robotic OR autonomous OR machine OR machines OR '
     'algorithm OR algorithms OR "artificial agents" OR "electronic persons")', 2, 1),
    ("responsibility gaps and machine ethics", "title",
     '("responsibility gap" OR "responsibility gaps" OR "retribution gap" OR "moral agency" OR "moral agent" OR '
     '"moral agents" OR "moral patiency" OR "artificial moral" OR "machine ethics" OR "moral responsibility") AND '
     '(machine OR machines OR robot OR robots OR AI OR artificial OR autonomous OR algorithm OR algorithms OR computer)',
     2, 1),
    ("autonomous vehicles: ethics and law", "title",
     '("autonomous vehicle" OR "autonomous vehicles" OR "self-driving" OR driverless OR "automated vehicle" OR '
     '"automated vehicles" OR "autonomous cars" OR "automated driving") AND (ethics OR ethical OR moral OR morality '
     'OR liability OR crash OR crashes OR responsibility OR blame OR law OR legal OR dilemma OR dilemmas OR harm)', 1, 1),
    ("AI agents and machine behaviour", "title",
     '"agentic AI" OR "AI agent" OR "AI agents" OR "autonomous agents" OR "artificial agents" OR "machine behaviour" '
     'OR "machine behavior" OR "algorithmic collusion" OR "AI deception" OR "deceptive AI" OR "AI risk" OR '
     '"catastrophic risks" OR "dangerous capabilities"', 1, 1),
    ("blame and punishment of machines", "title",
     '(blame OR blaming OR responsibility OR punish OR punishment OR punishing OR culpability OR "moral judgment" OR '
     '"moral judgments" OR "moral judgement" OR "moral judgements" OR "moral norms" OR "moral evaluation" OR '
     'intentionality OR intent OR wrongdoing OR accountability OR trust) AND (robot OR robots OR "artificial '
     'intelligence" OR AI OR machine OR machines OR algorithm OR algorithms OR "autonomous" OR "artificial agents" '
     'OR "AI agents")', 2, 1),
    ("moral dilemmas and machines", "title",
     '("moral machine" OR trolley OR "moral dilemma" OR "moral dilemmas" OR "moral decisions" OR "moral decision" OR '
     '"moral psychology") AND (robot OR robots OR machine OR machines OR AI OR autonomous OR artificial OR vehicle OR '
     'vehicles OR algorithm OR algorithms)', 1, 1),
    ("mind perception of machines", "title",
     '"mind perception" OR "mind attribution" OR "moral typecasting" OR "dimensions of mind" OR ((anthropomorphism OR '
     'anthropomorphic OR "agency attribution" OR "attributions of agency") AND (robot OR robots OR machine OR '
     'machines OR AI OR computer OR computers OR "artificial agents"))', 1, 1),
    ("futures and foresight methods", "title_and_abstract",
     '("horizon scanning" OR Delphi OR "futures research" OR "futures studies" OR foresight OR "scenario planning" OR '
     '"science fiction" OR "speculative design" OR "design fiction") AND (crime OR criminal OR criminology OR policing '
     'OR "criminal justice" OR cybercrime OR terrorism OR "artificial intelligence")', 1, 1),
    ("simulation and LLM-agent models of crime", "title",
     '("agent-based" OR "agent based" OR simulation OR simulating OR "computational model" OR "computational '
     'models" OR "generative agents" OR "LLM agents" OR "language model agents") AND (crime OR crimes OR criminal OR '
     'offender OR offenders OR burglary OR policing OR criminology OR robbery OR deterrence)', 1, 1),
    ("LLMs as simulated humans", "title",
     '"generative agents" OR "silicon samples" OR "silicon subjects" OR "homo silicus" OR "simulate human" OR '
     '"simulating human" OR "simulated participants" OR "LLM agents" OR "language model agents" OR '
     '("large language models" AND ("human behavior" OR "human behaviour" OR "social science" OR "human subjects" OR '
     '"survey responses" OR "psychological research"))', 1, 1),
    ("LLMs and criminal behaviour", "title_and_abstract",
     '("large language model" OR "large language models" OR LLM OR LLMs OR "generative AI") AND (criminology OR '
     '"criminal behavior" OR "criminal behaviour" OR "offender decision" OR "criminal decision" OR "crime simulation")',
     1, 0),
    ("machines and dishonesty", "title",
     AI + ' AND (dishonest OR dishonesty OR unethical OR cheating OR corrupt OR corruption OR lying OR lies)', 1, 0),
    ("virtual reality in criminology", "title",
     '("virtual reality" OR "virtual environment" OR "virtual environments" OR immersive OR VR) AND (crime OR '
     'criminal OR criminology OR criminological OR offender OR offenders OR offending OR aggression OR bystander OR '
     'bystanders OR violence OR burglary OR burglars OR theft OR police OR policing OR "decision making" OR deviance)',
     1, 1),
]
# Named works missing from the searches (classics, MAXLab VR work), each checked in Crossref before it was added.
NAMED_DOIS = """
10.1186/s40163-014-0010-5 10.1177/0022427816663997 10.1177/0022427818819696 10.1086/726691
10.1007/s11292-024-09645-6 10.1007/s11292-025-09681-w 10.1186/s40163-024-00236-4 10.1007/s11292-020-09430-1
10.1080/1068316x.2019.1708357 10.1080/1068316x.2022.2059480 10.1126/science.1134475 10.1177/a017405
10.1016/j.chb.2018.05.014 10.1109/hri.2016.7451743 10.1145/3479507 10.1038/s41562-021-01128-2
10.1038/s41586-025-09505-x
""".split()


class Budget(Exception):
    pass


def get(url, cache):
    key = hashlib.sha1(url.encode()).hexdigest()
    fn = os.path.join(cache, key + ".json")
    if os.path.exists(fn):
        return json.load(open(fn))
    for _ in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "futurecrime-overview-build/1.0"})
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
    ap.add_argument("--cache", default="/tmp/futurecrime-cache")
    ap.add_argument("--top-refs", type=int, default=500, help="most-cited references to fetch")
    args = ap.parse_args()
    os.makedirs(args.cache, exist_ok=True)
    hits = {}
    for name, dois in (("seed", SEED_DOIS), ("named", NAMED_DOIS)):
        for i in range(0, len(dois), 40):
            d = works({"filter": "doi:" + "|".join(dois[i:i + 40])}, args.cache)
            for w in d["results"]:
                hits.setdefault(w["id"], dict(w, _q=name))
    seed = [w for w in hits.values() if w["_q"] == "seed"]
    print(f"seed: {len(seed)} of {len(SEED_DOIS)} DOIs found in OpenAlex", file=sys.stderr)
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
    # references of the seed count three times: they are the field as Ranran's library sees it
    for w in seed:
        for r in (w.get("referenced_works") or []):
            cnt[r] += 2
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
