"""Pull every research article 2000-<current year> in the UTD24 + FT50 journals from OpenAlex.

Resumable: one gzipped JSONL per journal in cache/openalex/; a journal whose file
ends with a DONE marker is skipped. Stdlib only. Set OPENALEX_API_KEY to use a
personal key (the anonymous budget covers roughly one full pull per day).

Usage: python 01_pull_openalex.py [last_year]
"""
import csv, gzip, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache", "openalex")
os.makedirs(CACHE, exist_ok=True)
LAST = int(sys.argv[1]) if len(sys.argv) > 1 else time.localtime().tm_year
KEY = os.environ.get("OPENALEX_API_KEY", "")

# OpenAlex source ids. Review of Finance is indexed under its former title
# (European Finance Review), so it is pinned by id rather than ISSN.
OVERRIDE = {"RoF": "S49857371"}
SELECT = ",".join([
    "id", "doi", "title", "publication_year", "publication_date", "type",
    "authorships", "abstract_inverted_index", "referenced_works_count",
    "cited_by_count", "biblio", "language", "primary_topic",
])

def get(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "journal-taste-pull/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r), r.headers.get("X-RateLimit-Remaining-USD")
        except Exception as e:  # noqa: BLE001
            wait = 5 * (i + 1)
            print(f"  retry {i+1} after {e}; sleeping {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(url)

def source_id(issn):
    d, _ = get(f"https://api.openalex.org/sources?filter=issn:{issn}&select=id" + (f"&api_key={KEY}" if KEY else ""))
    return d["results"][0]["id"].rsplit("/", 1)[-1]

def slim(w):
    au = w.get("authorships") or []
    countries = sorted({c for a in au for c in (a.get("countries") or [])})
    return {
        "id": w["id"].rsplit("/", 1)[-1], "doi": w.get("doi"), "title": w.get("title"),
        "year": w.get("publication_year"), "date": w.get("publication_date"), "type": w.get("type"),
        "n_authors": len(au), "countries": countries,
        "inst": sorted({i.get("display_name") for a in au for i in (a.get("institutions") or []) if i.get("display_name")}),
        "aii": w.get("abstract_inverted_index"), "n_refs": w.get("referenced_works_count"),
        "cites": w.get("cited_by_count"), "biblio": w.get("biblio"), "lang": w.get("language"),
        "topic": ((w.get("primary_topic") or {}).get("display_name")),
        "subfield": (((w.get("primary_topic") or {}).get("subfield") or {}).get("display_name")),
    }

def pull(abbr, sid):
    path = os.path.join(CACHE, f"{abbr}.jsonl.gz")
    if os.path.exists(path):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            lines = f.read().splitlines()
        if lines and lines[-1] == '"DONE"':
            print(f"{abbr}: cached ({len(lines)-1})", flush=True)
            return
    # Anonymous callers may page with page= up to 10,000 results per query, so
    # each journal is pulled in year blocks that stay well under that ceiling.
    n = 0
    with gzip.open(path, "wt", encoding="utf-8") as out:
        for y0 in range(2000, LAST + 1, 5):
            y1 = min(y0 + 4, LAST)
            page = 1
            while True:
                q = {"filter": f"primary_location.source.id:{sid},publication_year:{y0}-{y1},type:article",
                     "per_page": "200", "page": str(page), "select": SELECT}
                if KEY:
                    q["api_key"] = KEY
                d, left = get("https://api.openalex.org/works?" + urllib.parse.urlencode(q))
                for w in d["results"]:
                    out.write(json.dumps(slim(w), ensure_ascii=False) + "\n"); n += 1
                if len(d["results"]) < 200:
                    break
                page += 1
        out.write('"DONE"\n')
    print(f"{abbr}: {n} works (budget left ${left})", flush=True)

if __name__ == "__main__":
    with open(os.path.join(HERE, "journals.csv"), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        cached = os.path.join(CACHE, f"{r['abbr']}.jsonl.gz")
        if os.path.exists(cached):
            with gzip.open(cached, "rt", encoding="utf-8") as f:
                if f.read().rstrip().endswith('"DONE"'):
                    print(f"{r['abbr']}: cached", flush=True)
                    continue
        sid = OVERRIDE.get(r["abbr"]) or source_id(r["issn"])
        pull(r["abbr"], sid)
