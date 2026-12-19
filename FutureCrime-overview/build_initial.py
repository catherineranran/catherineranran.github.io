#!/usr/bin/env python3
"""First build of the Future of Crime literature map, step 2 of 2 (step 1 is gather.py).

Reads the cached OpenAlex works, applies the relevance and theme rules in
extract.py, the citation thresholds below, the hand exclusions in excluded.txt and
the hand-checked theme and key decisions below, looks every DOI up in Crossref
(author particles, issue year, journal DOI for preprints) and writes papers.json.

    python3 FutureCrime-overview/build_initial.py --cache /tmp/futurecrime-cache

Standard library only. No e-mail address or name is sent to any API.
"""
import argparse
import html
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

TODAY = "2026-12-19"

# Minimum OpenAlex citations (before 2018, 2018 and later), by theme. Small literatures (AI crime, blame of
# machines, foresight, VR) keep nearly everything; large technical ones (deepfakes, LLM misuse) keep only the
# most cited work.
MIN_CITES = {"aicrime": (15, 3), "llmmisuse": (80, 50), "deepfake": (120, 50), "cyber": (60, 25), "liability": (40, 25),
             "gap": (90, 30), "av": (100, 30), "agents": (60, 25), "blame": (15, 5), "dilemma": (50, 15),
             "mind": (250, 80), "foresight": (20, 5), "sim": (40, 15), "vr": (25, 8)}
# Purely technical work needs far more citations: deepfake detection and face swapping, and jailbreak or
# prompt-injection attacks and defences; civil and product liability without a criminal-law angle.
DF_TECH = (1500, 800)
LLM_TECH = (1000, 700)
CIVIL = (150, 60)

# Hand-checked themes: the seed, named works and works the keyword rule files under the wrong theme.
THEME = {
    # seed (Ranran's Zotero collections)
    "W4396688371": "agents", "W2135226325": "dilemma", "W2556982596": "blame", "W4403052981": "dilemma",
    "W2466381818": "dilemma", "W2073314170": "blame", "W2980759073": "blame", "W3160907309": "blame",
    "W4404734496": "blame", "W2957102370": "liability", "W4383334323": "llmmisuse", "W4399412887": "llmmisuse",
    "W4404447289": "deepfake", "W4409099757": "deepfake", "W3121173917": "liability", "W2808102992": "aicrime",
    "W3047132612": "aicrime", "W3040286619": "aicrime", "W4413020575": "foresight", "W7167678628": "sim",
    "W7212476546": "aicrime", "W4385622913": "deepfake", "W4417252812": "sim", "W7212441408": "aicrime",
    "W4415956268": "agents",
    # named works and corrections
    "W2309507917": "liability", "W2948478361": "liability", "W4249855545": "cyber", "W2115040353": "mind",
    "W2013522791": "blame", "W2087710120": "gap", "W4232036072": "gap", "W2797784986": "dilemma",
    "W2089012547": "dilemma", "W4247462173": "gap", "W2128946698": "foresight", "W2150704630": "sim",
    "W4238185250": "foresight", "W2063288682": "foresight", "W2787887017": "aicrime", "W2783507141": "agents",
    "W2886363025": "dilemma", "W3037844834": "blame", "W2911687780": "blame", "W2131227926": "mind",
    "W3164113067": "agents", "W4414280302": "agents", "W2122201185": "cyber", "W2799669022": "blame",
    "W4235157082": "dilemma", "W3205553525": "blame", "W2910299111": "vr", "W2509004539": "vr", "W2130456320": "vr",
    "W3000669632": "vr", "W4385666879": "vr", "W3016271379": "vr", "W4404199942": "vr", "W4226088166": "vr",
    "W4412587007": "vr", "W4403553391": "vr",
    "W2831552117": "av", "W2567760986": "av", "W2793879128": "blame", "W4409746940": "mind", "W4313487376": "blame",
    "W3196674861": "blame", "W4389827878": "blame", "W3180298117": "dilemma", "W3046885864": "dilemma",
    "W4312856812": "mind", "W3204545732": "blame", "W3150639857": "blame", "W2081033530": "gap", "W4415286543": "llmmisuse",
    "W2910557979": "mind", "W2801888051": "mind", "W4360600749": "gap", "W7129012277": "gap", "W2026829965": "gap",
    "W2155646922": "gap", "W4223649245": "gap", "W1969004079": "gap", "W2605031541": "gap", "W2028753574": "gap",
    "W3097305240": "gap", "W3093731611": "gap", "W2035277866": "gap", "W3200536929": "gap", "W4221051759": "gap",
    "W4280620208": "gap", "W4392377950": "gap", "W4390833079": "agents", "W4399320026": "agents",
    "W4404355308": "agents", "W7236543545": "agents", "W4404506324": "aicrime", "W2926117844": "blame",
}

