"""Free OpenAlex single-work lookups (by DOI or by OpenAlex ID), cached in /tmp/foc_cache_single."""
import json, os, sys, time, hashlib, urllib.parse, urllib.request, urllib.error, concurrent.futures as cf
CACHE = "/tmp/foc_cache_single"; os.makedirs(CACHE, exist_ok=True)
SELECT = ("id,doi,title,publication_year,publication_date,cited_by_count,authorships,primary_location,type,"
          "abstract_inverted_index,referenced_works,topics,language")
UA = {"User-Agent": "fearofcrime-overview-build/1.0"}


def one(key):
    path = ("doi:" + key) if key.startswith("10.") else key
    f = os.path.join(CACHE, hashlib.md5(path.encode()).hexdigest() + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    url = "https://api.openalex.org/works/" + urllib.parse.quote(path, safe=":/") + "?select=" + SELECT
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                d = json.load(r)
            json.dump(d, open(f, "w")); return d
        except urllib.error.HTTPError as e:
            if e.code == 404:
                json.dump(None, open(f, "w")); return None
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3)
    return None


def many(keys, threads=6):
    with cf.ThreadPoolExecutor(threads) as ex:
        return [w for w in ex.map(one, keys) if w]


if __name__ == "__main__":
    keys = json.load(open(sys.argv[1]))
    if isinstance(keys, dict):
        keys = list(keys)
    ws = many(keys)
    json.dump({w["id"].split("/")[-1]: w for w in ws}, open(sys.argv[2], "w"))
    print(len(ws), "of", len(keys))
