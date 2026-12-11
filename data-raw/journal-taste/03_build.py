"""Classify every article and write the journal-year tables the chapter reads.

Inputs : cache/openalex/*.jsonl.gz, cache/abstracts_backfill.jsonl.gz (optional)
Outputs: cache/features.csv.gz                    one row per article (not committed)
         ../../data/journal-taste/jy_types.csv     journal x year paper-type counts
         ../../data/journal-taste/jy_style.csv     journal x year writing/production measures
         ../../data/journal-taste/jy_coverage.csv  journal x year abstract coverage by source

Usage: python 03_build.py
"""
import csv, gzip, json, os, re, statistics as st, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taxonomy import TYPES, STYLE, FAMILY, classify, n_studies

HERE = os.path.dirname(os.path.abspath(__file__))
OA = os.path.join(HERE, "cache", "openalex")
BF = os.path.join(HERE, "cache", "abstracts_backfill.jsonl.gz")
OUTD = os.path.normpath(os.path.join(HERE, "..", "..", "data", "journal-taste"))
os.makedirs(OUTD, exist_ok=True)

# items that are not research articles even though OpenAlex types them "article"
NONRESEARCH = re.compile(
    r"^(editorial|editor'?s? (note|comments?|introduction|letter)|from the editors?|erratum|errata|corrigendum|correction|"
    r"retraction|book reviews?|reviews? of|in this issue|issue information|front matter|back matter|masthead|index|"
    r"call for papers|reviewers?|acknowledg|announcement|obituar|in memoriam|award|thank you|contents|"
    r"comment on|reply to|rejoinder|letter to|preface|introduction to the special|special issue)", re.I)

TYPE_KEYS = list(TYPES)
FAM_KEYS = sorted(set(FAMILY.values()))
# precedence for one exclusive "primary design" per paper
PRIMARY = ["field_experiment", "lab_experiment", "quasi_experiment", "structural", "qualitative", "survey",
           "review", "analytical", "optimization", "simulation", "archival", "conceptual"]


def abstract(aii):
    if not aii:
        return ""
    pos = [(i, w) for w, idx in aii.items() for i in idx]
    return " ".join(w for _, w in sorted(pos))


def pages(b):
    try:
        a, z = int(b.get("first_page")), int(b.get("last_page"))
        return z - a + 1 if 1 <= z - a + 1 <= 150 else None
    except (TypeError, ValueError, AttributeError):
        return None


def load_backfill():
    bf = {}
    if os.path.exists(BF):
        # The backfill may still be appending (no gzip end marker yet): read what is flushed.
        try:
            with gzip.open(BF, "rt", encoding="utf-8") as fh:
                for line in fh:
                    try:
                        r = json.loads(line); bf[r["doi"]] = r
                    except json.JSONDecodeError:
                        break
        except EOFError:
            pass
    return bf


_BF, _JMETA = {}, {}


def _init(bf, jmeta):
    global _BF, _JMETA
    _BF, _JMETA = bf, jmeta


def process_file(f):
    """Classify one journal's works. Returns rows and plain-dict aggregates keyed by (journal, year)."""
    bf, jmeta = _BF, _JMETA
    rows = []
    T = defaultdict(lambda: defaultdict(int))      # type counts
    S = defaultdict(lambda: defaultdict(list))     # style lists
    C = defaultdict(lambda: defaultdict(int))      # coverage
    j = f.split(".")[0]
    with gzip.open(os.path.join(OA, f), "rt", encoding="utf-8") as fh:
        for line in fh:
            try:
                w = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(w, dict) or not w.get("year"):
                continue
            title = (w.get("title") or "").strip()
            key = (j, w["year"])
            C[key]["n_all"] += 1
            if not title or NONRESEARCH.search(title) or (w.get("lang") not in (None, "en")):
                C[key]["n_nonresearch"] += 1
                continue
            doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            ab, src = abstract(w.get("aii")), "openalex"
            if len(ab.split()) < 40 and doi in bf:
                ab, src = bf[doi]["abstract"], bf[doi]["src"]
            if len(ab.split()) < 40:
                ab, src = "", "none"
            C[key]["n_research"] += 1
            C[key][f"src_{src}"] += 1
            tags, fams = classify(title, ab)
            text = f"{title}. {ab}"
            ns = n_studies(text)
            prim = next((p for p in PRIMARY if tags[p]), "unclassified") if ab else "no_abstract"
            styl = {k: int(bool(rx.search(title if k in ("question_title", "colon_title") else ab)))
                    for k, rx in STYLE.items()}
            pg = pages(w.get("biblio") or {})
            non_us = int(any(c != "US" for c in w.get("countries") or [])) if w.get("countries") else None
            rows.append({"id": w["id"], "doi": doi, "journal": j, "field": jmeta[j]["field"], "year": w["year"],
                         "abs_src": src, "abs_words": len(ab.split()), "n_authors": w.get("n_authors"),
                         "n_refs": w.get("n_refs"), "pages": pg, "cites": w.get("cites"), "non_us": non_us,
                         "n_studies": ns, "n_families": len(fams), "primary": prim,
                         **{k: int(v) for k, v in tags.items()}, **{f"fam_{x}": int(x in fams) for x in FAM_KEYS},
                         **styl})

            s = S[key]
            if w.get("n_authors"):
                s["n_authors"].append(w["n_authors"])
            if w.get("n_refs"):
                s["n_refs"].append(w["n_refs"])
            if pg:
                s["pages"].append(pg)
            if non_us is not None:
                s["non_us"].append(non_us)
            s["title_words"].append(len(title.split()))
            for k in ("question_title", "colon_title"):
                s[k].append(styl[k])
            if ab:
                t = T[key]
                t["n"] += 1
                for k, v in tags.items():
                    t[k] += int(v)
                for x in FAM_KEYS:
                    t[f"fam_{x}"] += int(x in fams)
                t["multi_method"] += int(len(fams) >= 2)
                t[f"primary_{prim}"] += 1
                s["abs_words"].append(len(ab.split()))
                for k in STYLE:
                    if k not in ("question_title", "colon_title"):
                        s[k].append(styl[k])
                if tags["lab_experiment"] and ns:
                    s["n_studies_lab"].append(ns)
    plain = lambda D: {k: dict(v) for k, v in D.items()}
    return rows, plain(T), plain(S), plain(C)


