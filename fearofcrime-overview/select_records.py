#!/usr/bin/env python3
"""First build, step 4: apply the relevance rules and thresholds and write /tmp/foc_records.json for assemble.py.

Order of the first build (18 Dec 2026):
  1. gather.py                 OpenAlex searches            -> /tmp/foc_raw_search.json
  2. crossref_supplement.py    Crossref searches            -> /tmp/foc_cr_dois.json
     fetch_single.py /tmp/foc_cr_dois.json /tmp/foc_raw_cr.json      (free OpenAlex single-work lookups)
  3. select_records.py --refs  counts references of relevant works -> /tmp/foc_refs.json
     fetch_single.py /tmp/foc_refs.json /tmp/foc_raw_refs.json
  4. select_records.py         thresholds + records          -> /tmp/foc_records.json
  5. assemble.py               curation, Crossref checks of key papers -> papers.json, key_check.md
"""
import collections, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import extract as E

METH = (r"fit index|statistical test|structural equation|thematic analysis|multilevel|regression coeff|bootstrap|"
        r"missing data|hierarchical linear|unobservable variables|covariance structure")


def load(*fs):
    d = {}
    for f in fs:
        if os.path.exists(f):
            d.update(json.load(open(f)))
    return d


def relevant(w):
    t = w.get("title") or ""
    return E.raw_class(t, E.abstract_text(w.get("abstract_inverted_index")), w.get("type"), w.get("language"))


def main():
    raw = load("/tmp/foc_raw_search.json", "/tmp/foc_raw_cr.json")
    rel = {k: w for k, w in raw.items() if relevant(w)}
    cnt = collections.Counter(r.split("/")[-1] for w in rel.values() for r in (w.get("referenced_works") or []))
    if "--refs" in sys.argv:  # references cited at least 6 times by relevant works
        json.dump([k for k, c in cnt.most_common() if k not in raw and c >= 6], open("/tmp/foc_refs.json", "w"))
        return
    refs = load("/tmp/foc_raw_refs.json")
    recs = []
    for k, w in list(raw.items()) + list(refs.items()):
        t = w.get("title") or ""
        a = E.abstract_text(w.get("abstract_inverted_index"))
        c = E.raw_class(t, a, w.get("type"), w.get("language"))
        rc, y, ci = cnt.get(k, 0), w.get("publication_year") or 0, w.get("cited_by_count", 0)
        if not c:  # foundations: cited by >= 12 relevant works, not a statistics/methods text
            if k in refs and rc >= 12 and t and not re.search(METH, t, re.I) and w.get("type") != "book-review":
                c = "R"
            else:
                continue
        if c == "F":
            if y < 2018 and ci < 15 and rc < 3:
                continue
            if 2018 <= y < 2024 and ci < 3 and rc < 2:
                continue
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        f = os.path.join("/tmp/foc_cache_crw", hashlib.md5(doi.lower().encode()).hexdigest() + ".json")
        cr = (json.load(open(f)) if doi and os.path.exists(f) else None) or {}
        r = E.record_from_openalex(w, cls=c, theme=E.theme_for(c, t, a), cr=cr)
        r.update({"abstract": a, "cls": c, "_authorships": w.get("authorships")})
        recs.append(r)
    json.dump(recs, open("/tmp/foc_records.json", "w"))
    print(len(recs), "records")


if __name__ == "__main__":
    main()
