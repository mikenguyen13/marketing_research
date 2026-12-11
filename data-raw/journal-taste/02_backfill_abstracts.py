"""Backfill abstracts that OpenAlex lacks, from Crossref and then Semantic Scholar.

OpenAlex has few abstracts for some Elsevier and Springer journals. Crossref carries
the abstracts that publishers deposit (Springer, SAGE, Wiley and others do; Elsevier
mostly does not). Semantic Scholar fills part of the remainder. Results are cached in
cache/abstracts_backfill.jsonl.gz as {"doi": ..., "abstract": ..., "src": ...}.

Usage: python 02_backfill_abstracts.py
"""
import gzip, html, json, os, re, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OA = os.path.join(HERE, "cache", "openalex")
OUT = os.path.join(HERE, "cache", "abstracts_backfill.jsonl.gz")
UA = {"User-Agent": "journal-taste-backfill/1.0"}


def get(url, data=None, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, **({"Content-Type": "application/json"} if data else {})})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            wait = 10 * (i + 1)
            print(f"  HTTP {e.code}; sleeping {wait}s", flush=True)
            time.sleep(wait)
        except Exception as e:  # noqa: BLE001
            time.sleep(10 * (i + 1))
    return None


def clean(a):
    a = re.sub(r"<[^>]+>", " ", a or "")
    a = html.unescape(re.sub(r"\s+", " ", a)).strip()
    return re.sub(r"^(abstract|summary)\s*[:.]?\s*", "", a, flags=re.I)


def missing():
    need = {}
    for f in sorted(os.listdir(OA)):
        with gzip.open(os.path.join(OA, f), "rt", encoding="utf-8") as fh:
            for line in fh:
                w = json.loads(line)
                if isinstance(w, dict) and not w.get("aii") and w.get("doi"):
                    need[w["doi"].lower().replace("https://doi.org/", "")] = f.split(".")[0]
    return need


def main():
    done = {}
    if os.path.exists(OUT):
        with gzip.open(OUT, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line); done[r["doi"]] = r
    need = {d: j for d, j in missing().items() if d not in done}
    print(f"missing abstracts: {len(need)} (already cached {len(done)})", flush=True)
    out = gzip.open(OUT, "at", encoding="utf-8")

    # 1) Crossref, 50 DOIs per call
    dois = sorted(need)
    for i in range(0, len(dois), 50):
        chunk = dois[i:i + 50]
        flt = ",".join(f"doi:{d}" for d in chunk)
        d = get("https://api.crossref.org/works?" + urllib.parse.urlencode(
            {"filter": flt, "rows": 50, "select": "DOI,abstract"}))
        got = set()
        for it in (d or {}).get("message", {}).get("items", []):
            if it.get("abstract"):
                doi = it["DOI"].lower()
                r = {"doi": doi, "abstract": clean(it["abstract"]), "src": "crossref"}
                out.write(json.dumps(r) + "\n"); done[doi] = r; got.add(doi)
        if i % 1000 == 0:
            print(f"  crossref {i}/{len(dois)}", flush=True); out.flush()
    # 2) Semantic Scholar batch, 400 per call, for what Crossref lacked
    rest = [d for d in dois if d not in done]
    print(f"after crossref, still missing {len(rest)}", flush=True)
    for i in range(0, len(rest), 400):
        chunk = rest[i:i + 400]
        body = json.dumps({"ids": [f"DOI:{d}" for d in chunk]}).encode()
        d = get("https://api.semanticscholar.org/graph/v1/paper/batch?fields=abstract,externalIds", data=body)
        for doi, rec in zip(chunk, d or []):
            if rec and rec.get("abstract"):
                r = {"doi": doi, "abstract": clean(rec["abstract"]), "src": "s2"}
                out.write(json.dumps(r) + "\n"); done[doi] = r
        print(f"  s2 {i}/{len(rest)}", flush=True); out.flush()
        time.sleep(3)
    out.close()
    print(f"cached backfill total: {len(done)}", flush=True)


if __name__ == "__main__":
    main()