# OpenAlex records filed under a preprint or reprint DOI: the journal DOI, checked in Crossref.
DOI_FIX = {
    "W2122201185": "10.1177/a017405",                 # Grabosky 2001, Social & Legal Studies (not the 2017 reprint)
    "W4412587007": "10.1007/s11292-025-09681-w",      # MAXLab virtual burglary project, J Exp Criminol
    "W4226088166": "10.1080/1068316x.2022.2059480",   # neighbourhood watch signs, Psychology, Crime & Law
    "W7167678628": "10.1038/s41586-026-10622-4",      # Campedelli, Nature
}

# Key literature: field-defining works, landmark reviews and experiments, and the seed.
KEY = """
W2787887017 W2808102992 W3047132612 W3040286619 W7212476546 W7212441408 W4315881236 W4226112058 W4385374425
W7133204634 W4399412887 W4376312605 W4383334323 W3125405799 W3007419529 W4404447289 W4409099757 W4249855545
W2122201185 W2121377134 W2282632211
W2087710120 W4232036072 W2395480801 W3160005967 W2792435043 W2094251476 W2309507917 W2617790207 W2957102370
W3121173917 W2903042400 W2948478361 W4396688371 W4415956268 W4211017739 W4396796749 W4376632242 W3164113067
W4414280302 W2077026923
W2013522791 W2131227926 W2115040353 W2165113252 W2095953405 W2073314170 W2135226325 W2556982596 W2466381818
W2896252141 W2886363025 W2926117844 W2799669022 W2911687780 W2980759073 W3160907309 W3205553525 W4403052981
W4404734496 W3126538636 W2797784986
W4413020575 W2128946698 W4220905253 W4387835442 W4321455981 W1844113700 W4407312507 W4417252812 W7167678628
W2910299111 W2509004539 W4385666879 W4403553391 W2047768646
""".split()

# Hand corrections checked against Crossref or the publisher page.
OVERRIDE = {
    "W3121173917": {"authors": "Gless et al."},  # Crossref and the article print "Gless"
    "W2948478361": {"journal": "Is Law Computable? (Hart Publishing, book chapter)"},
    "W2309507917": {"journal": "Akron Intellectual Property Journal"},  # vol. 4, iss. 2 (publisher page)
    "W2617790207": {"journal": "Book (Project MUSE)"},
    # key papers whose rule-based type, method or sample did not match the paper (checked by hand)
    "W4415956268": {"method": "n/a"},
    "W7212476546": {"type": "review", "method": "n/a"},
    "W7212441408": {"type": "n/a"},
    "W4407312507": {"method": "n/a"},
    "W4404447289": {"method": "Systematic/scoping review"},
    "W4396688371": {"method": "Legal / doctrinal analysis"},
    "W4226112058": {"method": "n/a"},
    "W3047132612": {"sample": "n/a"},
    "W2808102992": {"type": "review", "method": "n/a"},
    "W2787887017": {"type": "n/a", "method": "n/a"},
    "W2792435043": {"type": "theoretical", "sample": "n/a"},
    "W4232036072": {"type": "theoretical", "sample": "n/a"},
    "W2980759073": {"sample": "n/a"},
    "W1844113700": {"method": "Simulation / modelling", "sample": "n/a"},
    "W2073314170": {"method": "Experiment · Human–robot interaction study"},
    "W2121377134": {"method": "n/a"},
}
PREPRINT_VENUES = (("10.48550/", "arXiv (preprint)"), ("10.21428/", "CrimRxiv (preprint)"),
                   ("10.2139/", "SSRN (preprint)"), ("10.31234/", "PsyArXiv (preprint)"))

CR_CACHE = None


