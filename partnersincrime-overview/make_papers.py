#!/usr/bin/env python3
"""Build papers.json for the partners-in-crime literature map from the OpenAlex records that
collect.py cached (default /tmp/pic-cache/raw.json).

Inclusion: a search hit passes extract.relevant() and the citation floor (before 2018: 30 citations;
2018-2023: 8; 2024 and later: none), or it is listed in named.txt. IDs in excluded.txt are dropped.
Each record is then completed from Crossref (authors with particles, citation year, journal DOI for
preprints). Themes come from extract.theme_for(), with the hand corrections in THEME_FIX; key papers
are the IDs in KEY. Standard library only; no e-mail address is sent with any request.

    python3 partnersincrime-overview/make_papers.py
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract as E  # noqa: E402

CACHE = os.environ.get("PIC_CACHE", "/tmp/pic-cache")
BUILD_DATE = "2026-12-18"

# ---------------------------------------------------------------- hand corrections of the keyword themes
THEME_FIX = {
    # psy
    "W2130354913": "selinf", "W2045623532": "selinf", "W1904106279": "selinf", "W2149084727": "selinf",
    "W2114389382": "selinf", "W2026596343": "selinf", "W2049211536": "selinf", "W2047465166": "selinf",
    "W2050801125": "selinf", "W2088871936": "selinf", "W1807766024": "selinf", "W1969523166": "selinf",
    "W2137590241": "selinf", "W2088925865": "selinf", "W1575493748": "selinf", "W4234419327": "selinf",
    "W2889983377": "selinf",
    "W2162542540": "deviancy", "W2058224969": "deviancy", "W2102995224": "deviancy", "W2087987354": "deviancy",
    "W1987292726": "deviancy", "W2887006460": "deviancy", "W2106170520": "deviancy", "W1986746060": "deviancy",
    "W2009028777": "deviancy",
    "W2103167256": "risk", "W2143702906": "risk", "W2129466154": "risk", "W1603241266": "risk",
    "W2142038082": "risk", "W2098772869": "risk", "W2105763928": "risk", "W2160120158": "risk",
    "W2062145742": "relat", "W2091036401": "relat", "W1585080403": "relat", "W1484403388": "relat",
    "W2107415751": "relat", "W2972627065": "relat", "W3213326394": "relat", "W4408518471": "relat",
    "W4386146570": "relat", "W2067063657": "relat", "W2115932149": "relat",
    "W2096563449": "conform", "W2041157860": "conform", "W2026003563": "conform",
    # cheating
    "W2136838186": "ethics", "W1544763516": "ethics", "W2523363236": "ethics",
    "W4230765809": "academic", "W1523643708": "academic",
    "W2067873766": "dcontag", "W2112392142": "dcontag", "W3191519358": "collab",
    # criminology
    "W2069015912": "theory", "W2142573495": "theory", "W2325661920": "theory", "W3215835730": "theory",
    "W6987133030": "theory", "W2143468612": "theory", "W2166240721": "theory", "W2166870872": "theory",
    "W2905775747": "theory",
    "W4211227997": "delpeers", "W1484669729": "delpeers", "W2159662613": "delpeers",
    "W2122813039": "cooff", "W2115132393": "cooff", "W2040804464": "cooff", "W2079175720": "cooff",
    "W2064252574": "cooff", "W7502630": "cooff", "W2068989772": "cooff", "W1897132957": "cooff",
    "W2474450299": "cooff", "W2165141145": "cooff", "W2136835742": "cooff", "W2006839243": "cooff",
    "W4232025396": "cooff", "W2151184675": "cooff", "W2169533832": "cooff", "W2071482904": "cooff",
    "W1480851718": "situ", "W2079816123": "situ", "W2004221056": "situ", "W2052095575": "situ",
    "W2072369045": "situ", "W1496659545": "situ", "W4410579350": "situ", "W4391898546": "situ",
    "W2070904122": "situ", "W2118123461": "situ", "W2516521784": "situ",
    "W2099815494": "netsel", "W2085931458": "netsel", "W1981130162": "netsel", "W1570171124": "netsel",
    "W1750544761": "netsel", "W2010306656": "netsel", "W2065393799": "netsel", "W1534878391": "netsel",
    "W2596280904": "netsel",
    "W2101472231": "delpeers", "W2166147020": "delpeers", "W1550724090": "delpeers", "W2049052018": "delpeers",
    "W2909137701": "delpeers", "W2141052868": "delpeers", "W1968856148": "delpeers", "W2123256593": "delpeers",
    "W2337855035": "delpeers", "W1792151569": "delpeers", "W2161362663": "deviancy",
    "W2113445296": "gangs", "W2071350214": "gangs", "W2109231830": "gangs", "W2163454377": "gangs",
    "W1996495110": "gangs",
    # bridges
    "W2008515441": "person", "W2074116934": "person", "W2141340199": "person", "W2011454573": "person",
    "W2070396935": "person", "W4403278503": "person", "W3155886492": "person", "W2125915116": "person",
    "W1997009724": "person", "W2155809635": "person",
    "W7203744566": "vr", "W7140256198": "vr", "W7117696093": "vr", "W7117691322": "vr",
    "W2757429945": "vr", "W2170718112": "vr", "W4205145504": "vr", "W2927033406": "vr", "W2888228093": "vr",
    "W2981896598": "vr", "W4392374683": "vr",
    "W2885014781": "ethics", "W2024927166": "collab", "W1970868362": "collab", "W2090931994": "cooff",
    "W2947868256": "online", "W4409628486": "online", "W4413956377": "online", "W1947633009": "delpeers",
}

# ---------------------------------------------------------------- key literature (checked against Crossref)
KEY = set("""
W2130354913 W2045623532 W1904106279 W4234419327 W2088871936 W2149084727 W2114389382 W2889983377
W2011454573 W2160120158 W2142038082 W2105763928
W1986746060 W2009028777 W2106170520 W2162542540
W2067063657 W2168949280 W2889983377
W2026003563
W1899296302 W4225465004 W2112392142 W2505752343 W2241459964 W2897106986 W2127512555 W2067873766
W2136838186 W1544763516 W2523363236
W4230765809
W2905775747 W3215835730 W6987133030 W2143468612 W2325661920
W4211227997 W2101472231 W2068835065 W2125006674 W2012130330 W2010229132 W2159662613 W2909137701
W2065393799 W1750544761
W2030884246 W191978366 W2006839243 W2151184675 W2025198606 W2139152674 W1897132957 W2474450299
W2068989772
W2072369045 W2404768186 W1496659545 W4392374683 W4410579350
W2113445296 W2071350214
W7203744566 W7140256198 W7117696093 W2981896598 W2757429945
W2008515441 W2141586580 W1903240604 W3155886492 W4403278503 W4391898546
W4409628486 W2947868256 W2080558891
""".split())
# dropped from the key list to keep it near 75 (still in the map)
KEY -= set("W2325661920 W1980586305 W2141586580 W2080558891 W2889983377 W2114389382 W2088871936 W2114860556 "
           "W2149084727 W2139152674 W2071350214 W2068835065 W2127512555".split())
# found by DOI (OpenAlex ID not known before the fetch)
KEY_DOI = {"10.1126/science.1161405", "10.1037/bul0000174", "10.1037/h0022070", "10.1037/h0093718", "10.1037/h0045925",
           "10.1111/j.1467-9507.2009.00564.x", "10.1007/s10940-018-9384-y", "10.1111/j.1745-9125.2008.00105.x",
           "10.1111/jora.12606", "10.1111/j.1467-9531.2010.01225.x", "10.1186/s40163-014-0010-5", "10.3368/jhr.43.1.173",
           "10.1002/ab.90011", "10.1111/j.1468-0297.2008.02205.x", "10.1016/j.obhdp.2010.10.001"}

THEME_DESC = {
    "selinf": "Why friends resemble each other: do people choose similar friends (selection) or become more alike over time (influence)? Includes homophily, peer pressure and the identification problems in separating the two.",
    "conform": "Conformity to the group, descriptive and injunctive norms, imitation of models, and the spread of norm violations from one person to others.",
    "risk": "Laboratory and neuroimaging work showing that adolescents take more risks when peers are present or watching.",
    "deviancy": "Affiliation with deviant peers in developmental psychology: deviancy training in friendship talk, peer contagion, and harm from grouping at-risk youth.",
    "relat": "Friendship quality and stability, romantic partners and marriage, and how these relationships shape antisocial behaviour.",
    "collab": "Experiments in which two or more people can lie or cheat together, from die-rolling pairs to corrupt collaboration and pro-group unethical behaviour.",
    "dcontag": "How observing others, social norms and social ties change one person's dishonesty: bad apples, peer effects in unethical behaviour, social networks.",
    "academic": "Cheating among students and the role of peers, honour codes and perceived norms.",
    "ethics": "Standard paradigms and meta-analyses of individual dishonesty that the group studies build on.",
    "vr": "Experiments, including virtual-reality studies, that observe peer influence on delinquent choices as it happens. MAXLab's Partners in Crime project sits here.",
    "person": "Self-control, psychopathic and callous-unemotional traits, short-term mindsets and susceptibility to peer influence as moderators or sources of peer similarity.",
    "online": "Online peers, social media and cyber-offending: whether peer processes work the same way online.",
    "theory": "Sutherland's differential association and Akers' social learning theory, the main criminological accounts of peer influence.",
    "delpeers": "The association between friends' and own delinquency: its size, how it is measured (perceived versus self-reported), misperception, and gender and age differences.",
    "netsel": "Longitudinal social-network studies (for example stochastic actor-oriented models) that estimate selection and influence on delinquency separately.",
    "situ": "Time spent with peers without adult supervision or structure, and the situational peer effect: offending in the presence of peers.",
    "cooff": "Offending together: prevalence of co-offending, how co-offenders find each other, group size and roles, co-offending networks and careers.",
    "gangs": "Gangs and troublesome youth groups as an extreme case of group offending, with a focus on facilitation and group processes.",
}


# journal versions that OpenAlex files under a CrimRxiv preprint DOI without a Crossref link (checked on Crossref)
DOI_FIX = {"W4403278503": "10.1146/annurev-criminol-022422-124536", "W1995211677": "10.1177/1043986214553375",
           "W4413745665": "10.1007/s43576-025-00183-3"}
# Crossref splits "Jean Marie McGloin" as given "Jean", family "Marie McGloin"
AUTHOR_FIX = {"W1903240604": ("Thomas & McGloin", "thomas mcgloin")}


def _crossref(doi):
    """Crossref record for a DOI, cached on disk."""
    h = os.path.join(CACHE, "crw", hashlib.md5(doi.lower().encode()).hexdigest() + ".json")
    if os.path.exists(h):
        d = json.load(open(h))
        return d or None
    os.makedirs(os.path.dirname(h), exist_ok=True)
    d = None
    for _ in range(4):
        d = _orig_crossref(doi)
        if d is not None:
            break
        time.sleep(2)
    json.dump(d or {}, open(h, "w"))
    time.sleep(0.1)
    return d


_orig_crossref = E.crossref_work
E.crossref_work = _crossref


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:70]


def main():
    raw = json.load(open(os.path.join(CACHE, "raw.json")))
    excluded = {l.split("#")[0].strip() for l in open(os.path.join(HERE, "excluded.txt")) if l.split("#")[0].strip()}
    named = [l.split("#")[0].strip() for l in open(os.path.join(HERE, "named.txt"))]
    named = [l.lower() if l.startswith("10.") else l for l in named if l]
    by_doi = {(w.get("doi") or "").lower().replace("https://doi.org/", ""): k for k, w in raw.items() if w.get("doi")}
    forced = {by_doi.get(l, l) for l in named} & set(raw)

    def floor_ok(w):
        y, c = w.get("publication_year") or 0, w.get("cited_by_count") or 0
        return c >= 30 if y < 2018 else (c >= 8 if y < 2024 else True)

    recs = []
    for wid, w in raw.items():
        if wid in excluded:
            continue
        theme = THEME_FIX.get(wid)
        if wid in forced:
            t, a = w.get("title") or "", E.abstract_text(w.get("abstract_inverted_index"))
            venue = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
            theme = theme or E.theme_for(t, a, venue)
        elif not floor_ok(w):
            continue
        rec = E.record_from_openalex(w, theme=theme)
        if rec is None:
            continue
        if wid in DOI_FIX:
            cr = _crossref(DOI_FIX[wid])
            rec.update({"preprint_doi": rec["doi"], "doi": DOI_FIX[wid], "url": "https://doi.org/" + DOI_FIX[wid],
                        "year": E.citation_year(cr, rec["year"]), "date": E.first_date(cr, rec["date"]),
                        "journal": ((cr or {}).get("container-title") or [rec["journal"]])[0]})
            rec["era"] = "classic" if rec["year"] < 2018 else "recent"
        if rec["summary"] == E.NA and rec.get("doi"):
            # no abstract in OpenAlex: use the Crossref abstract when the publisher deposited one
            cra = re.sub(r"<[^>]+>", " ", (_crossref(rec["doi"]) or {}).get("abstract") or "")
            cra = re.sub(r"^\s*(Abstract|ABSTRACT)\s+", "", re.sub(r"\s+", " ", cra)).strip()
            if len(cra) > 80:
                t = rec["title"]
                rec.update({"type": E.paper_type(t, cra, w.get("type")), "method": E.methods(t, cra),
                            "sample": E.sample(cra), "findings": E.findings(cra), "summary": E.summary(cra)})
        if wid in AUTHOR_FIX:
            rec["authors"], rec["author_sort"] = AUTHOR_FIX[wid]
        rec["key"] = wid in KEY or (rec.get("doi") or "").lower() in KEY_DOI
        recs.append(rec)
        if len(recs) % 100 == 0:
            print(len(recs), "records", file=sys.stderr)

    # duplicates: same title (reissues, preprint and journal copies) -> keep the most cited, journal DOI first
    groups = {}
    for r in recs:
        groups.setdefault(norm_title(r["title"]), []).append(r)
    papers, merged_into = [], {}
    for g in groups.values():
        g.sort(key=lambda r: (E.is_preprint_doi(r.get("doi")), -(r.get("cites") or 0)))
        keep = g[0]
        for other in g[1:]:
            keep["key"] = keep["key"] or other["key"]
            keep["refs_oa"] = sorted(set(keep["refs_oa"]) | set(other["refs_oa"]))
            keep.setdefault("merged", []).append(other["id"])
            merged_into[other["id"]] = keep["id"]
        papers.append(keep)
    ids = {p["id"] for p in papers}
    for p in papers:
        p["refs"] = sorted({merged_into.get(r, r) for r in p.pop("refs_oa")} & ids - {p["id"]})
        p["findings_source"] = "abstract" if p["findings"] != E.NA else E.NA
        p["in_zotero_before"] = False
        p["added"] = BUILD_DATE
    papers.sort(key=lambda p: (-(p.get("year") or 0), p["title"]))

    themes = [{"id": t[0], "label": t[1], "strand": t[2], **({"desc": THEME_DESC[t[0]]} if t[0] in THEME_DESC else {})}
              for t in E.THEMES]
    meta = {
        "updated": BUILD_DATE, "baseline": BUILD_DATE,
        "source": "OpenAlex (searches, abstracts, citation links), Crossref (authors, years, DOIs)",
        "themes": themes,
        "strands": {"psy": "Social psychology: peers and relationships", "cheat": "Cheating and dishonesty with others",
                    "crim": "Criminology: co-offending and delinquent peers", "bridge": "Bridges between strands"},
    }
    json.dump({"meta": meta, "papers": papers}, open(os.path.join(HERE, "papers.json"), "w"),
              ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print(len(papers), "papers;", sum(p["key"] for p in papers), "key;", Counter(p["theme"] for p in papers))
    missing = (KEY - ids - set(merged_into)) | {d for d in KEY_DOI if d not in {(p.get("doi") or "").lower() for p in papers}}
    if missing:
        print("KEY not in map:", sorted(missing))


if __name__ == "__main__":
    main()