def main():
    from multiprocessing import Pool
    bf = load_backfill()
    jmeta = {r["abbr"]: r for r in csv.DictReader(open(os.path.join(HERE, "journals.csv"), encoding="utf-8"))}

    feat_cols = (["id", "doi", "journal", "field", "year", "abs_src", "abs_words", "n_authors", "n_refs", "pages",
                  "cites", "non_us", "n_studies", "n_families", "primary"] + TYPE_KEYS
                 + [f"fam_{f}" for f in FAM_KEYS] + list(STYLE))
    feats = gzip.open(os.path.join(HERE, "cache", "features.csv.gz"), "wt", newline="", encoding="utf-8")
    fw = csv.DictWriter(feats, feat_cols, lineterminator="\n"); fw.writeheader()

    T = defaultdict(lambda: defaultdict(int))
    S = defaultdict(lambda: defaultdict(list))
    C = defaultdict(lambda: defaultdict(int))
    files = sorted(os.listdir(OA))
    with Pool(min(os.cpu_count() or 2, 12), initializer=_init, initargs=(bf, jmeta)) as pool:
        for rows, t, s_, c in pool.imap_unordered(process_file, files):
            fw.writerows(rows)
            for k, v in t.items():
                T[k].update(v)
            for k, v in s_.items():
                S[k].update(v)
            for k, v in c.items():
                C[k].update(v)
            print(f"  {rows[0]['journal'] if rows else '?'}: {len(rows)} research articles", flush=True)
    feats.close()

    keys = sorted(set(C))
    prim_cols = [f"primary_{p}" for p in PRIMARY + ["unclassified"]]
    tcols = ["n"] + TYPE_KEYS + [f"fam_{x}" for x in FAM_KEYS] + ["multi_method"] + prim_cols
    with open(os.path.join(OUTD, "jy_types.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n"); wr.writerow(["journal", "field", "year"] + tcols)
        for j, y in keys:
            wr.writerow([j, jmeta[j]["field"], y] + [T[(j, y)].get(c, 0) for c in tcols])

    def m(x):
        return round(st.mean(x), 4) if x else ""

    def md(x):
        return round(st.median(x), 2) if x else ""

    scols = ["n_articles", "mean_authors", "solo_share", "mean_refs", "median_pages", "mean_title_words",
             "mean_abs_words", "non_us_share", "mean_n_studies_lab", "n_lab_with_count"] + [f"share_{k}" for k in STYLE]
    with open(os.path.join(OUTD, "jy_style.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n"); wr.writerow(["journal", "field", "year"] + scols)
        for j, y in keys:
            s = S[(j, y)]
            wr.writerow([j, jmeta[j]["field"], y, C[(j, y)]["n_research"], m(s["n_authors"]),
                         m([int(a == 1) for a in s["n_authors"]]), m(s["n_refs"]), md(s["pages"]),
                         m(s["title_words"]), m(s["abs_words"]), m(s["non_us"]), m(s["n_studies_lab"]),
                         len(s["n_studies_lab"])] + [m(s[k]) for k in STYLE])
    ccols = ["n_all", "n_nonresearch", "n_research", "src_openalex", "src_crossref", "src_s2", "src_none"]
    with open(os.path.join(OUTD, "jy_coverage.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n"); wr.writerow(["journal", "field", "year"] + ccols)
        for j, y in keys:
            wr.writerow([j, jmeta[j]["field"], y] + [C[(j, y)].get(c, 0) for c in ccols])
    print("wrote", OUTD)


if __name__ == "__main__":
    main()