def crossref_cached(doi):
    fn = os.path.join(CR_CACHE, hashlib.sha1(doi.lower().encode()).hexdigest() + ".json")
    if os.path.exists(fn):
        return json.load(open(fn)) or None
    msg = None
    for i in range(5):
        try:
            req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi),
                                         headers={"User-Agent": "futurecrime-overview-build/1.0"})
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
                req = urllib.request.Request(url, headers={"User-Agent": "futurecrime-overview-build/1.0"})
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
    """Journal DOI for preprint records."""
    if r["id"] in DOI_FIX:
        old, new = r.get("doi"), DOI_FIX[r["id"]]
        cr = crossref_cached(new)
        if cr:
            if old and X.is_preprint_doi(old):
                r["preprint_doi"] = old
            r["doi"], r["url"] = new, "https://doi.org/" + new
            r["title"] = re.sub(r"\s+", " ", (cr.get("title") or [r["title"]])[0]).strip()
            r["year"] = X.citation_year(cr, r["year"])
            r["date"] = X.first_date(cr, r["date"])
            r["era"] = "classic" if (r["year"] or 0) < 2018 else "recent"
            r["journal"] = (cr.get("container-title") or [r["journal"]])[0]
            r["authors"], r["authors_full"], r["author_sort"] = X.author_fields(
                [{"author": {"display_name": (a.get("given", "") + " " + a.get("family", "")).strip()}}
                 for a in cr.get("author", [])], cr.get("author"))
        return r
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
    return r


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:120]


def load(cache):
    """The works gather.py collected; the seed and named works are marked as named."""
    hits = {}
    for w in json.load(open(os.path.join(cache, "all_works.json"))):
        src = "named" if w["_q"] in ("seed", "named") else ("ref" if w["_q"].startswith("cited by") else "search")
        hits[w["id"]] = dict(w, _src=src)
    return hits


def main():
    global CR_CACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="/tmp/futurecrime-cache")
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
        th = THEME.get(wid) or X.raw_class(t, a, w.get("type"), w.get("language"),
                                           abstract_ok=w["_src"] in ("named", "seed"))
        if th is None:
            continue
        y, c = w.get("publication_year") or 0, w.get("cited_by_count") or 0
        if wid not in THEME and wid not in KEY and w["_src"] != "named":
            lo = MIN_CITES[th]
            if th == "deepfake" and X.has(X.DFDETECT, t) and not X.has(
                    X.CRIMEW + r"|law|legal|polic|democra|politic|porn|sexual", t):
                lo = DF_TECH
            if th == "llmmisuse" and X.has(r"jailbreak|prompt injection|adversarial|red[- ]team|defen|safety|"
                                           r"alignment|attack", t) and not X.has(
                    r"phish|fraud|scam|cybercrime|malware|crime|criminal|social engineering|threat|misuse|malicious", t):
                lo = LLM_TECH
            if th == "liability" and not X.has(r"criminal|crime|mens rea|personhood|personality|legal person|punish|"
                                               r"penal|kill|legal agent|electronic person|laws of robot", t):
                lo = CIVIL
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
        p["title"], p["journal"] = html.unescape(p["title"]), html.unescape(p["journal"])
        p["title"] = re.sub(r"\s*\((preprint|Preprint)\)\s*$", "", p["title"])
        if p["id"] == "W3121173917":
            p["authors_full"] = p["authors_full"].replace("Gleß", "Gless")
            p["author_sort"] = p["author_sort"].replace("gleß", "gless")
        p.update(OVERRIDE.get(p["id"], {}))
        for prefix, label in PREPRINT_VENUES:
            if (p.get("doi") or "").lower().startswith(prefix) or (
                    not p.get("doi") and re.search(r"arxiv\.org", p.get("url") or "")):
                p["journal"] = label
        if re.match(r"(?i)arxiv$|ssrn electronic journal$", p["journal"]):
            p["journal"] += " (preprint)"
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
        "strands": {"tool": "AI-enabled and emerging crime", "agent": "Machines as agents of harm: law and responsibility",
                    "judge": "How people judge harm done by machines",
                    "bridge": "Methods for studying crime before it arises"},
        "themes": [{"id": i, "label": l, "strand": s, "desc": X.THEME_DESC.get(i, "")} for i, l, s in X.THEMES],
    }
    json.dump({"meta": meta, "papers": papers}, open(os.path.join(HERE, "papers.json"), "w"),
              ensure_ascii=False, separators=(",", ":"))
    nk = sum(p["key"] for p in papers)
    print(f"papers.json: {len(papers)} papers, {nk} key", file=sys.stderr)


if __name__ == "__main__":
    main()
